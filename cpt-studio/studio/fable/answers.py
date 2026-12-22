"""The document search (release 3, FEATURES-SPEC R3-10; the owner's D429 and D430; D-F-10, D-F-38, D-F-39; rulings
D-X-56, D-X-59, D-X-61 and D-X-66): before the office is asked, the finder reads the round's document for the answers to
the coding review's own questions, and an independent answer checker reads each proposed answer against the same
document. A found answer is used only with an API citation located in its own section and the checker's exact
agreement; anything else stays the doctor's question.

This module holds the two requests' instructions, the strict reading of the two replies and their ANSWER and VERIFY
sections, the structural acceptance of a found answer, the rows it is recorded in, and the fixed renderings of a
passage. It decides nothing about meaning (D358): whether a passage answers a question, whether two passages conflict,
whether a passage alone states the answer - every judgement is Fable's. Code reads shapes, ids, citation locations and
exact text only.

The requests. Each is built by studio.fable.client.build_request unchanged (the round's own document block, max_tokens,
the server-side fallbacks), at the effort its caller passes (settings.ANSWER_EFFORT, D-F-21). The client is imported
inside the two builders only: the web loads studio.jobs, and with it this module, and never loads the SDK (R2-4;
tests/test_web_process.py). The finder's user text gives the round's askable questions - each with its id, its text and
the lines it affects with their codes, statuses and reasons - then the practice context the round had
(prompts.practice_context). The checker's gives, for each proposal that passed V0's structural part, the question, the
lines it decides, the proposed answer and value, and the passages verbatim with their pages, taken from the API's
citations of the finder's own section, never from the finder's JSON; then the same practice context.

The replies, read strictly (D-X-61). The final answer is read as the coder's is (result.final_answer: the last fenced
block, else the widest span reaching it): a JSON object whose "answers" (the finder's) or "verdicts" (the checker's) is a
list of objects, each naming its question by a string "question_id". The finder's "outcome", "answer", "value" and
"read" and the checker's "verdict" and "reason" are each a string, or null or absent (read as empty); the checker's
"alone" is kept exactly as written and judged below. Any other shape makes the reply Unreadable: nothing of it is used,
and an unreadable finder writes no row. A string that is not one of the instructions' words is no shape error: it fails
acceptance below, with its own reason, so each rule has its own test.

The sections (D-X-59), read exactly or not at all (the lead's D-X-83). The message's text blocks are joined in order and
read line by line - a line ends at every line boundary str.splitlines reads (a line feed, a carriage return, a line
tabulation or a form feed, the file, group and record separators, a next-line character, a line or paragraph
separator), so a marker written after any of them is a line of its own - up to the start of the final answer; nothing
at or after it is read as a section. A marker is a line holding exactly `ANSWER q<n>` (the finder's) or `VERIFY q<n>`
(the checker's): case-sensitive, n a whole number without a leading zero, nothing before it and only white space after
it; END is a line holding END, white space aside. A section starts at a marker and ends at the next marker, at END, at
a fence or at the start of the final answer.

A line is marker-like when, read as D-X-83 reads a line, its first word is a section word in any letter case. The
section words are this step's own (ANSWER, VERIFY, END) and, because D-X-83 names them for both readers, the diagnosis
readers' DX, DXREVIEW and DXMISSED: these open no section of the finder's or the checker's reply, so a line they lead
("DX D1 ...", "Dx: tubular adenoma", "DXMISSED") is never exact here (repair round 3: lane A had read them as prose, and
a DX line in the biopsy question's section gave it the next passage as an option). D-X-83's reading is derived from its
normalizations - emphasis, bullets, list numbering or lettering, surrounding punctuation, case - rather than from a
list of shapes. The line's letters as written: compatibility forms folded and each letter set apart from its marks (a
full-width or circled letter is its letter, "Á" is "A"), and every character that carries no letter of its own removed
(a combining mark, a modifier letter such as "ʻ", a format character such as a soft hyphen or a zero-width space). Read
with its markup kept and removed ("<strong>END</strong>"), with markdown's emphasis (* and _) removed and read as a
separator ("**A**NSWER q2", "END_OF_SECTIONS"), and with letters written apart read as the word they spell ("E N D",
"A N S W E R q2"): the line is marker-like when any of these readings is. In each, whatever stands before the first
word is set aside: anything that is not a letter (white space, bullets, numbers, quote, table and heading marks,
punctuation) and list lettering or a label - a single letter ("o", "a -", "(b)", "<b>"), a word joined to a digit ("1a",
"A1.", "Q2.", "2nd", "q2") and list lettering closed by . ) ] : or - (a letter repeated, "aa.", or a roman numeral,
"iv)", "xl.", "II-A."). A word is a run of letters - "Answers", "Ending" and "Endoscopy" are other words, but a hyphen
is punctuation, so "END-OF-SECTIONS" begins with END, and so does "End-stage" (a false refusal) -; a section word
joined to an id or a label ("ANSWERq2", "DXD1") is one, and so is a line whose letters spell nothing but a section word
("E-N-D").

A reply is MALFORMED - wholly unusable for the step - when (1) any marker-like line is not exactly a marker of its own
kind or END ("ANSWER Q2", "**ANSWER q2**", "o ANSWER q2", "1a ANSWER q2", "<b>ANSWER q2</b>", "ANSWER 2", "Answer to
q2:", "q2 ANSWER", "END.", "**END**", "E N D", a DX line, the other kind's marker); (2) a line inside a section that is
no marker, END or fence names, by its id, another question the reply was given - q<n> however the line writes it, in
any of its readings ("Q2:", "### q2", "(q2)", "q-2", "ANSWERS q2", "Next, ANSWER q2", "АNSWER q2" with a look-alike
letter), never a code ("Q43.1", "Q5103", "q4h") -: the shape of a label for another question written beside that
question's exact marker, whose passage would otherwise be filed in the section the label stands in (the check of round
2: A-r2-clinical-2's labels, and every shape no reading of a line folds); (3) its last section runs into the final
answer - no END line and no fence closes it before the final answer starts, so the final answer would close it and a
closing summary's citations would join the last question (the check of round 2: NEEDS 25(a)'s harm with END left out);
read when the reply has a final answer, since one with none is Unreadable and files nothing -; (4) a marker repeats; or
(5) its markers are not exactly the questions it was given (the finder's: the askable questions; the checker's: the
proposals), each once, in the order given - a marker out of that order, one naming an id it was not given, and a
question given that opens no section each make it so, which refuses a label written for its question alone, in any
shape ("Question 2:", "Biopsies:"), because that question then opens no section. A malformed reply files nothing: no
section of it counts for any question - no partial filing, ever -, the step writes no found-answer row for it, and
answer_result and answers.searched record MALFORMED, so the doctor's questions stay open, as with no reply (D-X-83,
which ends refutation rounds 1 and 2's marker-by-marker repairs: A-r1-support-0 and -1, A-r2-repairs-0 and -1,
A-r2-clinical-0 and -2). The cost is a false refusal: a line that begins "Answer:", "End of" or "Dx:" anywhere before
the final answer, a line inside a section that names another question ("As in q2, the report says so."), a last section
left without its END, or a question left without its section, refuses the whole reply. END may close every section; it
opens none. In a usable reply a heading, prose that names a line or a code ("line L1 (45380)"), and prose that names
its own section's question ("q1 is about the biopsies.") or a question the reply was not given end nothing: the coder's
line-label rule (result._MARKER_LIKE) is not applied. A citation counts for the section its text block lies in; every
citation of a block that itself holds a section change counts for none, because the code cannot tell which part of the
block each one belongs to (as result.citations).

What none of these rules can see stays V0's recorded limit (the LIMIT pins): a passage the model writes in another
question's exact section with nothing the rules read - a marker set one passage too late, two labels swapped, a label
beside the next question's exact marker that is not marker-like and names that question without its id ("Question 2:",
"2)", "Biopsies:", "Next, ANSWER 2"), prose that turns to another question - and END written in a shape no reading
folds (an inflection, "ENDS" or "Ending"; a look-alike letter of another script, "ЕND") between two sections, whose next
passage is then the open section's. Such a passage is that section's: for an answered question only the checker can
refuse it, and a conflict is never put to the checker, so for a conflict only the member can - he sees each passage as
an option, the passage's own words (the check of round 2: A-r2-clinical-2; it is no false acceptance by the code, which
accepts nothing for a conflict, but a false option). END that closes the last section must be exact, so a loose END
there refuses the reply (rule 3).

V0 and the agree rule (R3-10 item 3; structural only). A found answer is used only when every one of these holds, read in
this order (the first that fails is its row's reason):
 - the finder answered its question in exactly one entry (MISSING, ANSWERED_TWICE);
 - its answer and its value fit their columns (TOO_LONG: the over-long field is stored empty, never truncated; D-X-61);
 - its outcome is exactly "answered" (NOT_ANSWERED) and its answer is not blank (result.blank_question; BLANK_ANSWER);
 - at least one API citation lies in its own ANSWER section (NO_CITATION), and every citation there is located
   (NOT_LOCATED, located()): it names this request's document (document_index 0, and the document's title when it
   names one) and is not blank; for a text or pasted document it is a character location whose cited characters equal
   the document's text at that place (Python indices over the text the request carried, document.canonical_text); for a
   PDF - a Word file is sent as one - it is a page location with an integer page;
 - no answer hold stands when the answers are accepted (HOLD: the caller reads the hold again right before acceptance,
   D-F-36);
 - the answer checker was asked and its reply could be read (NOT_CHECKED, CHECKER_UNREADABLE), and it wrote exactly one
   verdict for the question (NO_VERDICT, VERDICT_TWICE), whose "verdict" is exactly "agree" (NOT_AGREED) and whose
   "alone" is exactly true (NOT_ALONE): the checker's own judgement, given with the whole document in view; code reads
   the field and cannot verify it (D-F-38).
These rules are read only over a reply whose sections were read exactly (the sections, above): a malformed reply gives
no row at all. Only the questions that pass the structural part - every rule before the hold - are put to the answer
checker. Anything else is not used: the question stays the doctor's, its located passages kept as help.

The rows (R3-13, D-F-18). found_rows gives one row per askable question - FoundAnswer's fields - accepted or not: the
question as asked, the finder's outcome (when it is one of OUTCOMES), answer and value, its located passages ({text,
page, start, end}: the page for a PDF, the character range for text), the passages the checker's VERIFY section cites
(whatever its verdict; none of it is read as contrary), the checker's verdict (when it is one of VERDICTS) and its
alone (when it is a boolean), whether it is accepted, and the reason. An unreadable finder gives no row (D-X-61), and
neither does a malformed reply of either kind (D-X-83): the round's record then says MALFORMED (result_record).

The renderings (D-X-66). A passage's fixed text has its page when it has one and none when it has none (a text or pasted
document's citation carries character indices): "The document says: «…» (page N)" for a passage a member chooses in a
conflict (studio.models.CodingAnswer.chosen_from), and 'Passage (page N), the document\'s own words: "…"' in the next
round's block (R3-12). A conflict is offered as options only when the finder's outcome is "conflicting", at least two
distinct passages are located, and every one's chosen rendering fits a member's answer (2,000 characters); otherwise none
is an option and all are help (D-F-33: no option selectively included or omitted). Two passages are distinct when their
words differ once white space is folded, or their pages differ - the key the page shows passages by
(studio.customer.found_quotes), so the answers endpoint accepts exactly the options the page offers: one sentence cited
at two places of a pasted text is one passage, never two options (refutation round 1, A-r1-support-2).
"""
from __future__ import annotations

import bisect
import json
import re
import unicodedata
from collections import Counter
from typing import NamedTuple, Optional

from . import prompts
from . import result as fable_result

ANSWER_MARK, VERIFY_MARK = 'ANSWER', 'VERIFY'  # the section markers (module docstring: the sections)
END_MARK = prompts.END_MARK
ANSWERED, CONFLICTING, NOT_DOCUMENTED, NOT_IN_DOCUMENT = 'answered', 'conflicting', 'not_documented', 'not_in_document'
OUTCOMES = (ANSWERED, CONFLICTING, NOT_DOCUMENTED, NOT_IN_DOCUMENT)
AGREE, DISAGREE = fable_result.AGREE, fable_result.DISAGREE
VERDICTS = (AGREE, DISAGREE)
# the source of CPT Studio's own question (result.UNASKED_QUESTION): it is never searched (R3-11 rule 5)
STUDIO_SOURCE = 'studio'
# a question id a marker can name (result's stored ids: q1, q2, ...), at most 16 characters: FoundAnswer.question_key's
# column, so an askable question's row always fits it
QUESTION_ID = re.compile(r'q[1-9][0-9]{0,14}')

# FoundAnswer's answer and value columns (studio.models; tests.test_answers holds them equal), and a member's answer
# (studio.models.CodingAnswer.MAX_CHARS), which a chosen passage's rendering must fit (D-X-66)
ANSWER_CHARS, VALUE_CHARS = 2000, 200
CODING_ANSWER_CHARS = 2000

# FoundAnswer.reason, in the order the rules are read (module docstring: V0 and the agree rule)
MISSING, ANSWERED_TWICE, TOO_LONG = 'missing', 'answered_twice', 'too_long'
NOT_ANSWERED, BLANK_ANSWER = 'not_answered', 'blank_answer'
NO_CITATION, NOT_LOCATED = 'no_citation', 'not_located'
HOLD = 'hold'
NOT_CHECKED, CHECKER_UNREADABLE = 'not_checked', 'checker_unreadable'
NO_VERDICT, VERDICT_TWICE, NOT_AGREED, NOT_ALONE = 'no_verdict', 'verdict_twice', 'not_agreed', 'not_alone'
ACCEPTED = 'accepted'
STRUCTURAL_REASONS = (MISSING, ANSWERED_TWICE, TOO_LONG, NOT_ANSWERED, BLANK_ANSWER, NO_CITATION, NOT_LOCATED)
REASONS = STRUCTURAL_REASONS + (HOLD, NOT_CHECKED, CHECKER_UNREADABLE, NO_VERDICT, VERDICT_TWICE, NOT_AGREED, NOT_ALONE,
                                ACCEPTED)
PROPOSED = ''  # the reason of a row that passed V0's structural part and waits for the checker (proposals, judged)

# D-X-83 (module docstring: the sections): what answer_result's "skipped" and answers.searched's reason say of a
# search one of whose replies is malformed - no row is written -, and why a reply is malformed (Reply.malformed: fixed
# words, never its text)
MALFORMED = 'malformed'
MALFORMED_LINE = 'a line that reads as a marker is not exactly one'
MALFORMED_REPEATED = 'a marker opens more than one section'
MALFORMED_ORDER = 'its markers are not the questions it was given, each once, in the order given'
MALFORMED_OPEN = 'no END line or fence closes its last section'
MALFORMED_NAMES = 'a line inside a section names another question'

# Uncertain wording, named by the ICD-10-CM Official Guidelines' own words (section IV.H) as a class (ruling D-X-56)
_HEDGES = ('Uncertain or qualified wording (probable, suspected, questionable, rule out, compatible with, consistent '
           'with, working diagnosis, or any similar wording) states nothing')

FINDER_SYSTEM = """You are an experienced certified medical coder (CPC/CCS) working for a physician practice. The coding review of the attached document asked the questions listed in the user's message. Before the office is asked, find whether the document itself answers each one. Read every page: headers, tables, findings, the impression, any addendum, every later page.

For each question choose one outcome. "answered": one or more sentences in this document, written for this encounter by the treating provider, or by the pathologist or radiologist about their own reading, state the answer by themselves, read literally. """ + _HEDGES + """. A title, a heading, a plan, an order, a template, default or copied line, or what is usual proves nothing in either direction: not that something was done, and not that it was not. A sentence that denies the fact answers it the other way only when it is the provider's own statement. Never add specificity, a level, a count or anything else beyond the quoted words. "conflicting": the document says different things; cite each, and do not choose. "not_documented": nothing in the document settles it; never infer it. "not_in_document": the answer is a fact about the payer, the practice, the patient's other visits or what the practice entered, such as the date of service; or it would come from someone other than the treating provider (other clinicians count only for what the official coding guidelines let them document, such as the body mass index or a pressure ulcer's stage); or the question asks for a clinical judgement, a diagnosis to be established or a cause-and-effect link, which only the treating provider can give. Never guess. Never answer a question the practice already answered. Do not mention payment, coverage or denial.

""" + prompts._OFFICE + """

Write your analysis first. Then write one section per question, in the order the questions are listed, each starting with a line that holds exactly `ANSWER q<n>`, where q<n> is the question's id as given (for example `ANSWER q1`). In each section cite the document for every passage you rely on. End your last section with a line that holds exactly `END`. Write anything that is not about one question before the first section or after that END line, and write no heading inside a section. Then end your reply with the final result as one JSON object in a ```json fenced block. Inside the JSON, do not use citations. Use this shape:

{"answers": [{"question_id": "q1", "outcome": "answered | conflicting | not_documented | not_in_document", "answer": "one plain sentence, or empty", "value": "yes, no, a number, a date or one short choice, or empty", "read": "the parts of the document you read"}]}

Write one entry for each question, with its id exactly as given."""

ANSWER_CHECKER_SYSTEM = """You are a senior coding auditor for physician billing in the United States. Another reviewer says the attached document answers the questions listed in the user's message, and gives the passages of the document it relied on. Check each answer independently. First read each passage alone, literally: does it state the answer by itself, for this encounter, in the treating provider's own words, or the pathologist's or radiologist's about their own reading? """ + _HEDGES + """; a title, heading, plan, order, template, default or copied line proves nothing in either direction; an answer that adds specificity, a level or a count beyond the passage's words is wrong; a passage that answers a neighbouring question does not answer this one. Then read the whole document, every page, for anything that contradicts, negates, qualifies or supersedes the answer: another section, a table, an addendum, a later page, a template line, or a passage about another visit, date, side, site or lesion. Agreeing with a wrong answer is the worst outcome: disagree whenever in doubt. Do not mention payment, coverage or denial.

""" + prompts._OFFICE + """

Write your analysis first. Then write one section per answer, in the order the answers are listed, each starting with a line that holds exactly `VERIFY q<n>`, where q<n> is the question's id as given (for example `VERIFY q1`). In each section cite the document for every passage you rely on. End your last section with a line that holds exactly `END`. Write anything that is not about one answer before the first section or after that END line, and write no heading inside a section. Then end your reply with the final result as one JSON object in a ```json fenced block. Inside the JSON, do not use citations. Use this shape:

{"verdicts": [{"question_id": "q1", "verdict": "agree | disagree", "alone": true, "reason": "one plain sentence"}]}

"alone" is true only when the given passages, read by themselves without the rest of the document, state the answer; otherwise false. Write one entry for each answer, with its id exactly as given."""


# --- the questions the search may be asked (R3-11 rule 5) ---------------------------------------------------------------

def askable(questions, *, answered=(), in_force=()) -> list[dict]:
    """The round's questions (as stored: {id, text, lines, codes, source}) the search may be asked, in their order: not
    CPT Studio's own (source STUDIO_SOURCE), not blank (result.blank_question), named by an id a marker can name
    (QUESTION_ID) that no other question of the round carries, and none whose text - case and white space folded, the
    exact-text rule result._folded already applies - equals a question the practice already answered on this encounter
    (``answered``) or one with a found answer in force there (``in_force``): a question asked again goes to the doctor,
    never to a second search."""
    listed = [question for question in questions or () if isinstance(question, dict)]
    ids = Counter(question.get('id') for question in listed)
    taken = {fable_result._folded(text) for text in (*answered, *in_force) if isinstance(text, str)}
    out = []
    for question in listed:
        ident, text = question.get('id'), question.get('text')
        if not (isinstance(ident, str) and QUESTION_ID.fullmatch(ident) and ids[ident] == 1 and isinstance(text, str)):
            continue
        if question.get('source') == STUDIO_SOURCE or fable_result.blank_question(text):
            continue
        if fable_result._folded(text) in taken:
            continue
        out.append(question)
    return out


# --- the requests ---------------------------------------------------------------------------------------------------------

def _lines(question: dict, rows) -> list[dict]:
    """The lines a question affects, as the finder and the checker are given them: each line's label, code, status and
    reason, and its second check's reason when it has one. ``rows``: the round's line rows (its code rows; its
    diagnosis rows too where the round has them); a label no row carries is left out."""
    by_label = {row['line']: row for row in rows or () if isinstance(row, dict) and isinstance(row.get('line'), str)}
    out = []
    for label in question.get('lines') or ():
        row = by_label.get(label) if isinstance(label, str) else None
        if row is None:
            continue
        entry = {'line': label, 'code': row.get('code'), 'status': row.get('status'), 'reason': row.get('reason')}
        check = row.get('second_check')
        if isinstance(check, dict) and isinstance(check.get('reason'), str) and check['reason'].strip():
            entry['second_check_reason'] = check['reason']
        out.append(entry)
    return out


def finder_instruction(questions, rows, context: dict) -> str:
    """The finder's user text: the askable questions (JSON: id, question, the lines it affects), then the practice
    context the round had."""
    listed = [{'id': question['id'], 'question': question['text'], 'lines': _lines(question, rows)}
              for question in questions]
    return ("The coding review's questions for this document (JSON):\n" + json.dumps(listed, indent=1)
            + f'\n\n{prompts.practice_context(context)}\n\nFind whether the document answers each question.')


def checker_instruction(proposed, questions, rows, context: dict) -> str:
    """The answer checker's user text: each proposal (a row of ``proposed``: proposals()) with its question, the lines
    it decides, the finder's answer and value and its located passages with their pages - the API's citations, never the
    finder's JSON - then the practice context the round had."""
    by_id = {question['id']: question for question in questions}
    listed = [{'id': row['question_key'], 'question': row['question'],
               'lines': _lines(by_id.get(row['question_key'], {}), rows), 'answer': row['answer'], 'value': row['value'],
               'passages': [{'passage': quote['text'], 'page': quote['page']} for quote in row['quotes']]}
              for row in proposed]
    return ('The answers another reviewer found in the document, each with the passages it relies on (JSON):\n'
            + json.dumps(listed, indent=1)
            + f'\n\n{prompts.practice_context(context)}\n\nCheck each answer against the document.')


def finder_request(*, document, questions, rows, context: dict, effort: str, model=None):
    """The finder's request over the round's own document block (studio.fable.client.build_request, unchanged), to
    ``model`` (the bench patch: the caller's, settings.MODEL_ANSWER; the coder's model when None)."""
    from . import client as fable_client  # here, not at the top: the web never loads the SDK (R2-4)

    return fable_client.build_request(system=FINDER_SYSTEM, document=document,
                                      instruction=finder_instruction(questions, rows, context), effort=effort,
                                      model=model)


def checker_request(*, document, proposed, questions, rows, context: dict, effort: str, model=None):
    """The answer checker's request over the round's own document block (studio.fable.client.build_request,
    unchanged), to ``model`` (as finder_request's)."""
    from . import client as fable_client  # here, not at the top: the web never loads the SDK (R2-4)

    return fable_client.build_request(system=ANSWER_CHECKER_SYSTEM, document=document,
                                      instruction=checker_instruction(proposed, questions, rows, context),
                                      effort=effort, model=model)


# --- the replies ----------------------------------------------------------------------------------------------------------

class Unreadable(Exception):
    """A reply holds no final JSON in the shape this step reads; the message says what (fixed words, never its text)."""


class Reply(NamedTuple):
    """One reply as read: ``entries`` - its JSON entries (None when it is Unreadable); ``problem`` - why it is
    Unreadable ('' when it is not); ``cited`` - the citations, as written, of each section, by the id its marker names
    (None: outside every section), and none at all for a malformed reply; ``malformed`` - why its sections could not be
    read exactly (MALFORMED_LINE, MALFORMED_NAMES, MALFORMED_OPEN, MALFORMED_REPEATED or MALFORMED_ORDER), '' when
    they were (module docstring: the sections; D-X-83)."""
    entries: Optional[list]
    problem: str
    cited: dict
    malformed: str


# The section words (module docstring: the sections; D-X-83): a line whose first word is one of them, read past its
# emphasis marks and whatever stands before that word, is marker-like - this step's own, and the diagnosis readers'
# (lane C's DX, DXREVIEW and DXMISSED, prompts.DX_MARK...), which D-X-83 names for both readers and which open no
# section here
_SECTION_WORDS = frozenset(word.casefold() for word in (ANSWER_MARK, VERIFY_MARK, END_MARK, prompts.DX_MARK,
                                                         prompts.DX_REVIEW_MARK, prompts.DX_MISSED_MARK))
# D-X-83's reading of a line (module docstring: the sections), derived from its normalizations - emphasis, bullets,
# list numbering or lettering, surrounding punctuation and case - rather than from a list of shapes:
# the characters that carry no letter of their own, removed once compatibility forms are folded and each letter is set
# apart from its marks (NFKD: a full-width or circled letter is its letter, "Á" is "A" and a mark): combining and
# enclosing marks, modifier letters ("ʻ", "ˈ") and format characters (a soft hyphen, a zero-width space, joiner or word
# joiner, a byte-order mark)
_NO_LETTER_OF_ITS_OWN = frozenset(('Mn', 'Mc', 'Me', 'Lm', 'Cf'))
_TAG = re.compile(r'</?[^\W\d_][^<>]*>')  # markup, read as emphasis is: "<b>", "</strong>", "<em class=x>"
# markdown's emphasis marks (* and _), read both ways: removed ("**A**NSWER q2") and as separators ("END_OF_SECTIONS")
_EMPHASIS_READINGS = (str.maketrans('', '', '*_'), str.maketrans('*_', '  '))
# letters written apart - single letters, each after one space or dot ("E N D", "E.N.D.", "A N S W E R q2", "D X D1")
# - read, too, as the word they spell
_SPACED = re.compile(r'(?<![^\W\d_])[^\W\d_](?![^\W\d_])(?:[ .][^\W\d_](?![^\W\d_]))+')
# a word: a run of letters; a hyphen is punctuation, so "END-OF-SECTIONS" and "End-stage" both begin with END
_WORD = re.compile(r'[^\W\d_]+')
# list lettering closed by a list mark: a letter repeated ("aa.", "bb)") or a roman numeral ("iv.", "(xl)", "II-A.")
_LETTERING = re.compile(r'([^\W\d_])\1+|(?=[ivxlcdm])m{0,4}(?:cm|cd|d?c{0,3})(?:xc|xl|l?x{0,3})(?:ix|iv|v?i{0,3})',
                        re.IGNORECASE)
_LIST_MARKS = frozenset('.)]:-')
# a section word joined to an id or a label and its number ("ANSWERq2", "DXD1", "DXMISSEDE1"): the word, at most one
# letter, then a digit
_JOINED_ID = re.compile('(?:' + '|'.join(sorted(_SECTION_WORDS, key=len, reverse=True)) + r')[^\W\d_]?[0-9]',
                        re.IGNORECASE)
_FENCE = re.compile(r'[ \t]*(?:`{3,}|~{3,})')  # a line opening or closing a fenced block
# a question's id as a line may name it: q, at most one character that is no letter or digit, its number, and after it
# neither a letter, a digit, nor a point or comma and a digit ("q2", "Q2:", "(q2)", "q-2", "q 2", "ANSWERSq2"; never a
# code: "Q43.1", "Q5103", "q4h")
_NAMED_ID = re.compile(r'q[\W_]?([1-9][0-9]*)(?![^\W_]|[.,][0-9])', re.IGNORECASE)
_LINE_ENDS = '\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029'  # the line boundaries str.splitlines reads


def read_finder(message, questions) -> Reply:
    """The finder's reply (module docstring): its entries, each {question_id, outcome, answer, value, read}, and its
    sections, read against ``questions`` - the askable questions it was given (finder_instruction), in their order."""
    return _read(message, ANSWER_MARK, 'answers', _finder_entry, 'the document search',
                 [question['id'] for question in questions])


def read_checker(message, proposed) -> Reply:
    """The answer checker's reply (module docstring): its entries, each {question_id, verdict, alone, reason}, and its
    sections, read against ``proposed`` - the proposals it was given (checker_instruction), in their order."""
    return _read(message, VERIFY_MARK, 'verdicts', _checker_entry, 'the answer check',
                 [row['question_key'] for row in proposed])


def _read(message, mark: str, key: str, entry, role: str, ids: list) -> Reply:
    blocks = _text_blocks(message)
    text = ''.join(block['text'] for block in blocks)
    final = fable_result.final_answer(text)
    cited, malformed = _sections(blocks, text, mark, final, ids)
    try:
        if final is None or not isinstance(final[0], dict):
            raise Unreadable(f'{role} holds no final JSON object that can be read')
        items = final[0].get(key)
        if not isinstance(items, list):
            raise Unreadable(f'{role} gives no list of {key}')
        entries = [entry(item, role) for item in items]
    except Unreadable as exc:
        return Reply(None, str(exc), cited, malformed)
    return Reply(entries, '', cited, malformed)


def _text_blocks(message) -> list[dict]:
    content = message.get('content') if isinstance(message, dict) else None
    return [block for block in content if isinstance(block, dict) and block.get('type') == 'text'
            and isinstance(block.get('text'), str)] if isinstance(content, list) else []


def _text(item: dict, name: str, role: str) -> str:
    """A field that is text: a string as written; '' when it is null or absent; Unreadable for any other shape."""
    value = item.get(name)
    if value is None:
        return ''
    if not isinstance(value, str):
        raise Unreadable(f'an entry of {role} gives its {name} in a shape that is not text')
    return value


def _finder_entry(item, role: str) -> dict:
    if not isinstance(item, dict) or not isinstance(item.get('question_id'), str):
        raise Unreadable(f'an entry of {role} names no question')
    return {'question_id': item['question_id'],
            **{name: _text(item, name, role) for name in ('outcome', 'answer', 'value', 'read')}}


def _checker_entry(item, role: str) -> dict:
    if not isinstance(item, dict) or not isinstance(item.get('question_id'), str):
        raise Unreadable(f'an entry of {role} names no question')
    return {'question_id': item['question_id'], 'verdict': _text(item, 'verdict', role), 'alone': item.get('alone'),
            'reason': _text(item, 'reason', role)}


def _marker(line: str, mark: str) -> Optional[str]:
    """The id a marker of ``mark`` names ('q3'), or None when ``line`` is not exactly one."""
    found = re.fullmatch(rf'{mark} (q[1-9][0-9]*)[ \t\r]*', line)
    return found.group(1) if found else None


def _readings(line: str) -> list[str]:
    """``line`` as D-X-83 reads a line (module docstring: the sections): its letters as written - compatibility forms
    folded, each letter apart from its marks, every character with no letter of its own removed -, with its markup kept
    and removed, and in each its emphasis marks removed and read as separators; then each of those four with letters
    written apart read as the word they spell: eight readings, the line marker-like (or naming an id) when any is."""
    letters = ''.join(char for char in unicodedata.normalize('NFKD', line)
                      if unicodedata.category(char) not in _NO_LETTER_OF_ITS_OWN)
    readings = [text.translate(table) for text in (letters, _TAG.sub('', letters)) for table in _EMPHASIS_READINGS]
    return readings + [_SPACED.sub(_spelled, reading) for reading in readings]


def _spelled(apart) -> str:
    """The word letters written apart spell (_SPACED): "E N D" is "END"."""
    return re.sub(r'[ .]', '', apart.group())


def _set_aside(reading: str, word) -> bool:
    """Whether ``word`` (a _WORD match in ``reading``), standing before the line's first other word, is a bullet, list
    numbering or lettering, or a label (module docstring: the sections): a single letter ("o", "a -", "(b)"), a word
    joined to a digit ("1a", "A1.", "Q2.", "2nd", "q2"), or list lettering closed by a list mark ("aa.", "iv)",
    "II-A.")."""
    before, after = reading[word.start() - 1:word.start()], reading[word.end():word.end() + 1]
    return (len(word.group()) == 1 or before.isdigit() or after.isdigit()
            or (after in _LIST_MARKS and _LETTERING.fullmatch(word.group()) is not None))


def _marker_like(line: str) -> bool:
    """Whether ``line`` reads as a marker (module docstring: the sections; D-X-83): in any of its readings (_readings),
    its first word - whatever is not a letter, and any bullet, list numbering or lettering or label (_set_aside),
    set aside before it - is a section word, or a section word joined to an id or a label (_JOINED_ID); or its letters
    spell nothing but a section word ("E N D")."""
    for reading in _readings(line):
        if ''.join(_WORD.findall(reading)).casefold() in _SECTION_WORDS:
            return True
        for word in _WORD.finditer(reading):
            if word.group().casefold() in _SECTION_WORDS or _JOINED_ID.match(reading, word.start()) is not None:
                return True
            if not _set_aside(reading, word):
                break
    return False


def _names_another(line: str, own: str, ids) -> bool:
    """Whether ``line`` - in any of its readings - names by its id a question of ``ids`` (the questions the reply was
    given) other than ``own``, the question of the section it stands in (module docstring: the sections)."""
    return any(f'q{named.group(1)}' in ids and f'q{named.group(1)}' != own
               for reading in _readings(line) for named in _NAMED_ID.finditer(reading))


def _sections(blocks: list[dict], text: str, mark: str, final, ids: list) -> tuple[dict, str]:
    """({id or None: [citation as written]}, why the reply is malformed - '' when its sections were read exactly) of the
    text blocks of one reply, joined as ``text``; ``final``: result.final_answer(text); ``ids``: the questions the reply
    was given, in their order (module docstring: the sections). A malformed reply files nothing: {} (D-X-83)."""
    stop = final[1] if final is not None else len(text)  # nothing at or after the final answer's start is read
    events, order, malformed, offset = [], [], '', 0  # events: (where a section starts or ends, its id; None: an end)
    inside = None  # the id of the section the line stands in, None outside every section
    for line in text.splitlines(keepends=True):  # a line ends at every line boundary
        if offset >= stop:
            break
        read = line.rstrip(_LINE_ENDS)[:stop - offset]  # the line, up to the final answer when it starts inside it
        ident = _marker(read, mark)
        if ident is not None:
            events.append((offset, ident))
            order.append(ident)
            inside = ident
        elif read.strip() == END_MARK or _FENCE.match(read):
            events.append((offset + len(read) - len(read.lstrip()), None))
            inside = None
        elif not malformed and _marker_like(read):
            malformed = MALFORMED_LINE
        elif not malformed and inside is not None and _names_another(read, inside, ids):
            malformed = MALFORMED_NAMES  # a label for another question, whatever its shape: never filed in this one
        offset += len(line)
    if not malformed and final is not None and order and events[-1][1] is not None:
        malformed = MALFORMED_OPEN  # the final answer would close the last section: its closing summary would join it
    if not malformed and len(set(order)) != len(order):
        malformed = MALFORMED_REPEATED
    if not malformed and order != list(ids):
        malformed = MALFORMED_ORDER
    if malformed:
        return {}, malformed  # D-X-83: no section of a malformed reply counts for any question - never a partial filing
    if final is not None:
        events.append((stop, None))  # the final answer, wherever it starts, ends the section it is in
    offsets = [at for at, _ in events]
    cited, start = {}, 0
    for block in blocks:
        end = start + len(block['text'])
        first, past = bisect.bisect_left(offsets, start), bisect.bisect_left(offsets, end)
        key = events[first - 1][1] if first == past and first else None
        citations = block.get('citations')
        for citation in citations if isinstance(citations, list) else ():
            cited.setdefault(key, []).append(citation)
        start = end
    return cited, ''


# --- V0 and the agree rule -------------------------------------------------------------------------------------------------

def located(citation, document) -> Optional[dict]:
    """The passage one of the API's citations gives when it is located in this request's ``document``
    (studio.fable.document.Document; module docstring: V0), as {'text', 'page', 'start', 'end'}; None when it is not."""
    if not isinstance(citation, dict):
        return None
    text = citation.get('cited_text')
    if not isinstance(text, str) or fable_result.blank_question(text):
        return None
    if type(citation.get('document_index')) is not int or citation['document_index'] != 0:
        return None
    title = citation.get('document_title')
    if title is not None and title != document.title:
        return None
    source = document.stored_block.get('source') if isinstance(document.stored_block, dict) else None
    if not isinstance(source, dict):
        return None
    if source.get('type') == 'text':
        body, start, end = source.get('data'), citation.get('start_char_index'), citation.get('end_char_index')
        if (citation.get('type') != 'char_location' or not isinstance(body, str) or type(start) is not int
                or type(end) is not int or not 0 <= start < end <= len(body) or body[start:end] != text):
            return None
        return {'text': text, 'page': None, 'start': start, 'end': end}
    if source.get('type') == 'base64' and citation.get('type') == 'page_location':
        page, last = citation.get('start_page_number'), citation.get('end_page_number')
        if type(page) is int and page >= 1 and (last is None or (type(last) is int and last >= page)):
            return {'text': text, 'page': page, 'start': None, 'end': None}
    return None


def _passage(citation) -> Optional[dict]:
    """A citation of the checker's, as recorded (FoundAnswer.checker_citations): its text and place as written, read
    as nothing more."""
    if not isinstance(citation, dict) or not isinstance(citation.get('cited_text'), str):
        return None
    kind = citation.get('type')
    page = citation.get('start_page_number') if kind == 'page_location' else None
    start, end = ((citation.get('start_char_index'), citation.get('end_char_index')) if kind == 'char_location'
                  else (None, None))
    return {'text': citation['cited_text'], 'page': page if type(page) is int else None,
            'start': start if type(start) is int else None, 'end': end if type(end) is int else None}


def structural(questions, finder: Reply, document) -> list[dict]:
    """One row per askable question (``questions``: askable(), as read_finder read the reply against), in order -
    FoundAnswer's fields - with V0's structural part read (module docstring): reason PROPOSED for a question that passed
    it, else the first rule it failed. [] for an unreadable finder (D-X-61) and for a malformed one (D-X-83)."""
    if finder.entries is None or finder.malformed:
        return []
    entries: dict[str, list] = {}
    for entry in finder.entries:
        entries.setdefault(entry['question_id'], []).append(entry)
    rows = []
    for question in questions:
        key = question['id']
        cited = finder.cited.get(key, [])
        quotes = [quote for quote in (located(citation, document) for citation in cited) if quote is not None]
        row = {'question_key': key, 'question': question['text'], 'outcome': '', 'answer': '', 'value': '',
               'quotes': quotes, 'checker_citations': [], 'verdict': '', 'alone': None, 'accepted': False,
               'reason': PROPOSED}
        own = entries.get(key, [])
        if not own:
            row['reason'] = MISSING
        elif len(own) > 1:
            row['reason'] = ANSWERED_TWICE
        else:
            entry = own[0]
            fits = len(entry['answer']) <= ANSWER_CHARS and len(entry['value']) <= VALUE_CHARS
            row.update(outcome=entry['outcome'] if entry['outcome'] in OUTCOMES else '',
                       answer=entry['answer'] if len(entry['answer']) <= ANSWER_CHARS else '',
                       value=entry['value'] if len(entry['value']) <= VALUE_CHARS else '')
            if not fits:
                row['reason'] = TOO_LONG
            elif entry['outcome'] != ANSWERED:
                row['reason'] = NOT_ANSWERED
            elif fable_result.blank_question(entry['answer']):
                row['reason'] = BLANK_ANSWER
            elif not cited:
                row['reason'] = NO_CITATION
            elif len(quotes) != len(cited):
                row['reason'] = NOT_LOCATED
        rows.append(row)
    return rows


def proposals(rows) -> list[dict]:
    """The rows that passed V0's structural part: the answers the checker is asked about, in order."""
    return [row for row in rows if row['reason'] == PROPOSED]


def judged(rows, checker: Optional[Reply], *, held: bool = False) -> list[dict]:
    """The rows (structural()) with the agree rule read (module docstring): each proposal accepted or not, with its
    reason, and its checker's citations, verdict and alone as the reply wrote them; every other row as it was.
    ``checker``: the checker's reply (read_checker over proposals(rows)), None when it was not asked or its run did not
    succeed; ``held``: whether an answer hold stands now, read again by the caller right before this acceptance. [] -
    no row at all - for a malformed checker reply (D-X-83)."""
    if checker is not None and checker.malformed:
        return []
    verdicts: dict[str, list] = {}
    if checker is not None and checker.entries is not None:
        for entry in checker.entries:
            verdicts.setdefault(entry['question_id'], []).append(entry)
    out = []
    for row in rows:
        row = dict(row)
        if row['reason'] != PROPOSED:
            out.append(row)
            continue
        key = row['question_key']
        found = verdicts.get(key, [])
        if checker is not None:
            row['checker_citations'] = [passage for passage in map(_passage, checker.cited.get(key, ()))
                                        if passage is not None]
        if len(found) == 1:
            row['verdict'] = found[0]['verdict'] if found[0]['verdict'] in VERDICTS else ''
            row['alone'] = found[0]['alone'] if isinstance(found[0]['alone'], bool) else None
        if held:
            row['reason'] = HOLD
        elif checker is None:
            row['reason'] = NOT_CHECKED
        elif checker.entries is None:
            row['reason'] = CHECKER_UNREADABLE
        elif not found:
            row['reason'] = NO_VERDICT
        elif len(found) > 1:
            row['reason'] = VERDICT_TWICE
        elif found[0]['verdict'] != AGREE:
            row['reason'] = NOT_AGREED
        elif found[0]['alone'] is not True:
            row['reason'] = NOT_ALONE
        else:
            row['reason'], row['accepted'] = ACCEPTED, True
        out.append(row)
    return out


def found_rows(questions, finder: Reply, checker: Optional[Reply], *, document, held: bool = False) -> list[dict]:
    """The FoundAnswer rows of a searched round (module docstring: the rows): one per askable question, accepted or not;
    none for an unreadable finder, and none when either reply is malformed (D-X-83)."""
    return judged(structural(questions, finder, document), checker, held=held)


def result_record(*, finder: Optional[Reply] = None, checker: Optional[Reply] = None, rows=(), skipped: str = '') -> dict:
    """What CodingRound.answer_result holds of the search (R3-11, R3-13): why it did not run or ended early (a fixed
    word, '' when it ran to the end; MALFORMED, unless the caller names another, when either reply is malformed -
    D-X-83: the step's answers.searched row takes the same word as its reason), both replies as read - their entries,
    the checker's reasons among them, why either was unreadable and why either was malformed -, each question's
    reason, and how many rows were written (rows: 0 for an unreadable finder, D-X-61, and 0 whenever a reply is
    malformed, whatever ``rows`` says, D-X-83). It is content: the operator reads it only through the console's
    content opening."""
    malformed = any(reply is not None and reply.malformed for reply in (finder, checker))
    rows = () if malformed else rows
    return {'skipped': skipped or (MALFORMED if malformed else ''),
            'finder': None if finder is None else {'problem': finder.problem, 'malformed': finder.malformed,
                                                   'answers': finder.entries},
            'checker': None if checker is None else {'problem': checker.problem, 'malformed': checker.malformed,
                                                     'verdicts': checker.entries},
            'reasons': {row['question_key']: row['reason'] for row in rows}, 'rows': len(rows)}


# --- the renderings (D-X-66) ---------------------------------------------------------------------------------------------

def _where(quote: dict) -> str:
    page = quote.get('page')
    return f' (page {page})' if type(page) is int else ''


def chosen_rendering(quote: dict) -> str:
    """The fixed text of a passage a member chooses in a conflict (R3-14): "The document says: «…» (page N)", without
    the page for a passage that has none."""
    return f'The document says: «{quote["text"]}»{_where(quote)}'


def passage_rendering(quote: dict) -> str:
    """A passage as the next round's block shows it (R3-12): 'Passage (page N), the document's own words: "…"',
    without the page for a passage that has none."""
    return f'Passage{_where(quote)}, the document\'s own words: "{quote["text"]}"'


def options(row: dict) -> list[str]:
    """The options a found answer offers (D-F-33, D-X-66): each distinct located passage's chosen rendering, in order,
    when the finder's outcome is "conflicting", at least two distinct passages are located and every rendering fits a
    member's answer; otherwise none, and every passage is help. Distinct: other words once white space is folded, or
    another page - the page's own key (studio.customer.found_quotes), the first passage of each kept."""
    if row.get('outcome') != CONFLICTING:
        return []
    distinct, seen = [], set()
    for quote in row.get('quotes') or ():
        if isinstance(quote, dict) and isinstance(quote.get('text'), str) and quote['text'].strip():
            page = quote.get('page')
            key = (' '.join(quote['text'].split()), page if type(page) is int and page > 0 else None)
            if key not in seen:
                seen.add(key)
                distinct.append(quote)
    rendered = [chosen_rendering(quote) for quote in distinct]
    if len(rendered) < 2 or any(len(text) > CODING_ANSWER_CHARS for text in rendered):
        return []
    return rendered
