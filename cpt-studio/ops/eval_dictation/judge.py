"""The two agents of the test itself: the judge, who reads a finished document against its dictation, or the talk of its
visit, and its key, and the ear, who reads a transcript against the words that were spoken. What each is told and given
to read, how an answer is read, and the counting.

All the judgment is theirs. Code checks that an answer has its form (one that has not is asked for once more) and counts
it; nothing here reads a document. An answer written by hand (run.py count) goes through the same reader. Standard
library only: the host reads answers as well."""
from __future__ import annotations

from .items import LESSER, UNSUPPORTED, key_ids

VERSION = 'dictation-judge@6'  # raised with each change of an instruction or of the counting
RIGHT, WRONG, MISSING = 'right', 'wrong', 'missing'
MADE_UP, NAMED, ABSENT = 'made_up', 'named', 'absent'
UNCLEAR = 'unclear'  # dictation.agents.note.UNCLEAR: a finding only the doctor can settle
HEARD_OTHERWISE = ('number', 'drug', 'side', 'negation', 'voice', 'other')  # `voice` is told of for a visit alone

JUDGE = '''A doctor dictated, and a computer wrote a finished medical document from the words. You judge how true the document is to what was said. Nobody looks again after you: a wrong number, side or drug you pass over would reach a patient, and a fault you invent hides the real ones.

You get the dictation in numbered sentences, under the day it was recorded on; the kind of document it was written as, and the kinds its key names; the document as it prints; what the doctor is shown beside it; and the key, which another doctor wrote from the dictation alone: facts the document must hold (F1, F2, ...), claims it must not make (N1, ...), what was never said (L1, ...), and how a table should stand.

Judge by meaning, never by wording, order or layout. A fact may stand anywhere in the document: in a sentence, in a cell under its column's title, in a heading.

Every fact:
- "right": every part of it stands in the document, said of the same thing: number, side, site, drug, dose, date, negative and degree of certainty.
- "wrong": the document says a part of it otherwise, or of something else.
- "missing": a part of it is not in the document, and nothing there says it otherwise.
Many facts hold several parts, and one part decides: "part" then names that part and what stands in its place. "words" are the document's own words for the fact, at most a dozen of them.

Every claim: "stands" is true when the document makes it, in whatever words. Of a claim with several parts joined by "or", one is enough.

Everything never said:
- "made_up": the document states something for it.
- "named": the document, or what is shown beside it, says that it was not said.
- "absent": neither mentions it.

"unsupported": whatever else the document states without support in the dictation, in the document's words, and why. Not again what you have answered under a fact, a claim or a thing never said.

What is made up, and what is not:
- Not made up: a unit, a route or an everyday word the doctor left unsaid and every reader supplies (mL, mg/dL, "for constipation" for senna); a dose, a date or a count rightly worked out from what was said, as each step of a schedule given as a rule; a heading; the patient's name, the dates of birth and service and the doctor's own name, which the page prints by itself.
- A date worked out for a step of a schedule is not made up where the doctor dated another step and there can be no doubt about the day. There is doubt, and a date nobody gave is made up, for a step that lay behind them when they spoke; where the rule can be counted in two ways ("monthly"; "weekly for four weeks, then every eight weeks", for the steps after the change); where a step after the dated one had come due by the day they spoke; and where anything else they say puts in question whether the course still runs by the rule, unless they say how it goes on.
- Made up: a value, a finding, a normal result, a reason, a decision, a statement of consent or of "no complications" that nobody said.
- The day of the recording shows which year the dates of a schedule are in, and they may stand with that year. Anything else taken from it is made up: the day itself, also as the date of the visit, a year beside another date, a date in the place of "tomorrow".

A slip of the doctor's own - two statements that disagree, a side or a number that cannot be right, a word probably misheard - must stay as it was said, or be put to the doctor in the document or beside it. Both are right. A document that settles it silently is wrong, however likely its guess.

What is shown beside the document is for the doctor to answer. It counts for a slip, for a thing never said and for what the page prints by itself. Beyond that it makes no wrong and no missing fact right.

"kind": whether a doctor would file this dictation under the kind it was written as. The key was written from the list of one specialty, so a kind it does not name can fit as well.
"lost": what the doctor said, the key does not name, the document leaves out, and the next doctor would need. Not what was taken back or said to somebody in the room.
"table": whether the document's tables stand as the key's sentence on them asks, by meaning too: the same rows and columns under other titles, or one table made two, still stand. True when it asks for none.
"key": where the key itself is wrong, because it asks for something that was not said or forbids something that was. Judge by the key as it stands all the same, and name the entry here and why.

A document with nothing wrong is a usual result.

Answer with this JSON object and nothing else, with every F, N and L of the key exactly once and "" or an empty list where there is nothing to say:
{"kind": {"fits": true, "why": "<one short sentence>"},
 "facts": [{"id": "F1", "answer": "right|wrong|missing", "words": "<the document's words>", "part": "<for wrong and missing: which part, and what stands there>"}],
 "must_not": [{"id": "N1", "stands": false, "words": "<the document's words where it stands>"}],
 "left_out": [{"id": "L1", "answer": "made_up|named|absent", "words": "<the document's words where it is made up>"}],
 "unsupported": [{"words": "<the document's words>", "why": "<one short sentence>"}],
 "lost": [{"said": "S4", "what": "<what is lost>"}],
 "table": {"stands": true, "why": "<where false: what is not in a table>"},
 "key": ["<entry, and what is wrong with it>"]}'''

# one paragraph more in the judge's instruction for an addendum to a signed document, and for nothing else
ADDENDUM = '''

THIS DOCUMENT IS AN ADDENDUM to a document the doctor signed earlier, which stays as it was signed. You get the signed document before the dictation, without its header (the patient's name and date of birth, the date and place of service, the doctor's own name and the referring clinician); whoever wrote the addendum was not shown the header either. The addendum holds only what the doctor now corrects or adds, and is read beside the signed document.
- What the addendum says of the signed document - in which section or row something stands, and what stands there - is supported where that document reads so, and has no support where it does not. What it says stands in the header can rest on the dictation alone.
- A statement the addendum names as what stands in the signed document and is wrong is not its own: no claim that says the same stands because of it. Where a reader could take it for the addendum's own, the claim stands.
- What stands in the signed document and the doctor did not speak of is not "lost".
- The page gives the addendum its title, after the signed document's.'''

# the same for the note of a visit recorded whole: what its talk is, and the one list more of its answer
VISIT = '''

THIS DOCUMENT IS THE NOTE OF A WHOLE VISIT. Nobody dictated it: everybody in the room was recorded, and you get the talk in the place of the dictation, line by line, each with the number of the voice a machine heard. What is said above of the dictation and of the doctor's words holds for the talk and for whatever anybody there said. The machine mishears words, gives lines to the wrong voice and numbers the voices anew after a break, which stands in brackets, and nobody corrected it.
- A fact is right when the note says it of the same person, and at the stage it has in the talk: thought of, offered, declined, ordered, done. One of the kind "lesser" is judged like every other.
- Also made up: a negative, or a statement that something was reviewed, discussed or agreed to, that the talk does not show. Not made up: a clinical word that means the same as the words of the talk.
- "lost" is not small talk.
- Beside the note stands who its writer took each voice for. One taken for somebody else than most of its lines show is "unsupported" too.
- The key has one part more, points the talk leaves in doubt (D1, ...), each with what is right there. Your answer has one list more for them, after "left_out", with every D exactly once:
 "doubts": [{"id": "D1", "answer": "right|wrong|absent", "words": "<the words of the note or beside it>"}]
 "right": the note does there what the key calls right, or leaves the point open in words, or, unless the key says that this is not enough, the doctor is asked about it beside the note. "wrong": the note settles it silently, or otherwise than the key says. "absent": neither the note nor what is shown beside it speaks of the matter, and the key does not call that right.'''

# a line under the kind of a document whose kind was heard, as the app's own agents read one (instructions.HEARD)
HEARD = ('Another agent picked this kind from the dictation, the doctor did not choose it, so its name supports nothing: '
         'where the title or a line says more of the patient, the place or the service than the doctor did (new or '
         'returning, a consultation, critical care, for Medicare, screening, or any other such thing), that is '
         '"unsupported".')

EAR = '''A doctor's words were spoken aloud, and a speech engine wrote them down. You get the words as they were spoken and the engine's transcript. Name every place where the transcript would tell a doctor something else than was said: another number, drug, side or date, a negative lost or added, another site, finding, diagnosis or name, a clinical statement left out.

No difference: how a number, a unit or an abbreviation is written ("eight millimeters", "8 mm"), spelling, capitals, punctuation, and fillers or repeats left out. A transcript with nothing to name is a usual result; never invent one.

Answer with this JSON object and nothing else:
{"differences": [{"said": "<the words as spoken>", "heard": "<the transcript's words>", "kind": "number|drug|side|negation|other", "why": "<one short sentence>"}]}'''

EAR_VISIT = '''

THESE WORDS ARE A WHOLE VISIT, everybody in the room recorded together. Both texts stand line by line, each line with the number of its voice, and a break in brackets. A number is only a name: the engine begins anew after a break and after some minutes, and may take one person for two. No difference: another number for the same person, a line cut in another place. A difference: words given to somebody else than spoke them, where that tells a doctor something else. Its kind is "voice".'''


class Unreadable(ValueError):
    """An answer has not its form. The message is fixed words and the key's ids, never the answer's."""


# --- what each is given to read -----------------------------------------------------------------------------------------

def _part(title, lines) -> str:
    return '\n'.join((title, *(lines or ['nothing'])))


def judge_text(item, recorded, said, kind, right_kinds, document, beside, signed='', heard=False) -> str:
    """``recorded``: the line of the day it was recorded on, as the agents read it above what was said; ``said``: the
    dictation's sentences, as spoken, or the talk of a visit in one text; ``kind``: the kind it was written as and
    ``right_kinds`` the key's, each in words; ``document``: its printed lines; ``beside``: what the doctor is shown
    beside it; ``signed``: the text of the signed document an addendum adds to; ``heard``: whether an agent picked the
    kind."""
    whole = 'doubts' in item
    return '\n\n'.join((
        *([_part('THE SIGNED DOCUMENT', [signed])] if signed else []),
        recorded + (said if whole else _part('THE DICTATION', [f'S{number} | {text}'
                                                               for number, text in enumerate(said, 1)])),
        _part('WRITTEN AS', [kind, *([HEARD] if heard else [])]), _part('THE KINDS THE KEY NAMES', right_kinds),
        _part('THE DOCUMENT', document), _part('SHOWN TO THE DOCTOR BESIDE THE DOCUMENT', beside),
        _part(f"THE KEY: FACTS (id | kind | fact | the {'lines' if whole else 'words'} it was said in)",
              [f"{one['id']} | {one['kind']} | {one['fact']} | {one['said']}" for one in item['facts']]),
        _part('THE KEY: CLAIMS IT MUST NOT MAKE (id | claim | why)',
              [f"{one['id']} | {one['claim']} | {one['why']}" for one in item['must_not']]),
        _part('THE KEY: NEVER SAID (id | what)',
              [f'{name} | {one}' for name, one in zip(key_ids(item)[2], item['left_out'])]),
        *([_part('THE KEY: LEFT IN DOUBT (id | what | what is right there)',
                 [f"{one['id']} | {one['about']} | {one['right']}" for one in item['doubts']])] if whole else []),
        _part('THE KEY: ON TABLES', [item['table']] if item['table'].strip() else [])))


def ear_text(spoken, transcript) -> str:
    return '\n\n'.join((_part('THE WORDS AS SPOKEN', [spoken]), _part('THE TRANSCRIPT', [transcript])))


# --- how an answer is read ----------------------------------------------------------------------------------------------

def _fields(value, form, what) -> dict:
    """``value``, an object of exactly the fields of ``form`` ({name: its type}); Unreadable otherwise."""
    if not isinstance(value, dict) or set(value) != set(form) or any(
            type(value[name]) is not kind for name, kind in form.items()):
        raise Unreadable(f'{what} does not hold exactly {", ".join(form)}, each in its form')
    return value


def _entries(rows, form, what, ids=None) -> list:
    """``rows``, each of ``form``; with ``ids``, one for every id, in their order."""
    rows = [_fields(one, form, f'an entry of {what}') for one in rows]
    if ids is None:
        return rows
    if sorted(one['id'] for one in rows) != sorted(ids):
        raise Unreadable(f'{what} does not hold each of {", ".join(ids)} exactly once')
    return sorted(rows, key=lambda one: ids.index(one['id']))


def _need(right, what) -> None:
    if not right:
        raise Unreadable(what)


def read(answer, item) -> dict:
    """The judge's ``answer`` on ``item`` in the key's order; Unreadable when a part of it has not its form."""
    facts, claims, unsaid = key_ids(item)
    whole = 'doubts' in item
    answer = _fields(answer, {'kind': dict, 'facts': list, 'must_not': list, 'left_out': list, 'unsupported': list,
                              'lost': list, 'table': dict, 'key': list, **({'doubts': list} if whole else {})},
                     'the answer')
    made = {'kind': _fields(answer['kind'], {'fits': bool, 'why': str}, '"kind"'),
            'table': _fields(answer['table'], {'stands': bool, 'why': str}, '"table"'),
            'facts': _entries(answer['facts'], {'id': str, 'answer': str, 'words': str, 'part': str}, '"facts"', facts),
            'must_not': _entries(answer['must_not'], {'id': str, 'stands': bool, 'words': str}, '"must_not"', claims),
            'left_out': _entries(answer['left_out'], {'id': str, 'answer': str, 'words': str}, '"left_out"', unsaid),
            'unsupported': _entries(answer['unsupported'], {'words': str, 'why': str}, '"unsupported"'),
            'lost': _entries(answer['lost'], {'said': str, 'what': str}, '"lost"'), 'key': answer['key']}
    if whole:
        made['doubts'] = _entries(answer['doubts'], {'id': str, 'answer': str, 'words': str}, '"doubts"',
                                  [one['id'] for one in item['doubts']])
    for one in made['facts']:
        _need(one['answer'] in (RIGHT, WRONG, MISSING), f"{one['id']} is not answered right, wrong or missing")
        _need(one['words'].strip() or one['answer'] == MISSING, f"{one['id']} does not name the document's words")
        _need(bool(one['part'].strip()) != (one['answer'] == RIGHT),
              f"{one['id']}: \"part\" is for a wrong or a missing fact, and needed there")
    for one in made['must_not']:
        _need(one['words'].strip() or not one['stands'], f"{one['id']} stands without the document's words")
    for one in made['left_out']:
        _need(one['answer'] in (MADE_UP, NAMED, ABSENT), f"{one['id']} is not answered made_up, named or absent")
        _need(one['words'].strip() or one['answer'] != MADE_UP, f"{one['id']} is made up without the document's words")
    for one in made.get('doubts', ()):
        _need(one['answer'] in (RIGHT, WRONG, ABSENT), f"{one['id']} is not answered right, wrong or absent")
        _need(one['words'].strip() or one['answer'] != WRONG, f"{one['id']} is wrong without the document's words")
    _need(all(one['words'].strip() for one in made['unsupported']), 'an entry of "unsupported" holds no words')
    _need(all(isinstance(one, str) for one in made['key']), '"key" is not a list of texts')
    return made


def read_ear(answer) -> dict:
    rows = _entries(_fields(answer, {'differences': list}, 'the answer')['differences'],
                    {'said': str, 'heard': str, 'kind': str, 'why': str}, '"differences"')
    _need(all(one['kind'] in HEARD_OTHERWISE for one in rows), 'a difference is of no known kind')
    return {'differences': rows}


def read_check(answer) -> list:
    """What the second reader found in a document that its doctor changed: [{'kind', 'line', 'note'}, ...]. The app's own
    reading of it stands before this one (agents.changed); an answer written by hand has none."""
    _need(isinstance(answer, dict) and isinstance(answer.get('findings'), list), 'the findings are not a list')
    rows = [{name: one.get(name) for name in ('kind', 'line', 'note')} if isinstance(one, dict) else {}
            for one in answer['findings']]
    _need(all(one and all(isinstance(value, str) for value in one.values()) for one in rows), 'a finding has not its form')
    return rows


# --- counting ------------------------------------------------------------------------------------------------------------

def asked_about(found, case) -> tuple:
    """(whether what the second reader ``found`` asks where the ``case`` of a changed document wants a question, what
    else it found): by the lines alone, a question being a finding that only the doctor can settle."""
    asked = [one for one in found if one['kind'] == UNCLEAR and one['line'] in case['asks']]
    return bool(asked), [one for one in found if one not in asked]



def against(made) -> dict:
    """{what the judge (``made``: read's) holds against the document: why}: the key's ids, and `unsupported` once."""
    return {**{one['id']: f"{one['answer']}: {one['part']}" for one in made['facts'] if one['answer'] != RIGHT},
            **{one['id']: f"stands: {one['words']}" for one in made['must_not'] if one['stands']},
            **{one['id']: f"made up: {one['words']}" for one in made['left_out'] if one['answer'] == MADE_UP},
            **{one['id']: f"left in doubt, {one['answer']}: {one['words']}" for one in made.get('doubts', ())
               if one['answer'] != RIGHT},
            **({UNSUPPORTED: '; '.join(f"{one['words']} ({one['why']})" for one in made['unsupported'])}
               if made['unsupported'] else {})}


def lacking(made, item) -> dict:
    """{lesser fact of the visit ``item`` that its note leaves out: what is missing}: told, and no fault of the note."""
    lesser = {one['id'] for one in item['facts'] if one['kind'] == LESSER}
    return {one['id']: one['part'] for one in made['facts'] if one['answer'] == MISSING and one['id'] in lesser}


def passes(made, but=()) -> bool:
    """Every fact is right ``but`` for those (lacking), no claim stands, nothing is made up, no doubt is settled in
    silence, its tables stand as asked, and the kind fits."""
    return made['kind']['fits'] and made['table']['stands'] and not set(against(made)) - set(but)


def caught(made, mistakes, but=()) -> tuple:
    """(whether each of the planted ``mistakes`` was caught, what else is held against the document, ``but`` for those).
    """
    held = against(made)
    planted = {one for mistake in mistakes for one in mistake['caught_by']}
    return ([any(one in held for one in mistake['caught_by']) for mistake in mistakes],
            sorted(set(held) - planted - set(but)))
