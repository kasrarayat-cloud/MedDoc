"""THE TABLE CHECKER'S FIXTURE ANSWERS, built from the truth (lane B's B6k: the owner's D889). Not a test module. Made-up
words only; no AI call - every answer here is what a checker or a referee COULD answer, built by construction.

- checker_answer(case, seeded=None): the checker's answer text for a round-case spec (tests/dictation_round_cases.py,
  tests/dictation_table_patterns.py) - each table's rows in the case's order, each cell the labels and words of its TRUE
  copy (rc.true_run over each source; a writer's error - nth 0 - gives that cell no true copy, so the checker gives it
  none). ``seeded`` (kind, spot) changes it the way a wrong checker would: SEEDED_CHECKER.
- referee_answer(found, copies): the referee's answer text for the disputes ``found`` (dictation.note.labels.disputes),
  each copy 'A', 'B' or 'unsure', the labels echoing the chosen reading exactly.
- message(text): an API final message holding ``text`` as its one text block (what the replay writer returns).
- truth_referee(case, read, found): the copy a referee reading the truth picks for each dispute - A when the note's copy
  is the cell's true copy, B when the checker's is, else unsure.
- label(): this module's own letter label (tests/dictation_table_patterns.label), never the product's."""
from __future__ import annotations

import json

from tests import dictation_round_cases as rc
from tests import dictation_table_patterns as patterns

label = patterns.label
# a wrong checker, each kind applied to one cell (spot: an index into checker_cells): its copy moved to another row's copy
# of the same words, its copy dropped (the checker heard no such value), its labels shifted by one word (an echo that no
# longer holds: the read is then no read), two rows' copies swapped
SEEDED_CHECKER = ('other_copy', 'drop', 'shift', 'swap')


def checker_cells(case):
    """[(table key, row index, column, positions)] of the checker's TRUE answer for ``case``: each row of each table in the
    case's order, each column's cell the union of its sources' true copies (none when no source has one) - a word the
    truth gives two cells (one copy said for several rows) only the first's, as TABLE_RULES gives it and as the checker
    is told: a word belongs to at most one cell."""
    read = rc.transcript(case)
    out, taken = [], set()
    for key, rows in (case['tables'] or {}).items():
        for number, row in enumerate(rows):
            for column, sources in row:
                positions = sorted({at for source in sources for at in (rc.true_run(read, source) or ())} - taken)
                taken.update(positions)
                if positions:
                    out.append((key, number, column, positions))
    return out


def _answer(case, cells, template_tables):
    read = rc.transcript(case)
    tables = {key: [] for key in template_tables}
    rows = {}
    for key, number, column, positions in cells:
        rows.setdefault((key, number), []).append({'column': column, 'tags': [label(at) for at in positions],
                                                   'words': ' '.join(read.words[at].text for at in positions)})
    for (key, number), row_cells in sorted(rows.items(), key=lambda pair: (list(template_tables).index(pair[0][0]),
                                                                            pair[0][1])):
        tables[key].append({'cells': row_cells})
    return json.dumps({'tables': {key: {'rows': value} for key, value in tables.items()}})


def table_keys(template):
    return [section.key for section in template.sections if section.shape == 'table']


def checker_answer(case, template, seeded=None) -> str:
    """The checker's answer text for ``case`` (see the module); ``seeded`` (kind, spot) one SEEDED_CHECKER change."""
    cells = [list(cell) for cell in checker_cells(case)]
    if seeded is not None:
        kind, spot = seeded[0], seeded[1]
        if kind == 'other_copy':
            cells[spot][3] = list(seeded[2])
        elif kind == 'drop':
            cells.pop(spot)
        elif kind == 'shift':
            cells[spot][3] = [at + 1 for at in cells[spot][3]]
        elif kind == 'swap':
            other = seeded[2]
            cells[spot][3], cells[other][3] = cells[other][3], cells[spot][3]
        else:
            raise ValueError(kind)
    return _answer(case, [tuple(cell) for cell in cells], table_keys(template))


def shifted_echo(case, template, spot) -> str:
    """A checker answer whose one cell's labels are shifted by one word while its words stay: an echo that fails."""
    read = rc.transcript(case)
    cells = checker_cells(case)
    data = json.loads(_answer(case, cells, table_keys(template)))
    key, number, column, positions = cells[spot]
    row = data['tables'][key]['rows'][number]
    for cell in row['cells']:
        if cell['column'] == column:
            cell['tags'] = [label(at + 1) for at in positions]
    return json.dumps(data)


def referee_answer(found, copies) -> str:
    """The referee's answer text: each dispute of ``found`` its copy of ``copies`` ('A', 'B' or 'unsure'), its tags the
    chosen reading's labels exactly."""
    cells = []
    for number, (dispute, copy) in enumerate(zip(found, copies), 1):
        chosen = [] if copy == 'unsure' else dispute['printed'] if copy == 'A' else dispute['heard']
        cells.append({'id': f'C{number}', 'copy': copy, 'tags': [label(at) for at in chosen]})
    return json.dumps({'cells': cells})


def message(text) -> dict:
    """An API final message whose one text block is ``text`` (end_turn), with a usage the pricing can read."""
    return {'id': 'msg_synthetic_checker', 'type': 'message', 'role': 'assistant', 'model': 'claude-fable-5-2',
            'content': [{'type': 'text', 'text': text}], 'stop_reason': 'end_turn', 'stop_sequence': None,
            'usage': {'input_tokens': 4000, 'output_tokens': 900}}


def true_copies(case):
    """{(table key, row index, column): positions} of every cell's true copy (checker_cells)."""
    return {(key, number, column): tuple(positions) for key, number, column, positions in checker_cells(case)}


def truth_referee(case, evaluation, found) -> list:
    """The copy a referee reading the truth picks for each dispute of ``found``: 'A' when the note prints the cell's true
    copy, 'B' when the checker's copy is it (or the cell has no true copy and the checker heard none), else 'unsure'."""
    truth = true_copies(case)
    rows = {}
    for key in evaluation.template.section_keys:
        original = evaluation.original_items.get(key, [])
        for number, item_id in enumerate(original):
            rows[item_id] = (key, number)
    out = []
    for dispute in found:
        key, number = rows[dispute['item']]
        true = truth.get((key, number, dispute['column']))
        if true is not None and tuple(dispute['printed']) == true:
            out.append('A')
        elif (true is not None and tuple(dispute['heard']) == true) or (true is None and not dispute['heard']):
            out.append('B')
        else:
            out.append('unsure')
    return out


def agreeing_cells(evaluation):
    """[(table key, row index, column, positions)] a checker that hears exactly what ``evaluation``'s draft prints would
    give: each of its rows (in the note's order), each cell that prints dictated words."""
    out = []
    for key in evaluation.template.section_keys:
        if evaluation.template.section[key]['shape'] != 'table':
            continue
        rows = [item for item in evaluation.sections[key] if item.row]
        for number, item in enumerate(rows):
            for sentence in item.sentences:
                if sentence.kind == 'dictated' and sentence.positions:
                    out.append((key, number, sentence.column, sorted(sentence.positions)))
    return out


def agreeing_answer(evaluation, *, drop=(), moved=None) -> str:
    """The answer text of a checker hearing exactly what ``evaluation``'s draft prints (agreeing_cells); ``drop`` the
    (table, row index, column) cells it does not hear; ``moved`` {(table, row index, column): positions} cells it hears
    at other words."""
    transcript = evaluation.transcript
    tables = {key: [] for key in evaluation.template.section_keys
              if evaluation.template.section[key]['shape'] == 'table'}
    rows = {}
    for key, number, column, positions in agreeing_cells(evaluation):
        if (key, number, column) in drop:
            continue
        positions = list((moved or {}).get((key, number, column), positions))
        rows.setdefault((key, number), []).append({'column': column, 'tags': [label(at) for at in positions],
                                                   'words': ' '.join(transcript.words[at].text for at in positions)})
    for (key, number), cells in sorted(rows.items(), key=lambda pair: (list(tables).index(pair[0][0]), pair[0][1])):
        tables[key].append({'cells': cells})
    return json.dumps({'tables': {key: {'rows': value} for key, value in tables.items()}})
