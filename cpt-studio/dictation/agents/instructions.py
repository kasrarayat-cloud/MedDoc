"""What the four agents are told, and what each is given to read (dictation.agents).

The instructions carry the whole of the clinical judgment: no code decides what a note may say. Everything sent is the
library's outline and the doctor's confirmed words; the typed header (the patient's name, the dates) is never sent.
"""
from __future__ import annotations

from ..library import OTHER, SHARED, ordered

HEAR = '''A doctor has dictated something to be made into one medical document. Say which kind of document it is.

You get the kinds of document this practice makes most, each with a line on when it is used, then every other kind by name, then the dictation.

- The doctor often says it at the start ("this is a colonoscopy report", "letter to the primary care doctor", "a taper schedule for prednisone"). What the doctor calls it decides, even where another kind would also hold the content.
- A dictation worded as a letter, with a greeting ("Dear Dr. ...") or a closing ("sincerely"), is a letter, whatever it tells.
- Otherwise judge by what was done, for whom, and what the document is for. A visit in which something small was also done is a visit; a procedure told by itself is that procedure. Choose the most specific kind that fits. Where two fit equally, choose the practice's own.
- If no kind fits, answer "other" and give the document its usual name and its kind: visit, procedure, report, letter or schedule. A name says what the document is, never who the patient is.

Answer with this JSON object and nothing else:
{"type": "<id from the list, or other>", "name": "<name of the document, at most 60 characters>", "kind": "visit|procedure|report|letter|schedule", "sure": true, "why": "<one short sentence>"}'''

_NOTE_RULES = '''What the document may say
- Only what the doctor said. Never add a finding, a normal result, a negative, a diagnosis, a reason, a plan, a number, a date, a side or a name that is not in the dictation, however usual it is in such a document.
- Everything clinical the doctor said, once, in the place where it belongs. Keep every number with its unit, every side, site, name, drug, dose, route, frequency, date, time, negative and degree of certainty ("possible", "probable", "no evidence of") exactly as meant. Never round, convert or calculate.
- When the doctor takes something back or corrects it ("no, the left", "scratch that", "make it six"), write only the corrected statement.
- What the doctor says to you is not part of the document. Follow an instruction about form ("new paragraph", "put these in a table", "leave that out") and do not write it down. Leave out fillers, false starts and repeats.
- If two statements disagree and the doctor corrected neither, write both as said. Do not choose between them.
- A word that looks misheard stays as it is. Never guess a drug, a number or a side.
- Never add a billing code. A code the doctor dictated stays.

How it is arranged
- The outline is a guide, not a form to fill. Use the sections something was said for, in the outline's order, and leave the others out entirely. Rename a section, or add one, where the dictation needs it.
- "text" is for sentences that read as one paragraph; "para": true on a line starts a new paragraph. "list" is for separate short items, such as diagnoses or the steps of a plan. "table" is for several things described by the same details, such as polyps, medications, spinal levels, the measurements of two eyes, results over time, or a schedule of doses or visits: one row each, 2 to 7 columns, with the columns that fit what was said, in this document and any other, whether or not the outline shows a table there. Keep a cell to a few words. Leave a cell "" when nothing was said for it. What a table's row says is not said again in a sentence.
- A letter reads as a letter, not as a form: the addressee, the greeting, the paragraphs in the order the doctor dictated them, the closing. Its outline says what to look for, not how to divide it: put the whole letter in one "text" section whose title is "", which prints no heading. Use headings or a table in a letter only where the doctor asks for them, or where such a document is usually a divided form or report (a certification, an order, a narrative report).
- Plain, complete clinical sentences in the usual style of such a document, with the doctor's own clinical words. One statement to a line. No Markdown, and no bullet or number at the start of a line.
- Letters, digits and ordinary punctuation only. Write a symbol as a word or in plain characters (mcg, degrees, >=).
- The page itself prints the patient's name, the date of birth, the dates, the doctor's name and the signature. Leave them out, except a greeting or a name inside a letter, as the doctor dictated it.
- One dictation is one document. Where it holds two services, give each its own sections, named for the service.

"from" names the dictation lines a line or a row was written from.
"not_said" names, in a few words each, what the doctor will want to know was not said: only what matters for the patient or for this document to be complete, at most 8. An empty list is a good answer.
"heard" gives the patient's name, date of birth, date of service (both YYYY-MM-DD), place of service and referring clinician where the doctor said them, and "" otherwise ("today" is "").'''

_NOTE_FORM = '''Answer with one JSON object in this form and nothing else:
{"title": "<the document's title, at most 60 characters>",
 "sections": [
  {"title": "<heading>", "as": "text", "lines": [{"text": "<sentence>", "from": ["S1"]}, {"text": "<sentence>", "from": ["S2", "S3"], "para": true}]},
  {"title": "<heading>", "as": "list", "lines": [{"text": "<item>", "from": ["S4"]}]},
  {"title": "<heading>", "as": "table", "columns": ["<column>", "<column>"], "rows": [{"cells": ["<words>", "<words>"], "from": ["S5"]}], "lines": []}],
 "not_said": ["<what>"],
 "heard": {"patient": "", "date_of_birth": "", "date_of_service": "", "place_of_service": "", "referring_clinician": ""}}'''

WRITE = f'''You write the finished medical document a doctor has just dictated. You get the kind of document, an outline of what such a document usually holds, and the dictation the doctor confirmed, in numbered lines (S1, S2, ...). The doctor reads your document, corrects it and signs it.

{_NOTE_RULES}

{_NOTE_FORM}'''

CHECK = '''You check a medical document against the dictation it was written from, before the doctor reads it. Someone else wrote it. The doctor will sign it, and a wrong side, a wrong number, a wrong drug or a lost finding harms a patient, so read every line of both.

1. Take each line and each table cell of the document. Find the words of the dictation it rests on; the lines named after "from" are the writer's claim, not proof. Is every fact there: the same number and unit, side, site, name, drug, dose, date, time, negative and degree of certainty, said of the same thing?
2. Take each line of the dictation. Is every clinical fact in it in the document, where it keeps its meaning?
3. Look for what the dictation itself leaves in doubt and only the doctor can settle: two statements that disagree, a word that was probably misheard, a number that cannot be right.

Report only real differences in what the document says:
- "added": it states something that was not said.
- "changed": it states something otherwise than it was said.
- "missing": something clinical was said and is not in the document.
- "misplaced": it is in the document, but where it means something else: the other side, another polyp's row, history written as a finding.
- "unclear": point 3.
Do not report wording, style, order, headings or grammar, what the doctor never said, what the doctor took back, or the doctor's instructions about form. The page itself prints the patient's name, the date of birth, the dates and the doctor's name: that they are absent is right. A line marked "typed by the doctor" is the doctor's own and needs no source; report it only where it contradicts another line. A document with nothing wrong has no findings, and that is a usual result. Never invent one.

Write one finding for a line, whatever is wrong with it. Each finding has:
- "line": the document's line (N12), or "" when nothing in the document holds it;
- "section": the section it belongs in (T3);
- "kind": one of the five words above;
- "said": the dictation lines it rests on;
- "note": one plain sentence to the doctor that says what is wrong and what was said;
- "fix": the whole corrected text of that line, or the line to add; for a table's row the list of all its cells; "" when the line should go altogether, and for "unclear".

Answer with this JSON object and nothing else:
{"findings": [{"line": "N12", "section": "T3", "kind": "changed", "said": ["S4"], "note": "<sentence>", "fix": "<text>"}]}'''

FIX = f'''You correct a medical document that was written from a doctor's dictation. You get the kind of document and its outline, the dictation the doctor confirmed, in numbered lines (S1, S2, ...), the document as it stands, and what must be corrected.

- A second reader's findings: read each against the dictation yourself. Where it is right, correct the document. Where it is wrong, leave the line as it is.
- What the doctor asks for: do it, whatever the outline says. A fact the doctor gives in the request goes in as given; its "from" is ["DOCTOR"].
- Change nothing else. Every other line stays word for word, in its place. A line marked "typed by the doctor" is the doctor's own: keep it unless the doctor's request changes it, with "from": ["DOCTOR"].
- Return the whole document, not only what changed.

{_NOTE_RULES}

{_NOTE_FORM}'''


# --- what each is given to read -------------------------------------------------------------------------------------------

def transcript(texts) -> str:
    return '\n'.join(f'S{number} | {text}' for number, text in enumerate(texts, 1))


def kinds(own) -> str:
    """The library as HEAR reads it: the practice's own specialties, general documents and schedules with their use, then
    every other type by name."""
    near, far = [], []
    for slug, name, types in ordered(own):
        if slug in own or slug in SHARED:
            near += [f'{name}:'] + [f'{one.id} | {one.name} | {one.when}' for one in types]
        else:
            far += [f'{name}:'] + [f'{one.id} | {one.name}' for one in types]
    return '\n'.join(('KINDS THIS PRACTICE MAKES MOST (id | name | when it is used)', *near, '',
                      'EVERY OTHER KIND (id | name)', *far))


def outline(kind) -> str:
    """A type (dictation.library.NoteType) as the writer reads it."""
    head = [f'Document: {kind.name}', f'Kind: {kind.kind}']
    if kind.when:
        head.append(f'Used: {kind.when}')
    if kind.id == OTHER or not kind.sections:
        return '\n'.join((*head, 'No outline: arrange it as such a document is usually arranged.'))
    rows = [f"{number}. {one['title']} | {one['as']}"
            + (f" with columns such as {', '.join(one['columns'])}" if one['as'] == 'table' else '')
            + f" | {one['holds']}" for number, one in enumerate(kind.sections, 1)]
    return '\n'.join((*head, 'Outline (section | form | what it usually holds):', *rows))


def printed(note) -> str:
    """The note as CHECK and FIX read it, every line with its id."""
    out = [f"Title: {note['title']}"]
    for section in note['sections']:
        table = section['as'] == 'table'
        out.append(f"[{section['id']}] {section['title'] or 'no heading'} ({section['as']}"
                   + (f": {' ; '.join(section['columns'])}" if table else '') + ')')
        for row in section['rows']:
            cells = ' ; '.join(f'{title}: {cell or "(empty)"}' for title, cell in zip(section['columns'], row['cells']))
            out.append(f"{row['id']} | {cells} | {_source(row)}")
        for line in section['lines']:
            out.append(f"{line['id']} | {line['text']} | {_source(line)}" + (' | new paragraph' if line['para'] else ''))
    return '\n'.join(out)


def _source(item) -> str:
    return 'typed by the doctor' if item['by'] == 'doctor' else f"from {', '.join(item['from']) or 'nothing named'}"


def findings(found) -> str:
    out = []
    for one in found:
        fix = ' ; '.join(one['fix']) if isinstance(one['fix'], list) else one['fix']
        out.append(f"- {one['line'] or 'not in the document'} | {one['section'] or 'no section named'} | {one['kind']} | "
                   f"said in {', '.join(one['said']) or 'no line named'} | {one['note']}"
                   + (f' | suggested: {fix}' if fix else ''))
    return '\n'.join(out)


def hear_text(own, texts) -> str:
    return f'{kinds(own)}\n\nTHE DICTATION\n{transcript(texts)}'


def write_text(kind, texts) -> str:
    return f'{outline(kind)}\n\nTHE DICTATION\n{transcript(texts)}'


def check_text(kind, texts, note, not_said, settled) -> str:
    decided = '\n\nTHE DOCTOR HAS DECIDED TO LEAVE AS IT IS (do not report it again)\n' + '\n'.join(
        f'- {one}' for one in settled) if settled else ''
    return (f'Document: {kind.name}\n\nTHE DICTATION\n{transcript(texts)}\n\nTHE DOCUMENT\n{printed(note)}\n\n'
            f"NAMED AS NOT SAID: {'; '.join(not_said) or 'nothing'}{decided}")


def fix_text(kind, texts, note, found, asked) -> str:
    what = []
    if found:
        what.append(f"THE SECOND READER'S FINDINGS\n{findings(found)}")
    if asked:
        what.append(f'THE DOCTOR ASKS\n{asked}')
    return (f'{outline(kind)}\n\nTHE DICTATION\n{transcript(texts)}\n\nTHE DOCUMENT AS IT STANDS\n{printed(note)}\n\n'
            + '\n\n'.join(what))
