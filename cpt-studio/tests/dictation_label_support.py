"""The labelling read's test support (lane B's B6b: the lead's D828; dictation.note.labels). Not a test module. Replay
and hand-built answers only: nothing is sent anywhere; made-up words only.

- ranges(spans, words): label ranges {first, last, label, first_word, last_word} from (first, last, label) triples,
  each echoing the transcript's words at its ends; TRUE_SPANS the made-up fixture's own (TABLE_SEGMENTS): the study and
  the deep sentence `neither`, row 1, row 2 and the perforator row each a segment, the superficial sentence and the
  impression `neither`.
- answer(ranges): the read's structured answer; message(...): it as the API's final message.
- store(dictation, template, ranges or text): the answer stored where lane T's replay writer reads it (NOTE_REPLAY_DIR,
  by the read's request sha256).
- record(dictation, state, ...): a labels record appended to the live draft's act log as the loop appends one (created
  by nobody); labelled_run(...): a settled run of the read holding an answer, as the loop leaves one.
- LabelledSession: lane B's TableSession with labels given to the checks (``labels``: ranges of a valid read, None for
  no read made, or the string 'none' for a draft with no labels record).
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path

from django.conf import settings

from dictation import models as dm
from dictation.note import checks
from dictation.note import labels as note_labels
from dictation.note import request as note_request
from tests import dictation_note_support as note_support
from tests import dictation_table_support as tables

# TABLE_SEGMENTS (S1..S7) as positions: S1 0-7, S2 8-19, S3 20-32, S4 33-38, S5 39-45, S6 46-54, S7 55-60
TRUE_SPANS = ((0, 19, 'neither'), (20, 32, 'segment-1'), (33, 38, 'segment-2'), (39, 45, 'neither'),
              (46, 54, 'segment-3'), (55, 60, 'neither'))


def words_of(texts):
    return [token for text in texts for token in text.split()]


def ranges(spans, words) -> list:
    """Label ranges from (first, last, label) triples, each echoing ``words`` at its first and last position."""
    return [{'first': first, 'last': last, 'label': label, 'first_word': words[first], 'last_word': words[last]}
            for first, last, label in spans]


def true_ranges(texts=tables.TABLE_SEGMENTS, spans=TRUE_SPANS) -> list:
    return ranges(spans, words_of(texts))


def segment_truth(texts, raw) -> list:
    """The true labels of a dictation whose every table row is said in a transcript segment of its own (the walks'):
    each segment a row's first cell cites is that row's segment, numbered in spoken order; every other transcript
    segment is about no row ('neither')."""
    cited = set()
    for table in (raw.get('tables') or {}).values():
        for row in table.get('rows', []):
            cited.add(row['cells'][0]['sources'][0]['segment'])
    order = sorted(cited, key=lambda label: int(label[1:]))
    spans, at = [], 0
    for number, text in enumerate(texts, 1):
        size = len(text.split())
        label = f'S{number}'
        spans.append((at, at + size - 1, f'segment-{order.index(label) + 1}' if label in order else 'neither'))
        at += size
    return ranges(spans, words_of(texts))


def answer(made) -> dict:
    return {'ranges': list(made)}


def message(made) -> dict:
    """``made`` (ranges, or any text) as the API's final message, usage zero."""
    data = made if isinstance(made, str) else json.dumps(answer(made), ensure_ascii=False)
    return {'id': 'msg_synthetic_labels', 'type': 'message', 'role': 'assistant', 'model': note_request.NOTE_MODEL,
            'content': [{'type': 'text', 'text': data}], 'stop_reason': 'end_turn', 'stop_sequence': None,
            'usage': {'input_tokens': 0, 'output_tokens': 0}}


def segments_of(texts):
    return [{'label': f'S{number}', 'text': text} for number, text in enumerate(texts, 1)]


def request_for(template, texts=tables.TABLE_SEGMENTS):
    return note_labels.build(template, segments_of(texts))


def store(template, made, texts=tables.TABLE_SEGMENTS, *, directory=None):
    """The read's answer ``made`` (ranges or text) for ``texts`` under ``template`` stored for the replay writer; the
    request."""
    request = request_for(template, texts)
    folder = Path(directory or settings.NOTE_REPLAY_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f'{request.sha256}.json').write_text(json.dumps(message(made), ensure_ascii=False), encoding='utf-8')
    return request


def labelled_run(dictation, template, made, texts=tables.TABLE_SEGMENTS, *, job=None, returned_model=None,
                 text_sha256=None):
    """A settled, succeeded run of the read holding ``made`` (its final message), as the loop leaves one."""
    request = request_for(template, texts)
    body = message(made)
    return dm.DictationRun.objects.create(
        dictation=dictation, job=job, purpose=dm.DictationRun.WRITE_NOTE, account=dm.DictationRun.ANTHROPIC,
        state=dm.DictationRun.SUCCEEDED, sent=False, adapter_version=note_labels.LABELS_VERSION,
        request_sha256=request.sha256, request_body=request.params,
        text_sha256=request.text_sha256 if text_sha256 is None else text_sha256,
        requested_model=note_request.NOTE_MODEL,
        returned_model=note_request.NOTE_MODEL if returned_model is None else returned_model,
        response_bytes=note_request.canonical(body), worst_case_units=0, cost_units=0)


def record(draft, state, *, run=None, kind=''):
    """A labels record appended to ``draft``'s act log, created by nobody (the loop's), as the stage appends one."""
    return dm.NoteEdit.objects.create(draft=draft, created_by=None, op=note_labels.record(
        state, kind=kind, run=run, request_sha256='', document=''))


class LabelledSession(tables.TableSession):
    """TableSession whose checks are given ``labels``: a valid read's ranges (TRUE ranges by default), None - no valid
    read (the read not made) - or 'none', a draft with no labels record (grouped by position as before B6b)."""

    def __init__(self, raw=None, texts=tables.TABLE_SEGMENTS, *, labels='true', kind='unreadable', **kwargs):
        super().__init__(raw, texts, **kwargs)
        if isinstance(labels, str) and labels == 'true':
            labels = true_ranges(texts)
        self.labels = labels
        self.kind = kind

    def given(self):
        if isinstance(self.labels, str) and self.labels == 'none':
            return None
        if self.labels is None:
            return (checks.LABELS_NOT_READ, self.kind)
        return (checks.LABELS_READ, self.labels)

    def evaluation(self):
        return checks.evaluate(self.template, self.answer, note_support.segs(*self.texts), acts=self.acts,
                               typed=self.typed, name_to_print=self.name, username=self.username,
                               other_templates=self.others, practice_name=self.practice, labels=self.given())


def uuid_text():
    return str(uuid.uuid4())
