"""The walk's answers file, for the doctor's remaining questions (FEATURES-SPEC R3-18 and 8.4 step 4; D-X-76;
decisions-2 Q9): built from a document's key, the reader's question-to-point mapping (the adjudications file the scorer
reads) and the round's export, and sent by ``ops/walk.cjs --encounter <id> --answers <file>`` in ONE send through the
page.

- Every question of the round that the reader mapped (adjudications ``mapping``: '<round>:<question key>' -> a decision
  point of the key) is answered with that point's ``doctor_answer`` - or, for an answerable point (A1, A2: the document
  states it) that has none, its first accepted value, as the doctor would say it. The page names a question
  uuid5(round id, question key) (studio/decisions.py question_id), computed here from the export's round id.
- ``use_all_found`` is always true: the walk sends "Use all found answers" in the same send as the key's answers (D-X-76;
  an untouched found answer is neither used nor rejected, D-F-35). A question whose found answer is used gets no typed
  answer from the walk (the page sends none for it).
- ``service_date``: the key's ``doctor_correction.service_date`` where a point carries one (decisions-2 Q9: the walk
  sends the corrected date from the key), whether or not the coder asked about the date - the doctor corrects a date he
  knows is wrong - unless it is the date entered at upload already; null otherwise. A key with two different
  corrections is refused.
- A question no point covers (unmapped), or mapped to a point with nothing to say, is left: listed by its key on stderr
  for the reader, never guessed.

Command line (the lead's; for a gate document inside the seal - the file holds the key's answers, so it stays there):

    python -B ops/eval/answers_file.py --key KEY.json --adjudications ADJ.json --export EXPORT.json --encounter UUID \
        [--round N] --out ANSWERS.json

Writes the answers file (schema cpt-studio-walk-answers@1, mode 0600) and prints counts only on stderr: the questions
answered, the question keys left, and whether a corrected date is sent. Exit 0, or 2 when nothing is written.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from pathlib import Path

ANSWERS_SCHEMA = 'cpt-studio-walk-answers@1'
KEY_SCHEMA = 'cpt-studio-eval-key@r3'
ADJUDICATIONS_SCHEMA = 'cpt-studio-eval-adjudications@1'
EXPORT_SCHEMA = 'cpt-studio-eval-export@1'
ANSWERABLE = ('A1', 'A2')
MAX_ANSWER_CHARS = 2000  # studio/decisions.py: an answer of at most 2,000 characters


class AnswersFileError(ValueError):
    """An input the answers file cannot be built from (a wrong schema, no such encounter or round, two corrections)."""


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def question_id(round_id: str, key) -> str:
    """The id the customer page gives a question of a round: uuid5 of the round's id and the question's own id
    (studio/decisions.py question_id)."""
    return str(uuid.uuid5(uuid.UUID(str(round_id)), str(key)))


def doctor_words(point: dict):
    """What the doctor answers for a decision point: its doctor_answer, else (an answerable point) its first accepted
    value; None when the key gives neither."""
    words = point.get('doctor_answer')
    if isinstance(words, str) and words.strip():
        return words.strip()
    if point.get('class') in ANSWERABLE:
        accepted = [value for value in _list(point.get('accept')) if isinstance(value, str) and value.strip()]
        if accepted:
            return accepted[0].strip()
    return None


def build(key: dict, adjudications: dict, export: dict, encounter_id: str, round_number=None) -> tuple:
    """(the answers file, a summary of counts and keys) for one encounter of an export."""
    if _dict(key).get('schema') != KEY_SCHEMA:
        raise AnswersFileError(f'not a key of schema {KEY_SCHEMA}')
    if _dict(adjudications).get('schema') != ADJUDICATIONS_SCHEMA:
        raise AnswersFileError(f'not an adjudications file of schema {ADJUDICATIONS_SCHEMA}')
    if _dict(export).get('schema') != EXPORT_SCHEMA:
        raise AnswersFileError(f'not an export of schema {EXPORT_SCHEMA}')
    encounter = next((item for item in _list(export.get('encounters')) if _dict(item).get('id') == encounter_id), None)
    if encounter is None:
        raise AnswersFileError('the export holds no such encounter')
    rounds = sorted((item for item in _list(encounter.get('rounds')) if isinstance(item, dict)),
                    key=lambda item: item.get('number') or 0)
    chosen = rounds[-1] if rounds and round_number is None else next(
        (item for item in rounds if item.get('number') == round_number), None)
    if chosen is None:
        raise AnswersFileError('the encounter has no such round')
    if chosen.get('state') != 'done':
        raise AnswersFileError(f"round {chosen.get('number')} is {chosen.get('state')}, not done: its questions are not "
                               f'the doctor\'s yet')
    points = {item['dp']: item for item in _list(key.get('decision_points')) if isinstance(item, dict) and 'dp' in item}
    mapping = _dict(adjudications.get('mapping'))
    answers, left = [], []
    for question in _list(chosen.get('questions')):
        if not isinstance(question, dict) or question.get('id') in (None, ''):
            continue
        place = f"{chosen.get('number')}:{question.get('id')}"
        point = points.get(mapping.get(place))
        words = doctor_words(point) if point else None
        if words is None or len(words) > MAX_ANSWER_CHARS:
            left.append(str(question.get('id')))
            continue
        answers.append({'question_id': question_id(chosen['id'], question.get('id')), 'text': words})
    corrections = sorted({_dict(item.get('doctor_correction')).get('service_date') for item in points.values()
                          if _dict(item.get('doctor_correction')).get('service_date')})
    if len(corrections) > 1:
        raise AnswersFileError('the key carries two different date corrections')
    entered = _dict(chosen.get('context')).get('service_date')
    service_date = corrections[0] if corrections and corrections[0] != entered else None
    out = {'schema': ANSWERS_SCHEMA, 'encounter': encounter_id, 'round': chosen.get('number'), 'answers': answers,
           'use_all_found': True, 'service_date': service_date}
    summary = {'round': chosen.get('number'), 'answered': len(answers), 'left': left, 'date_sent': service_date is not None,
               'date_as_entered': bool(corrections) and service_date is None}
    return out, summary


def _read(path) -> dict:
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build the walk's answers file from the key (content stays in the file).")
    parser.add_argument('--key', required=True)
    parser.add_argument('--adjudications', required=True)
    parser.add_argument('--export', required=True)
    parser.add_argument('--encounter', required=True)
    parser.add_argument('--round', type=int)
    parser.add_argument('--out', required=True)
    args = parser.parse_args(argv)
    try:
        out, summary = build(_read(args.key), _read(args.adjudications), _read(args.export), args.encounter, args.round)
        target = Path(args.out)
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, 'w', encoding='utf-8') as handle:
            handle.write(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
    except (AnswersFileError, OSError, ValueError, KeyError) as exc:
        print(f'no answers file: {type(exc).__name__}: {exc}', file=sys.stderr)
        return 2
    date = 'sent' if summary['date_sent'] else 'not sent'
    if summary['date_as_entered']:
        date += " (the key's correction is the date entered at upload)"
    print(f"round {summary['round']}: {summary['answered']} question(s) answered; left {summary['left'] or 'none'}; "
          f'corrected date {date}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
