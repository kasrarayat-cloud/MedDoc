"""Test support for D609's line check (dictation.note.linecheck) and, since lane B's B1 (BUILD-PLAN 3.6), its check
over each table row: the answer to the check the dictation loop would send now, written where lane T's ReplayNoteWriter
reads it (NOTE_REPLAY_DIR, by the request's sha256), and the queued check_lines job run on lane W's own loop. Replay only:
nothing is sent anywhere. Synthetic data only."""
import json
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from dictation import models as dm
from dictation import worker
from dictation.note import compose
from dictation.note import linecheck
from dictation.note import request as note_request
from dictation.note import stage


def request_now(dictation):
    """(request, lines, rows, context) of the check the loop would send for ``dictation``'s live draft as it stands now."""
    return linecheck.for_check(compose.load(dictation), stage.confirmed_transcript(dictation))


def message(answer) -> dict:
    """``answer`` (the check's structured answer, or any text) in the API's final-message shape, usage zero."""
    data = answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)
    return {'id': 'msg_synthetic_line_check', 'type': 'message', 'role': 'assistant', 'model': note_request.NOTE_MODEL,
            'content': [{'type': 'text', 'text': data}], 'stop_reason': 'end_turn', 'stop_sequence': None,
            'usage': {'input_tokens': 0, 'output_tokens': 0}}


def answer_for(lines, contradicted=None, rows=(), parts=()) -> dict:
    """Every line and every table row agrees, but those ``contradicted`` names ({line or row id, or its text: the
    quote}): `lines` when lines are asked, `rows` when rows are (a check of a note with no row asks for `lines` alone);
    and - the lead's D811 (3) - `parts` when row items are (linecheck.asked_parts), each answered "no" (no mark) but
    those ``contradicted`` names by the part's id, whose value is the answer ('yes' or 'unsure')."""
    contradicted = contradicted or {}

    def quoted(asked):
        return contradicted.get(asked['id'], contradicted.get(asked['text']))
    answer = {}
    if lines:
        answer['lines'] = [{'id': f'L{at}', 'contradicted': quoted(line) is not None, 'quote': quoted(line) or ''}
                           for at, line in enumerate(lines, 1)]
    if rows:
        answer['rows'] = [{'id': f'R{at}', 'wrong': quoted(row) is not None, 'quote': quoted(row) or ''}
                          for at, row in enumerate(rows, 1)]
    if parts:
        answer['parts'] = [{'id': f'P{at}', 'says': contradicted.get(part['id'], 'no')} for at, part in enumerate(parts, 1)]
    return answer


def store_answer(dictation, contradicted=None, *, answer=None, directory=None):
    """The answer to the check the loop will send now, stored for the replay writer; (request, lines)."""
    request, lines, rows, _ = request_now(dictation)
    parts = linecheck.asked_parts(compose.load(dictation).evaluation)  # D811 (3): the row items it asks of
    body = message(answer_for(lines, contradicted, rows, parts) if answer is None else answer)
    folder = Path(directory or settings.NOTE_REPLAY_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f'{request.sha256}.json').write_text(json.dumps(body, ensure_ascii=False), encoding='utf-8')
    return request, lines


def run_queued(dictation, contradicted=None, *, answer=None, store=True):
    """The queued check_lines job of ``dictation`` (its answer stored first) marked running as lane W's claim marks it
    and run by lane W's own run_job - claimed here directly, since the walks' replayed notes leave their write_note job
    running: its job state."""
    if store:
        store_answer(dictation, contradicted, answer=answer)
    job = dm.DictationJob.objects.filter(dictation_id=dictation.pk, kind=dm.DictationJob.CHECK_LINES,
                                         state=dm.DictationJob.QUEUED).order_by('id').first()
    if job is None:
        raise AssertionError('no line check of this dictation is queued')
    dm.DictationJob.objects.filter(pk=job.pk).update(state=dm.DictationJob.RUNNING, started_at=timezone.now(),
                                                     attempts=job.attempts + 1)
    job.refresh_from_db()
    return worker.run_job(job)


def check_now(dictation, user, contradicted=None, *, answer=None):
    """Sign's first step as the route takes it (one check_lines job for the live draft), then run as above."""
    draft = compose.live_draft(dictation)
    dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.CHECK_LINES, requested_by=user,
                                   params={'draft': draft.pk})
    return run_queued(dictation, contradicted, answer=answer)
