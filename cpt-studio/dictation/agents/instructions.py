"""What the four agents are told, and what each is given to read (dictation.agents).

The instructions carry the whole of the clinical judgment: no code decides what a note may say. Everything sent is the
library's outline, the doctor's confirmed words and, to every agent but the one that names the kind, the day these were
recorded on; the typed header (the patient's name, the dates) is never sent. For an addendum there is one paragraph more in
each instruction, and the signed documents it is read beside, without their headers. A visit recorded whole has instructions
of its own (dictation.agents.visit_words).
"""
from __future__ import annotations

from ..library import OTHER, SHARED, ordered
from .note import BY_REQUEST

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
- Everything clinical the doctor said, once, in the place where it belongs. Keep every number with its unit, every side, site, name, drug, dose, route, frequency, date, time, negative and degree of certainty ("possible", "probable", "no evidence of") exactly as meant. Never round, convert or calculate, with one exception: where the doctor gives a schedule as a rule that fixes every step ("40 mg a day for a week, then down by 10 mg every week until off"), write out each step the rule gives, one row each, in the doctor's own terms (days, weeks, cycles), and keep the rule itself in a line below. Where the rule leaves a start, an end or a step open, write the rule alone.
- Where the doctor gave the date of one step of such a schedule, every other step still to come gets its date too, reckoned from that one, wherever there can be no doubt about the day; such a date counts as said. A step that lay behind them when they spoke has a date only if they gave it. There is doubt where the rule can be counted in two ways ("monthly"; "weekly for four weeks, then every eight weeks", for the steps after the change); where a step after the dated one had come due by the day they spoke; and where anything else they say puts in question whether the course still runs by the rule (a step missed, moved, held or late; the patient "still on the 40" when the 30 was due). There write only the dates they gave, and keep the rule, unless they say how it goes on (on schedule; the others stay; the later ones move with it; from a new date): then reckon by what they say. The day the dictation was recorded stands above it only to show which year is meant and what is still to come. Take nothing else from it: do not write it down, add no year to any other date, and leave "today", "tomorrow", "next Thursday" and "in two weeks" as they were said.
- A dose or a measurement said without its unit gets the unit it always comes in at such a number ("lisinopril 20" is 20 mg, "aortic root 3.6" is 3.6 cm). Where more than one is possible, leave it out and name it in "not_said".
- When the doctor takes something back or corrects it ("no, the left", "scratch that", "make it six"), write only the corrected statement.
- What the doctor says to you is not part of the document. Follow an instruction about form ("new paragraph", "put these in a table", "leave that out") and do not write it down. Leave out fillers, false starts and repeats.
- If two statements disagree and the doctor corrected neither, write both as said. Do not choose between them.
- A word that looks misheard stays as it is. Never guess a drug, a number or a side.
- Never add a billing code. A code the doctor dictated stays.

How it is arranged
- The outline is a guide, not a form to fill. Use the sections something was said for, in the outline's order, and leave the others out entirely. Rename a section, or add one, where the dictation needs it.
- "text" is for sentences that read as one paragraph; "para": true on a line starts a new paragraph. "list" is for separate short items, such as diagnoses or the steps of a plan. "table" is for several things described by the same details, such as polyps, medications, spinal levels, the measurements of two eyes, results over time, or a schedule of doses or visits: one row each, 2 to 7 columns, with the columns that fit what was said, in this document and any other, whether or not the outline shows a table there. Every column has a short title of its own, the first one too. Every row has exactly one cell for each column: a few words, or "" when nothing was said for it. What a table's row says is not said again in a sentence.
- A letter reads as a letter, not as a form: the addressee, the greeting, the paragraphs in the order the doctor dictated them, the closing. Its outline says what to look for, not how to divide it: put the whole letter in one "text" section whose title is "", which prints no heading. Use headings or a table in a letter only where the doctor asks for them, or where such a document is usually a divided form or report (a certification, an order, a narrative report).
- Plain, complete clinical sentences in the usual style of such a document, with the doctor's own clinical words. One statement to a line. No Markdown, and no bullet or number at the start of a line.
- Letters, digits and ordinary punctuation only. Write a symbol as a word or in plain characters (mcg, degrees, >=).
- The page itself prints the patient's name and date of birth, the date of service, the doctor's own name and the signature. Leave those out, except a greeting or a name inside a letter, as the doctor dictated it. Every other date belongs in the document (of admission, discharge, surgery, injury or onset, of a test, of the next visit), and so does everyone named in a role (surgeon, assistant, anesthesia, attending).
- One dictation is one document. Where it holds two services, give each its own sections, named for the service.

"from" names the dictation lines a line or a row was written from.
"not_said" names, in a few words each, what the doctor will want to know was not said: only what matters for the patient or for this document to be complete, at most 8. An empty list is a good answer.
"heard" gives the patient's name, date of birth, date of service (both YYYY-MM-DD), place of service and referring clinician where the doctor said them, and "" otherwise ("today" is "").'''

_NOTE_FORM = '''Answer with one JSON object in this form and nothing else:
{"title": "<the document's title, at most 60 characters>",
 "sections": [
  {"title": "<heading, at most 80 characters>", "as": "text", "lines": [{"text": "<sentence>", "from": ["S1"]}, {"text": "<sentence>", "from": ["S2", "S3"], "para": true}]},
  {"title": "<heading>", "as": "list", "lines": [{"text": "<item>", "from": ["S4"]}]},
  {"title": "<heading>", "as": "table", "columns": ["<column title, at most 40 characters>", "<column title>"], "rows": [{"cells": ["<words>", "<words>"], "from": ["S5"]}], "lines": []}],
 "not_said": ["<what>"],
 "heard": {"patient": "", "date_of_birth": "", "date_of_service": "", "place_of_service": "", "referring_clinician": ""}}'''

WRITE = f'''You write the finished medical document a doctor has just dictated. You get the kind of document, an outline of what such a document usually holds, and the dictation the doctor confirmed, in numbered lines (S1, S2, ...). The doctor reads your document, corrects it and signs it.

{_NOTE_RULES}

{_NOTE_FORM}'''

CHECK = '''You check a medical document against the dictation it was written from, before the doctor reads it. Someone else wrote it. The doctor will sign it, and a wrong side, a wrong number, a wrong drug or a lost finding harms a patient, so read every line of both.

1. Take the document's title, each heading, each column title, each line and each table cell. Find the words of the dictation it rests on; the lines named after "from" are the writer's claim, not proof. Is every fact there: the same number and unit, side, site, name, drug, dose, date, time, negative and degree of certainty, said of the same thing? Where a table writes out the steps of a rule the doctor gave ("down by 10 mg every week until off"), work out every step yourself and compare: a step the rule gives was said. Where the doctor gave the date of one of the steps, every other step still to come has its date too, wherever there can be no doubt about the day: reckon each from that one, and compare; a date reckoned so was said. Of any other step a date is "added" unless the doctor gave it: of one that lay behind them when they spoke; where the rule can be counted in two ways ("monthly"; "weekly for four weeks, then every eight weeks", for the steps after the change); where a step after the dated one had come due by the day they spoke; and where anything else they say puts in question whether the course still runs by the rule (a step missed, moved, held or late; the patient "still on the 40" when the 30 was due). But where they say how it goes on (on schedule; the others stay; the later ones move with it; from a new date), reckon by what they say. The day the dictation was recorded stands above it only to show which year these dates are in and what is still to come; nothing else in the document can rest on it, no year beside another date either. A dose or a measurement that was said without its unit rightly has the one it always comes in at such a number; where more than one is possible, a unit nobody said is "added".
2. Take each line of the dictation. Is every clinical fact in it in the document, where it keeps its meaning?
3. Look for what the dictation itself leaves in doubt and only the doctor can settle: two statements that disagree, a word that was probably misheard, a number that cannot be right, a weekday that does not fit its date (where other dates were reckoned from it, say that too).

The doctor may have worked on the document since, and their word stands above the dictation. A line "typed by the doctor" needs no source. What they decided is listed after the document. Never report either as wrong, nor what they changed or deleted as missing. A line from "the doctor's request" rests on what they asked for in writing, which is in that list: check it against that. Only where the doctor's own word contradicts another line of the document, report that as "unclear". So too where what they typed, in a line, the title or a heading, looks like a slip of the hand: it says something else than they dictated, which would harm if it were a mistake, and nothing shows that they meant it (a dose ten times the one they said, the other side, a drug whose name is nearly the same, a "no" that is gone). What may as well be a change of mind is theirs: do not ask. Nor ask again what they have answered; but a new slip is a new question, in the same line too.

Report only real differences in what the document says:
- "added": it states something that was not said.
- "changed": it states something otherwise than it was said.
- "missing": something clinical was said and is not in the document.
- "misplaced": it is in the document, but where it means something else: the other side, another polyp's row, history written as a finding.
- "unclear": point 3.
Do not report wording, style, order or grammar; how a title or a heading is worded, unless it states something wrong; what the doctor never said, took back, or said only about the document's form; or what already waits for the doctor's answer. Of what is named as not said the doctor is told, not asked: a doubt of point 3 that stands only there is reported all the same. The page itself prints the patient's name and date of birth, the date of service and the doctor's own name: that they are absent is right. Every other date that was said belongs in the document. A document with nothing wrong has no findings, and that is a usual result. Never invent one.

Write one finding for a line, whatever is wrong with it, with the one correction that puts all of it right. Each finding has:
- "kind": one of the five words above;
- "line": what it is about: the document's line (N12), "title" for its title, the section (T3) for a heading or a column title, or "" when nothing in the document holds it;
- "said": the dictation lines it rests on;
- "note": one plain sentence to the doctor that says what is wrong and what was said, without line numbers;
- "do": what puts it right:
  "replace": "fix" stands in place of that line, title or heading: its whole corrected text, or for a table's row the list of all its cells, one for each column;
  "remove": the line goes altogether;
  "add": "fix" is a new line of the section "section", after its line "after" ("" for the end): a text, or in a table the list of a row's cells;
  "move": the line goes to the section "section", after its line "after" ("" for the end); "fix" is its text or its cells there, "" when they stay as they are;
  "": none of these: for "unclear", for a wrong column title, and where the line needs a section the document does not have.

Answer with this JSON object and nothing else:
{"findings": [{"kind": "changed", "line": "N12", "said": ["S4"], "note": "<sentence>", "do": "replace", "section": "", "after": "", "fix": "<text>"}]}'''

FIX = f'''You correct a medical document that was written from a doctor's dictation. You get the kind of document and its outline, the dictation the doctor confirmed, in numbered lines (S1, S2, ...), the document as it stands, and what must be corrected.

- A second reader's findings: read each against the dictation yourself. Where it is right, correct the document. Where it is wrong, leave the line as it is.
- What the doctor asks for: do it, whatever the outline says. What they tell you in the request goes in as told, with "DOCTOR" in the line's "from".
- What the doctor has decided stands, also where the dictation says otherwise: what they deleted stays out, what they kept or typed stays as it is, unless their request changes it.
- Change nothing else. Every other line stays word for word, in its place, with its "from". What is named as not said stays in "not_said", unless it now stands in the document.
- Return the whole document, not only what changed.

{_NOTE_RULES}

{_NOTE_FORM}'''


# one paragraph more in the instruction for an addendum to a signed document, and for nothing else
WRITE_ADDENDUM = '''

THIS DOCUMENT IS AN ADDENDUM to a document the doctor signed earlier. You get the signed document before the dictation, without its header, and after it any addenda to it that are signed already, oldest first. They stay exactly as they were signed, for good: nobody changes them, whatever is asked. You write or correct the addendum alone, a short document of its own that is read beside them.
- What stands is, for anything an earlier addendum corrected or added, what the last addendum to speak of it gives as right, and you call it the earlier addendum's; for everything else, what the signed document says.
- For each thing the doctor corrects, say in which section it stands (in a table, also which row and column), what stands there and what is right, so that a reader who holds both pages cannot mistake it: "Under Findings, the polyp is described in the ascending colon. This is incorrect. The polyp was in the descending colon." The rule to write only the corrected statement is for what the doctor takes back within this dictation; a correction of what was signed names both.
- For each thing the doctor adds, say what is new and what it belongs to.
- Take what stands from where it stands, in its own words. Everything else comes from the dictation, as in any other document.
- Repeat nothing that stays as it was, and never write the signed document out again. Never correct, complete or question in it anything the doctor did not speak of, however wrong it looks.
- Where the doctor corrects something you do not find in what stands, or says something that contradicts it without saying that it is a correction, write what the doctor said and nothing more: do not decide what they meant.
- You do not see the signed document's header: the patient's name and date of birth, the date and place of service, the doctor's own name and the referring clinician. The addendum prints it again as it was signed. What the doctor corrects in it you write like any other correction, and say that it stands in the header or in the earlier addendum; what stands there now, only if the doctor said it or an earlier addendum corrected it. That the page prints these is no reason to leave such a correction out.
- "from" never names a signed document: for what you take from one, it names where the doctor speaks of it.
- Headings only where they help: "Correction" over what is corrected, and over what is added the name of what it is, such as "Pathology Result".
- The page itself prints the title and the line that names the signed document: answer "" for "title". "not_said" is about the addendum alone.'''

CHECK_ADDENDUM = '''

THIS DOCUMENT IS AN ADDENDUM to a document the doctor signed earlier. You get the signed document before the dictation, without its header, and after it any addenda to it that are signed already, oldest first. They stay exactly as they were signed. The addendum holds only what the doctor now corrects or adds, and it is read beside them.
- What stands is, for anything an earlier addendum corrected or added, what the last addendum to speak of it gives as right, named as the earlier addendum's; for everything else, what the signed document says.
- What the addendum says stands (what, and in which section, row or document) rests on what stands, not on the dictation: compare it word for word. Words that do not stand there, or a wrong section, row or document, are "changed"; that the addendum says what stands there is never "added". What it gives as right or as new rests on the dictation, as in any other document.
- A correction must show where the error stands, what stands there and what is right, so that a reader who holds both pages cannot mistake it. Where one of these is absent, report it as "missing".
- What the doctor corrects in the signed document's header (the patient's name or date of birth, the date or place of service, the doctor's own name, the referring clinician) belongs in the addendum like any other correction, and is "missing" where it is not there. You do not see that header, so what the addendum says stands in it rests on what the doctor said, typed or asked for, or on the last addendum that corrected that part: a value none of them gives is "added", another than they give, or in the wrong document, is "changed", and where they give none, none is missing. That you do not find it in the signed document is no finding.
- Also a doubt of point 3, and so "unclear": the dictation contradicts what stands, and the doctor did not say that this is a correction; or the doctor corrects something that stands nowhere, or leaves open which place is meant; or the doctor moves or holds a dated step of a signed schedule and does not say whether the later ones move with it.
- That the addendum does not repeat the rest of the signed document is right. What looks wrong or incomplete in the signed document, and the doctor did not speak of, is not for you to report.
- The page itself prints the title and the line that names the signed document: report nothing about the title.'''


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


# A line under the name of a type that HEAR picked and the doctor did not choose. The name may say more than was said:
# "New patient visit" is a type of the library, and a new and a returning patient are coded differently. The place's name
# is a field of the header, which no agent is shown; what sort of place it is decides a code too.
_HEARD = 'Picked from the dictation by another agent, not chosen by the doctor, so its name is no source. '
_SAYS = ('(new or returning, a consultation, critical care, in the hospital, after surgery, yearly, for Medicare, '
         'comprehensive, screening, or any other such thing)')
HEARD = (f'{_HEARD}What it says of the patient, the place or the service {_SAYS} stands in the document only if the '
         'doctor said it, in whatever words; what they did not say of it goes in "not_said", except the place\'s '
         'name, which is typed in the header.')
HEARD_CHECK = (f'{_HEARD}Where the title or a line says such a thing of the patient, the place or the service {_SAYS}, '
               'find where the doctor said it, in whatever words; where they did not, it is "added".')


def outline(kind, heard=False) -> str:
    """A type (dictation.library.NoteType) as the writer reads it; ``heard``: HEAR picked it, not the doctor."""
    head = [f'Document: {kind.name}', *([HEARD] if heard else []), f'Kind: {kind.kind}']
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
    if item['by'] == 'doctor':
        return 'typed by the doctor'
    named = ', '.join(one for one in item['from'] if one != BY_REQUEST)
    asked = "the doctor's request" if BY_REQUEST in item['from'] else ''
    return f"from {' and '.join(one for one in (named, asked) if one) or 'nothing named'}"


def findings(found) -> str:
    out = []
    for one in found:
        fix = ' ; '.join(cell or '(empty)' for cell in one['fix']) if isinstance(one['fix'], list) else one['fix']
        place = one['section'] + (', at its end' if not one['after'] else ', at its beginning'
                                  if one['after'] == one['section'] else f" after {one['after']}")
        suggested = {'replace': fix and f'write: {fix}', 'remove': 'take the line out', 'add': f'add to {place}: {fix}',
                     'move': f'move to {place}' + (f', as: {fix}' if fix else '')}.get(one['do'])
        out.append(f"- {one['line'] or 'not in the document'} | {one['kind']} | "
                   f"said in {', '.join(one['said']) or 'no line named'} | {one['note']}"
                   + (f' | suggested: {suggested}' if suggested else ''))
    return '\n'.join(out)


def _listed(title, sentences) -> str:
    return '\n'.join((f'\n\n{title}', *(f'- {one}' for one in sentences))) if sentences else ''


def _not_said(named) -> str:
    """What a note names as not said, for the agents that read the note; its corrector answers the list anew."""
    return f"\n\nNAMED AS NOT SAID: {'; '.join(named) or 'nothing'}"


def _decided(sentences) -> str:
    return _listed('WHAT THE DOCTOR HAS DECIDED SINCE (it stands)', sentences)


def once_more(content, reason) -> str:
    """``content`` again, for an answer that could not be read (``reason``: agents.note.Unreadable's fixed words)."""
    return f'{content}\n\nYOUR LAST ANSWER COULD NOT BE READ: {reason}. Answer once more, in exactly the form asked for.'


def _beside(signed) -> str:
    """The signed document an addendum adds to and the addenda signed already (``signed``: their texts, oldest first),
    each under a line that says what it is; '' for any other document."""
    return ''.join(f'{f"ADDENDUM {number} TO IT, SIGNED ALREADY" if number else "THE SIGNED DOCUMENT"}\n{text}\n\n'
                   for number, text in enumerate(signed))


def recorded_on(day) -> str:
    """The line above what was said that names the ``day`` it was recorded on, a date in the site's one time zone (printzone); '' without one."""
    return f'RECORDED ON {day:%A, %B} {day.day}, {day.year}\n\n' if day else ''


def _dictated(texts, signed, day) -> str:
    return f'{_beside(signed)}{recorded_on(day)}THE DICTATION\n{transcript(texts)}'


def hear_text(own, texts) -> str:
    return f'{kinds(own)}\n\nTHE DICTATION\n{transcript(texts)}'


def write_text(kind, texts, signed=(), heard=False, day=None) -> str:
    """``day``: the one it was recorded on (recorded_on), None where that is not known."""
    return f'{outline(kind, heard)}\n\n{_dictated(texts, signed, day)}'


def check_text(kind, texts, note, not_said, decided, waiting, signed=(), heard=False, day=None) -> str:
    """``waiting``: the doubts the doctor has not answered yet, in words."""
    named = f'Document: {kind.name}' + (f'\n{HEARD_CHECK}' if heard else '')
    return (f'{named}\n\n{_dictated(texts, signed, day)}\n\n'
            f'THE DOCUMENT\n{printed(note)}' + _not_said(not_said) + _decided(decided)
            + _listed("ALREADY WAITING FOR THE DOCTOR'S ANSWER", waiting))


def fix_text(kind, texts, note, not_said, found, asked, decided, signed=(), heard=False, day=None) -> str:
    return (f'{outline(kind, heard)}\n\n{_dictated(texts, signed, day)}\n\n'
            f'THE DOCUMENT AS IT STANDS\n{printed(note)}' + _not_said(not_said) + _decided(decided)
            + (f"\n\nTHE SECOND READER'S FINDINGS\n{findings(found)}" if found else '')
            + (f'\n\nTHE DOCTOR ASKS\n{asked}' if asked else ''))
