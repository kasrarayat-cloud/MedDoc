"""THE LABEL CORRUPTER of the labelling read's property (lane B's B6b, stage 5: the lead's D828 (7)), ported from
brief 9's check's prototype (fable9-check/proto/cpt-studio/tests/f9p_corrupt.py, read-only; its operations copied
unchanged): wrong reads made from true labels, to run the product's checks under every wrong label (Fable 5.2's Q1 test).
Labels are ranges [{first, last, label}] (tests.dictation_label_truth.ranges_for, echo words dropped by the operations
that rebuild ranges). Each operation returns a NEW list (the input untouched) or None when it does not apply; 'failed'
returns None as the labels (no valid read). Not a test module. No provider call; made-up words only.

Operations (deterministic): relabel(labels, index, label), merge(labels, keep, gone), split(labels, k, at),
drop(labels, index), duplicate(labels, index, label=None), shift(labels, index, delta), swap(labels, index, to).
Random: corrupt(labels, kind, rng) -> (labels, description) or None, kind one of KINDS (sixteen): relabel, merge,
merge_adjacent (Fable's worst wrong label), split, drop, duplicate, duplicate_other, shift, shift_into_next,
opener_as_segment, opener_as_neither, neither_as_segment, segment_as_neither, segment_as_opener, unsure, failed.
"""
from __future__ import annotations

import copy
import re

SEGMENT = re.compile(r'segment-([1-9][0-9]*)\Z')
KINDS = ('relabel', 'merge', 'merge_adjacent', 'split', 'drop', 'duplicate', 'duplicate_other', 'shift',
         'shift_into_next', 'opener_as_segment', 'opener_as_neither', 'neither_as_segment', 'segment_as_neither',
         'segment_as_opener', 'unsure', 'failed')


def _k(label):
    match = SEGMENT.match(label) if isinstance(label, str) else None
    return int(match.group(1)) if match else None


def normalize(labels):
    """Sorted by first position; consecutive ranges of one label joined."""
    out = []
    for each in sorted(copy.deepcopy(labels), key=lambda r: (r['first'], r['last'])):
        if out and out[-1]['label'] == each['label'] and out[-1]['last'] + 1 == each['first']:
            out[-1]['last'] = each['last']
        else:
            out.append({'first': each['first'], 'last': each['last'], 'label': each['label']})
    return out


def segments(labels):
    return sorted({_k(r['label']) for r in labels if _k(r['label']) is not None})


def relabel(labels, index, label):
    if not 0 <= index < len(labels) or labels[index]['label'] == label:
        return None
    out = copy.deepcopy(labels)
    out[index]['label'] = label
    return out


def merge(labels, keep, gone):
    if keep == gone or gone not in segments(labels) or keep not in segments(labels):
        return None
    out = copy.deepcopy(labels)
    for each in out:
        if _k(each['label']) == gone:
            each['label'] = f'segment-{keep}'
    return normalize(out)


def split(labels, k, at):
    """Segment ``k``'s words from position ``at`` on become a new segment (the next unused number)."""
    new = max(segments(labels) or [0]) + 1
    out, changed = [], False
    for each in copy.deepcopy(labels):
        if _k(each['label']) != k or each['last'] < at:
            out.append(each)
            continue
        if each['first'] >= at:
            each['label'] = f'segment-{new}'
            out.append(each)
            changed = True
            continue
        out.append({'first': each['first'], 'last': at - 1, 'label': each['label']})
        out.append({'first': at, 'last': each['last'], 'label': f'segment-{new}'})
        changed = True
    return out if changed else None


def drop(labels, index):
    if not 0 <= index < len(labels):
        return None
    return [copy.deepcopy(r) for at, r in enumerate(labels) if at != index]


def duplicate(labels, index, label=None):
    if not 0 <= index < len(labels):
        return None
    out = copy.deepcopy(labels)
    extra = dict(out[index])
    if label is not None:
        extra['label'] = label
    out.append(extra)
    return out


def shift(labels, index, delta):
    """Move the boundary between range ``index`` and range ``index + 1`` (neighbours) by ``delta`` words: positive
    grows range index into the next, negative shrinks it; neither range may become empty."""
    ordered = sorted(copy.deepcopy(labels), key=lambda r: r['first'])
    if not 0 <= index < len(ordered) - 1 or delta == 0:
        return None
    left, right = ordered[index], ordered[index + 1]
    if left['last'] + 1 != right['first']:
        return None
    boundary = right['first'] + delta
    if not left['first'] < boundary <= right['last']:
        return None
    left['last'], right['first'] = boundary - 1, boundary
    return ordered


def swap(labels, index, to):
    """Range ``index`` read as ``to``: 'opener', 'neither', 'unsure', or 'segment' (the nearest segment's number - the
    range after it first, else before it)."""
    if not 0 <= index < len(labels):
        return None
    if to != 'segment':
        return relabel(labels, index, to)
    ordered = sorted(range(len(labels)), key=lambda at: labels[at]['first'])
    place = ordered.index(index)
    for at in ordered[place + 1:] + list(reversed(ordered[:place])):
        k = _k(labels[at]['label'])
        if k is not None:
            return relabel(labels, index, f'segment-{k}')
    return None


def _ranges(labels, test):
    return [at for at, r in enumerate(labels) if test(r['label'])]


def corrupt(labels, kind, rng):
    """One random corruption of ``kind`` (see KINDS): (new labels or None for 'failed', description), or None when the
    labels hold nothing it applies to."""
    labels = copy.deepcopy(labels)
    segs = segments(labels)
    if kind == 'failed':
        return None, 'the read failed'
    if kind == 'relabel':
        index = rng.randrange(len(labels)) if labels else None
        if index is None:
            return None
        choices = [f'segment-{k}' for k in segs] + ['opener', 'neither', 'unsure']
        choices = [c for c in choices if c != labels[index]['label']]
        label = rng.choice(choices)
        return relabel(labels, index, label), f'range {index} relabeled {label}'
    if kind == 'merge':
        if len(segs) < 2:
            return None
        keep, gone = rng.sample(segs, 2)
        return merge(labels, keep, gone), f'segments {keep} and {gone} read as one'
    if kind == 'merge_adjacent':
        ordered = sorted(labels, key=lambda r: r['first'])
        pairs = []
        seen = []
        for r in ordered:
            k = _k(r['label'])
            if k is not None and (not seen or seen[-1] != k):
                seen.append(k)
        pairs = [(a, b) for a, b in zip(seen, seen[1:]) if a != b]
        if not pairs:
            return None
        keep, gone = rng.choice(pairs)
        return merge(labels, keep, gone), f'neighbouring segments {keep} and {gone} read as one'
    if kind == 'split':
        sized = [(k, [p for r in labels if _k(r['label']) == k for p in range(r['first'], r['last'] + 1)])
                 for k in segs]
        sized = [(k, positions) for k, positions in sized if len(positions) > 1]
        if not sized:
            return None
        k, positions = rng.choice(sized)
        at = rng.choice(positions[1:])
        return split(labels, k, at), f'segment {k} read as two from word {at}'
    if kind == 'drop':
        if not labels:
            return None
        index = rng.randrange(len(labels))
        return drop(labels, index), f'range {index} ({labels[index]["label"]}) left unlabeled'
    if kind in ('duplicate', 'duplicate_other'):
        if not labels:
            return None
        index = rng.randrange(len(labels))
        label = None
        if kind == 'duplicate_other':
            choices = [f'segment-{k}' for k in segs] + ['opener', 'neither']
            choices = [c for c in choices if c != labels[index]['label']]
            label = rng.choice(choices)
        return duplicate(labels, index, label), f'range {index} labeled twice ({label or "same label"})'
    if kind in ('shift', 'shift_into_next'):
        ordered = normalize(labels)
        if kind == 'shift_into_next':
            # a segment's last words read as the next range's: a negative shift of a segment followed by a neighbour
            options = [at for at in range(len(ordered) - 1) if _k(ordered[at]['label']) is not None
                       and ordered[at]['last'] + 1 == ordered[at + 1]['first']
                       and ordered[at]['last'] > ordered[at]['first']]
            if not options:
                return None
            index = rng.choice(options)
            size = ordered[index]['last'] - ordered[index]['first']
            delta = -rng.randint(1, min(3, size))
        else:
            options = [at for at in range(len(ordered) - 1) if ordered[at]['last'] + 1 == ordered[at + 1]['first']]
            if not options:
                return None
            index = rng.choice(options)
            delta = rng.choice([-3, -2, -1, 1, 2, 3])
        made = shift(ordered, index, delta)
        if made is None:
            return None
        return made, f'boundary after range {index} moved {delta:+d}'
    swaps = {'opener_as_segment': ('opener', 'segment'), 'opener_as_neither': ('opener', 'neither'),
             'neither_as_segment': ('neither', 'segment'), 'segment_as_neither': ('segment', 'neither'),
             'segment_as_opener': ('segment', 'opener'), 'unsure': ('any', 'unsure')}
    if kind in swaps:
        source, to = swaps[kind]
        if source == 'any':
            candidates = list(range(len(labels)))
        elif source == 'segment':
            candidates = _ranges(labels, lambda label: _k(label) is not None)
        else:
            candidates = _ranges(labels, lambda label: label == source)
        if not candidates:
            return None
        index = rng.choice(candidates)
        made = swap(labels, index, to)
        if made is None:
            return None
        return made, f'range {index} ({labels[index]["label"]}) read as {to}'
    raise ValueError(kind)


__all__ = ['KINDS', 'corrupt', 'relabel', 'merge', 'split', 'drop', 'duplicate', 'shift', 'swap', 'normalize',
           'segments']
