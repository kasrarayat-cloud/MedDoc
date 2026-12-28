"""The day of service from the two reads that run first (2026-12-27; agents judge, code carries: D568): of a document
nobody typed a date for, the specialty check's reads A (the text, with citations) and B (the pages as printed) are asked
its date of service too, so a day both of them find is known before the coder's first request. No send of its own.

- The question of the date is the bulk upload's (studio.dates), each read's own, word for word but for the one sentence
  that ended the reply with the date: here the reply ends with the verdict, asked for by today's text of the read, byte
  for byte (studio.fable.specialty). Everything else of the request is the check's.
- Two answers, never mixed up: each block is known by its exact keys. The verdict is the reply's last block, read by
  studio.fable.specialty.read_answer as ever; the date is the one block date_block finds, for studio.dates' own readers
  and guards. A reply that loses its form loses the date, the verdict or both; it never gives one for the other.
- The referee is told of no date: its request is today's.

Django-free, and studio.fable.client is imported inside request() only: the web never loads the SDK (R2-4;
tests/test_web_process.py)."""
from __future__ import annotations

from .. import dates
from . import prompts
from . import result as fable_result
from . import specialty as fable_specialty

TEXT, PAGES = fable_specialty.TEXT, fable_specialty.PAGES  # the reads asked for the date: A and B
# exactly the keys of each read's answer about the date, as its question shows them
KEYS = {TEXT: {'date', 'quote', 'page'}, PAGES: {'date', 'words', 'page', 'where', 'event', 'this_encounter'}}
_BOTH = ('You answer two questions about this document, in this order, each with its own JSON block - never one block '
         'for both. The first is its date of service: the practice entered none. The second is its specialty, and your '
         'reply ends with that answer. Neither answer depends on the other.')
DATE_QUESTIONS = {
    TEXT: prompts.anchored(dates.INSTRUCTION, [
        ('Then end your reply with the answer as one JSON block and nothing after it:',
         'Then write the answer to this question as one JSON block:')]),
    PAGES: prompts.anchored(dates.VIEWER_INSTRUCTION, [
        ('End your reply with the answer as one JSON block and nothing after it:',
         'Write the answer to this question as one JSON block:')])}
_SECOND = "Second question. Is the care this document records the work of one of the practice's specialties?"


def instruction(practice, *, purpose: str) -> str:
    """Read A's (TEXT) or read B's (PAGES) user text: the date's question, then today's text of that read."""
    return '\n\n'.join((_BOTH, f'First question. {DATE_QUESTIONS[purpose]}', _SECOND,
                        fable_specialty.instruction(practice, cite=purpose == TEXT)))


def request(document, *, purpose: str, practice, effort: str, a=None, b=None, model=None):
    """studio.fable.specialty.request, with the date asked of reads A and B as well: the same variant of ``document``,
    system text, model and effort. Any other ``purpose`` is that function's own: the referee's request is today's."""
    if purpose not in KEYS:
        return fable_specialty.request(document, purpose=purpose, practice=practice, effort=effort, a=a, b=b,
                                       model=model)
    from . import client as fable_client  # here, not at the top: the web never loads the SDK (R2-4)

    return fable_client.build_request(
        system=fable_specialty.SYSTEMS[purpose],
        document=fable_specialty.variant(document, citations=purpose != PAGES),
        instruction=instruction(practice, purpose=purpose), effort=effort, model=model)


def date_block(message, purpose: str) -> dict:
    """A message holding the ONE fenced block of ``message`` with exactly the date's keys, for studio.dates' readers;
    {}, which holds no date, when there is none, more than one, or none that is strict JSON."""
    text, found = fable_result.message_text(message), []
    for block in fable_result._fenced_blocks(text):
        parsed, value = fable_result._loads(text[block.body:block.end])
        if parsed and isinstance(value, dict) and set(value) == KEYS[purpose]:
            found.append(text[block.start:block.after])
    return {'content': [{'type': 'text', 'text': found[0]}]} if len(found) == 1 else {}
