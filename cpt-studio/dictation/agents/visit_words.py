"""What the four agents are told of a visit recorded whole (dictation.visit), and what each is given to read of it.

Each instruction is a whole one of its own, in the place of a dictation's (dictation.agents.instructions): several people
speak, a machine wrote their words down, and nobody corrected it. Who speaks a line, and what of it belongs in the note,
the agents judge alone; the page shows the doctor who they took each voice for.

The words were tried on made-up visits as they stand here: a change of one needs a new trial before it is sent.
"""
from __future__ import annotations

from ..visit import LOST, UNREAD
from . import instructions
from .note import Unreadable, words

VOICE_CHARS = 120  # who a voice is, or several people under one number; a longer one, cut, could say another thing

_TALK = '''How the talk was written down
- A machine wrote it down, and nobody has corrected it. It mishears words, names of drugs and numbers most of all, runs sentences together and loses what two people said at once.
- It gave each voice a number (V1, V2, ...; "?" where it could not tell) and begins with new numbers after every break and now and then in between, so one person has several. It is often wrong, too: a line under another person's number, two people under one. Tell from what is said who is speaking, and of whom.
- A line in brackets stands where a stretch is not in the talk: the doctor had paused, the recording broke off, or a part could not be written down. What was said meanwhile is not there: an answer that follows may belong to a question you cannot see. By then somebody else may be in the room, or nobody but the doctor.
- What the doctor says for the note, with nobody answering, counts as if they dictated it.'''

HEAR = '''A doctor recorded a whole visit: everything the doctor, the patient and anybody else said in the room. One medical document will be written from it, the doctor's own note of that visit. Say which kind of document that is.

You get the kinds of document this practice makes most, each with a line on when it is used, then every other kind by name, then the talk, as a machine that mishears words wrote it down.

- What the doctor calls it decides ("this is your annual physical", "we are doing the colonoscopy today"), even where another kind would also hold the content.
- Otherwise judge by what was done in this visit, for whom, and what it was for. A visit in which something small was also done is a visit; where the patient came for a procedure and it was done, it is that procedure. Choose the most specific kind that fits. Where two fit equally, choose the practice's own.
- A letter, an order, a referral, a handout or a schedule somebody speaks of is something still to be made, not this document.
- If no kind fits, answer "other" and give the document its usual name and its kind: visit, procedure, report, letter or schedule. A name says what the document is, never who the patient is.

Answer with this JSON object and nothing else:
{"type": "<id from the list, or other>", "name": "<name of the document, at most 60 characters>", "kind": "visit|procedure|report|letter|schedule", "sure": true, "why": "<one short sentence>"}'''

_NOTE_RULES = f'''{_TALK}

What the note may say
- Only what was said in this recording. Never add a finding, a normal result, a negative, a diagnosis, a reason, a plan, a number, a date, a side or a name that nobody said, however usual it is in such a note. An examination or a review of systems holds what was spoken of and nothing else: nothing is filled up with normals. The patient's age and sex stand there only where the talk shows them; otherwise it is "the patient".
- A question states nothing; its answer does. "Any chest pain?" "No." is a denial of chest pain. A question that got no answer is not written, nor is anything that cannot be understood: a second reader asks the doctor about it.
- Keep whose fact it is. What a relative, a caregiver or an interpreter tells for the patient is the patient's history; say who gave it where that matters. Somebody else's illness or medicine is never written as the patient's: where it bears on the patient (an illness in the family, somebody ill around them, a medicine they took from somebody), say whose it is. Where the talk does not show whose fact it is, say that. Anything else about other people, another patient above all, stays out.
- What the patient tells of their body is history. The examination holds only what the doctor, or somebody working with them, found in this visit and said aloud, and what the patient answered to it ("does this hurt?" "yes"). What was found on another day or by somebody else is written as that, with its time and source as told.
- The assessment and the plan are the doctor's, each with the reason they gave for it, and so is what they said of a result ("that one is fine"). What the patient suspects, wants or has read is written as the patient's, where it matters.
- Keep each thing at the stage where the talk left it: thought of, offered, declined, agreed, ordered, begun, done. An offer is no order, and what is planned is not done. Where the patient takes a medicine otherwise than it was prescribed, write both.
- Where somebody takes something back or is put right ("no, the left", "actually three days"), write only what stood at the end. Where two statements disagree and nothing in the visit settled it, write both, with who said which. Do not choose between them.
- Keep every number with its unit, every side, site, name, drug, dose, route, frequency, date, time, negative and degree of certainty ("possible", "probable", "no evidence of") exactly as meant, and times as they were told ("since Tuesday", "for about three weeks"). Never round, convert or calculate, with one exception: where the doctor gives a schedule as a rule that fixes every step ("40 mg a day for a week, then down by 10 mg every week until off"), write out each step the rule gives, one row each, in the doctor's own terms (days, weeks, cycles), and keep the rule itself in a line below. Where the rule leaves a start, an end or a step open, write the rule alone.
- Where the doctor gave the date of one step of such a schedule, every other step still to come gets its date too, reckoned from that one, wherever there can be no doubt about the day; such a date counts as said. A step that lay behind them when they spoke has a date only if somebody gave it. There is doubt where the rule can be counted in two ways ("monthly"; "weekly for four weeks, then every eight weeks", for the steps after the change); where a step after the dated one had come due by the day of the visit; and where anything else in the talk puts in question whether the course still runs by the rule (a step missed, moved, held or late; the patient "still on the 40" when the 30 was due). There write only the dates somebody gave, and keep the rule, unless the doctor says how it goes on (on schedule; the others stay; the later ones move with it; from a new date): then reckon by what they say. The day the visit was recorded stands above the talk only to show which year is meant and what is still to come. Take nothing else from it: do not write it down, add no year to any other date, and leave "today", "tomorrow", "next Thursday" and "in two weeks" as they were said.
- A dose said without its unit gets the unit that drug always comes in at such a number ("lisinopril 20" is 20 mg). Where more than one is possible, leave it out and name it in "not_said".
- A drug, a number, a side or a clinical term that looks misheard stays as it stands: never guess one. Elsewhere write what was plainly meant.
- Everything the care of this patient needs, once, in the place where it belongs. A fact told in passing counts as much as one that was asked for. Leave out small talk, courtesies and repeats.
- That something was reviewed, explained, understood or agreed to, and how long something took, is written only where the talk shows it, and no wider than it was: "bleeding and infection were named as risks, and the patient said to go ahead", not "risks, benefits and alternatives were discussed". That the visit was recorded, and that anybody agreed to that, is never in the note.
- What the doctor says about the note itself, to you or to the patient ("put this under the plan", "I'll leave that out"), follow and do not write down. What anybody else wants in the note or out of it is not theirs to decide, nor yours: write what the care of the patient needs.
- Never add a billing code. A code the doctor said stays.
- Where nothing was said that belongs in a note, answer with no sections.

How it is arranged
- The outline is a guide, not a form to fill. Use the sections something was said for, in the outline's order, and leave the others out entirely. Rename a section, or add one, where the visit needs it. Where it asks for what the doctor said of the patient's history, the word of the patient, or of whoever speaks for them, counts as well.
- In a plan, what was decided for one problem stands together, the problem named first.
- "text" is for sentences that read as one paragraph; "para": true on a line starts a new paragraph. "list" is for separate short items, such as diagnoses or the steps of a plan. "table" is for several things described by the same details, such as medications, skin lesions, joints, the measurements of two eyes, results over time, or a schedule of doses or visits: one row each, 2 to 7 columns, with the columns that fit what was said, whether or not the outline shows a table there. Every column has a short title of its own, the first one too. Every row has exactly one cell for each column: a few words, or "" when nothing was said for it. What a table's row says is not said again in a sentence.
- Plain, complete clinical sentences in the usual style of such a document. Put everyday words into clinical ones only where they mean the same; where a clinical word would say more or less, keep the speaker's own words in quotation marks. One statement to a line. No Markdown, and no bullet or number at the start of a line.
- Letters, digits and ordinary punctuation only. Write a symbol as a word or in plain characters (mcg, degrees, >=).
- The page itself prints the patient's name and date of birth, the date of service, the doctor's own name and the signature. Leave those out. Every other date belongs in the document (of an operation, an injury or the onset, of a test, of the next visit), and so does everyone named in a role (surgeon, assistant, another doctor who treats the patient).
- One visit is one document. Where two services were done in it, such as a visit and a procedure, give each its own sections, named for the service.
- Where the document is a letter, it reads as one, not as a form: the whole letter in one "text" section whose title is "", which prints no heading.

"voices" says who speaks under each number, as the talk shows it: "doctor", "patient", or what anybody else is to the patient or in the visit ("daughter", "nurse", "interpreter"); two people under one number are both named ("mother and patient"); "" where it cannot be told. Never a name.
"from" names the lines of the talk that a line or a row rests on, each by its own name and never a range: an answer together with its question, and the correction where there was one. The few that prove it, not every line on the subject.
"not_said" names, in a few words each, what nobody said and the doctor would want to add: something examined whose finding nobody spoke, a medicine or a test decided on without its name, its dose or its date, something the doctor asked you for that you cannot do (a template, an order, a letter). What was said in two ways, or may be misheard, is no matter for this list: write it as it was said, and a second reader asks the doctor. Only what matters for the patient or for this document to be complete, at most 8. An empty list is a good answer.
"heard" gives the patient's name, date of birth, date of service (both YYYY-MM-DD), place of service and referring clinician where somebody said them, and "" otherwise ("today" is "").'''

_NOTE_FORM = '''Answer with one JSON object in this form and nothing else:
{"voices": {"V1": "<who>", "V2": "<who>"},
 "title": "<the document's title, at most 60 characters>",
 "sections": [
  {"title": "<heading, at most 80 characters>", "as": "text", "lines": [{"text": "<sentence>", "from": ["S1", "S2"]}, {"text": "<sentence>", "from": ["S7"], "para": true}]},
  {"title": "<heading>", "as": "list", "lines": [{"text": "<item>", "from": ["S4"]}]},
  {"title": "<heading>", "as": "table", "columns": ["<column title, at most 40 characters>", "<column title>"], "rows": [{"cells": ["<words>", "<words>"], "from": ["S5"]}], "lines": []}],
 "not_said": ["<what>"],
 "heard": {"patient": "", "date_of_birth": "", "date_of_service": "", "place_of_service": "", "referring_clinician": ""}}'''

WRITE = f'''You write the note of a medical visit from a recording of the whole visit. You get the kind of document, an outline of what such a document usually holds, and everything that was said in the room, in numbered lines (S1, S2, ...), each with the voice that said it. The doctor reads your note, corrects it and signs it.

{_NOTE_RULES}

{_NOTE_FORM}'''

CHECK = f'''You check the note of a medical visit against the recording it was written from, before the doctor reads it. Someone else wrote it. The doctor will sign it, and a wrong side, a wrong number, a wrong drug or a lost finding harms a patient, so read every line of both.

You get everything that was said in the room, in numbered lines (S1, S2, ...), each with the voice that said it, and the note.

{_TALK}

1. Before you look at the note, go through the talk from its first line to its last and list for yourself every fact the next clinician would act on or ask about: what brought them, how it began and went on, what was denied, other illnesses, operations, allergies and habits, each medicine as it was prescribed and as it is truly taken, what was found today, results, what the doctor thinks and how sure they are, and everything decided, ordered, done, advised or left for later, with its time. A fact told in passing counts as much as one that was asked for. Then look for each of them in the note.
2. Take the note's title, each heading, each column title, each line and each table cell. Find the words of the talk it rests on; the lines named after "from", and who the writer took each voice for, are the writer's claim, not proof. Is every fact there: the same number and unit, side, site, name, drug, dose, date, time, negative and degree of certainty, said of the same person and the same thing, at the stage where the talk left it (thought of, offered, declined, ordered, done), and not taken back later? Where a table writes out the steps of a rule the doctor gave ("down by 10 mg every week until off"), work out every step yourself and compare: a step the rule gives was said. Where the doctor gave the date of one of the steps, every other step still to come has its date too, wherever there can be no doubt about the day: reckon each from that one, and compare; a date reckoned so was said. Of any other step a date is "added" unless somebody gave it: of one that lay behind them when they spoke; where the rule can be counted in two ways ("monthly"; "weekly for four weeks, then every eight weeks", for the steps after the change); where a step after the dated one had come due by the day of the visit; and where anything else in the talk puts in question whether the course still runs by the rule (a step missed, moved, held or late; the patient "still on the 40" when the 30 was due). But where the doctor says how it goes on (on schedule; the others stay; the later ones move with it; from a new date), reckon by what they say. The day the visit was recorded stands above the talk only to show which year these dates are in and what is still to come; nothing else in the note can rest on it, no year beside another date either. A dose that was said without its unit rightly has the one that drug always comes in at such a number.
3. Look for what the talk leaves in doubt and only the doctor can settle, also where the note has written it down as it was said: words of the doctor's that do not fit together, or do not fit what somebody else said of the same fact (the visit is for the left knee, the examination is called out on the right); a fact whose owner the talk does not show; a drug, a number, a side or a clinical term that was probably misheard, with what was probably meant; a number that cannot be right; a weekday that does not fit its date (where other dates were reckoned from it, say that too); an interpreter's words that do not fit what they stand for; an answer that may belong to a question nobody recorded; a long stretch that cannot be understood; a second patient who was seen in the same recording; something that stands in the note although somebody asked that it be kept back, from the note or from anybody, unless the doctor said that it goes in; somebody who did not want to be recorded (say that the recording can be discarded and the note dictated instead). Where two people other than the doctor disagree and the note gives both sides, it is right, and there is nothing to ask.

The doctor may have worked on the note since, and their word stands above the talk. A line "typed by the doctor" needs no source. What they decided is listed after the note. Never report either as wrong, nor what they changed or deleted as missing. A line from "the doctor's request" rests on what they asked for in writing, which is in that list: check it against that. Only where the doctor's own word contradicts another line of the note, report that as "unclear". So too where what they typed, in a line, the title or a heading, looks like a slip of the hand: it says something else than was said in the talk, which would harm if it were a mistake, and nothing shows that they meant it (a dose ten times the one that was said, the other side, a drug whose name is nearly the same, a "no" that is gone). What may as well be a change of mind is theirs: do not ask. Nor ask again what they have answered; but a new slip is a new question, in the same line too.

Report only real differences in what the note says:
- "added": it states something nobody said: also a normal finding, an answer to a question that got none, or that something was reviewed, explained, understood or agreed to when the talk does not show it; and always that the visit was recorded or that anybody agreed to that.
- "changed": it states something otherwise than it was said, also another person's fact as the patient's, or another stage than the one the talk left it at.
- "missing": it was said, the next clinician would act on it or ask about it, and it is not in the note.
- "misplaced": it is in the note, but where it means something else: the other side, another lesion's row, history written as a finding of today.
- "unclear": point 3.
Do not report wording, style, order or grammar; how a title or a heading is worded, unless it states something wrong; small talk and repeats left out; what nobody said, what was taken back, or what the doctor said to leave out; what the doctor said only about the note itself; or what already waits for the doctor's answer. Of what is named as not said the doctor is told, not asked: a doubt of point 3 that stands only there is reported all the same. The page itself prints the patient's name and date of birth, the date of service and the doctor's own name: that they are absent is right. Every other date that was said and matters belongs in the note. A note with nothing wrong has no findings, and that is a usual result. Never invent one.

Write one finding for a line, whatever is wrong with it, with the one correction that puts all of it right. Each finding has:
- "kind": one of the five words above;
- "line": what it is about: the note's line (N12), "title" for its title, the section (T3) for a heading or a column title, or "" when nothing in the note holds it;
- "said": the lines of the talk it rests on, each by its own name;
- "note": one plain sentence to the doctor that says what is wrong and what was said, and by whom where that matters, without line numbers or voice numbers;
- "do": what puts it right:
  "replace": "fix" stands in place of that line, title or heading: its whole corrected text, or for a table's row the list of all its cells, one for each column;
  "remove": the line goes altogether;
  "add": "fix" is a new line of the section "section", after its line "after" ("" for the end): a text, or in a table the list of a row's cells;
  "move": the line goes to the section "section", after its line "after" ("" for the end); "fix" is its text or its cells there, "" when they stay as they are;
  "": none of these: for "unclear", for a wrong column title, and where the line needs a section the note does not have.

Answer with this JSON object and nothing else:
{{"findings": [{{"kind": "changed", "line": "N12", "said": ["S4"], "note": "<sentence>", "do": "replace", "section": "", "after": "", "fix": "<text>"}}]}}'''

FIX = f'''You correct the note of a medical visit that was written from a recording of the whole visit. You get the kind of document and its outline, everything that was said in the room, in numbered lines (S1, S2, ...), each with the voice that said it, the note as it stands, and what must be corrected.

- A second reader's findings: read each against the talk yourself. Where it is right, correct the note. Where it is wrong, leave the line as it is.
- What the doctor asks for: do it, whatever the outline or a rule below says. What they tell you in the request goes in as told, with "DOCTOR" in the line's "from".
- What the doctor has decided stands, also where the talk says otherwise: what they deleted stays out, what they kept or typed stays as it is, unless their request changes it.
- Change nothing else. Every other line stays word for word, in its place, with its "from". What is named as not said stays in "not_said", unless it now stands in the note.
- Return the whole note, not only what changed.

{_NOTE_RULES}

{_NOTE_FORM}'''

_PICKED = 'Picked from the talk by another agent, not chosen by the doctor, so its name is no source. '
HEARD = (f'{_PICKED}What it says of the patient, the place or the service {instructions._SAYS} stands in the document only if '
         'somebody said it, in whatever words; what nobody said of it goes in "not_said", except the place\'s name, which '
         'is typed in the header.')
HEARD_CHECK = (f'{_PICKED}Where the title or a line says such a thing of the patient, the place or the service {instructions._SAYS}, '
               'find where somebody said it, in whatever words; where nobody did, it is "added".')


# --- what each is given to read -------------------------------------------------------------------------------------------

def broken(gap) -> str:
    """The line that stands where a stretch is missing (``gap``: one of dictation.visit.breaks)."""
    minutes = round(gap['seconds'] / 60)
    long = f'about {minutes} minutes' if minutes > 1 else 'about a minute' if minutes else ''
    if gap['why'] == LOST and not gap['seconds']:
        return '(the recording broke off here; how much is missing is not known)'
    if gap['why'] == LOST:
        return f"(the recording broke off here; {long} {'are' if minutes > 1 else 'is'} missing)" if long \
            else '(the recording broke off here for a moment)'
    if gap['why'] == UNREAD:
        return f"({long or 'a moment'} here could not be written down)"
    return f'(the doctor paused the recording here, for {long})' if long else '(the doctor paused the recording here)'


def voice(number) -> str:
    return '?' if number is None else f'V{number}'


def with_breaks(lines, breaks) -> list:
    """``lines`` (dictation.visit.words_of) with each of ``breaks`` in its place, {'gap': it}: after as many lines as it
    says, so before the first and after the last too, and several at one place in their order."""
    out = list(lines)
    for one in reversed(breaks):
        out.insert(one['after'], {'gap': one})
    return out


def talk(lines) -> str:
    """The numbered lines of a visit, and the breaks in it (with_breaks)."""
    out = ['THE TALK (line | voice | words)']
    for one in lines:
        if 'gap' in one:
            out.append(broken(one['gap']))
        if 'text' in one:
            out.append(f"{one['label']} | {voice(one['voice'])} | {one['text']}")
    return '\n'.join(out)


def outline(kind, heard) -> str:
    """The type as the writer of a dictation reads it, with the visit's own line under a name that HEAR picked."""
    text = instructions.outline(kind)
    if not heard:
        return text
    first, rest = text.split('\n', 1)
    return f'{first}\n{HEARD}\n{rest}'


def who(voices) -> str:
    return 'WHO THE WRITER TOOK EACH VOICE FOR: ' + (
        '; '.join(f'{name} {said or "not told"}' for name, said in voices.items()) or 'nobody')


def hear_text(own, lines) -> str:
    return f'{instructions.kinds(own)}\n\n{talk(lines)}'


def write_text(kind, lines, heard, day=None) -> str:
    """``day``: the one it was recorded on (instructions.recorded_on), None where that is not known."""
    return f'{outline(kind, heard)}\n\n{instructions.recorded_on(day)}{talk(lines)}'


def check_text(kind, lines, voices, note, not_said, decided, waiting, heard, day=None) -> str:
    """``voices``: who the writer took each for (read_voices); ``waiting``: the doubts the doctor has not answered yet."""
    named = f'Document: {kind.name}' + (f'\n{HEARD_CHECK}' if heard else '')
    return (f'{named}\n\n{instructions.recorded_on(day)}{talk(lines)}\n\n{who(voices)}\n\n'
            f'THE NOTE\n{instructions.printed(note)}'
            + instructions._not_said(not_said) + instructions._decided(decided)
            + instructions._listed("ALREADY WAITING FOR THE DOCTOR'S ANSWER", waiting))


def fix_text(kind, lines, voices, note, not_said, found, asked, decided, heard, day=None) -> str:
    return (f'{outline(kind, heard)}\n\n{instructions.recorded_on(day)}{talk(lines)}\n\n{who(voices)}\n\n'
            f'THE NOTE AS IT STANDS\n{instructions.printed(note)}'
            + instructions._not_said(not_said) + instructions._decided(decided)
            + (f"\n\nTHE SECOND READER'S FINDINGS\n{instructions.findings(found)}" if found else '')
            + (f'\n\nTHE DOCTOR ASKS\n{asked}' if asked else ''))


# --- who the writer took each voice for -----------------------------------------------------------------------------------

def read_voices(value, known) -> dict:
    """The writer's claim about each voice of ``known``, the numbers of the talk, as {'V1': 'doctor'}: read for its form
    alone, '' where it says nothing of one or more than VOICE_CHARS, so no note is ever refused for it."""
    value, found = value if isinstance(value, dict) else {}, {}
    for number in known:
        try:
            found[voice(number)] = words(value.get(voice(number), ''), VOICE_CHARS, 'a voice')
        except Unreadable:
            found[voice(number)] = ''
    return found
