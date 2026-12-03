"""The reader's and the checker's instructions (BUILD-SPEC 4.2): the proof's texts (D353, proof-d352/tools/
fable_proof.py), with the description field dropped from both JSON shapes, the physician's-office rule, the one
section per line and, for the checker, no repeated questions. The practice's own information travels in the user text,
outside the document.

Questions (D370, D372): each question is written once, in the answer's top-level "questions", with an id - the
reader's Q1, Q2.., the checker's new ones C1, C2.. - and the lines it concerns in "affects"; a code, a review and a
missed code name the questions they depend on in "question_ids", in place of a question text of their own. The
checker's user text gives it the reader's questions with their ids beside the reader's lines, so it refers to a
question already asked instead of writing it again (studio.fable.result merges by id).

Line identity (FIX-SPEC section 1): the reader's codes are the lines L1..Ln in the order of its JSON list and the
checker's missed codes the lines M1..Mk in theirs. Each section starts with a marker line that studio.fable.result reads
to file a citation under its line: `LINE L<n> <code>` (reader), `REVIEW L<n> <code>` and `MISSED M<k> <code>`
(checker). The checker is given every reader line with its label and names the line each review is about. Both end
their last section with a line holding exactly `END` (FIX-SPEC-2 section 4), so what they write after it - an overview,
documentation problems - is never read as part of the last line's section.

ICD-10-CM diagnoses (release 3, R3-6; the owner's product decision D430). READER_SYSTEM and CHECKER_SYSTEM stay release
2's, byte for byte: a round coded with ICD-10 off is sent exactly what release 2 sends (D-X-41). A round coded with
ICD-10 on (its mode fixed when the round is made, studio.jobs.context_snapshot, D-X-54) is sent READER_SYSTEM_DX and
CHECKER_SYSTEM_DX: release 2's texts with an ICD-10-CM paragraph each, written as principles of the ICD-10-CM Official
Guidelines and the coding-compliance rules of specification 2.4 (A1-A11) - never a word list, a code list or a
code-family rule (D358) - uncertain wording named by the Guidelines' own IV.H words as a class (D-X-56), no ICD-10-CM
code in any example; the JSON additions ("diagnoses" and each code's "diagnosis_pointers"; "diagnosis_reviews",
"missed_diagnoses", each review's "correct_diagnosis_pointers" and each missed code's "diagnosis_pointers"); and the
diagnosis sections' markers, `DX D<n> <code>` (reader), `DXREVIEW D<n> <code>` and `DXMISSED E<k> <code>` (checker), the
reader's diagnoses being the lines D1..Dn in the order of its list and the checker's missed ones E1..Ek in theirs. The
checker's user text with ICD-10 on (checker_instruction_dx) adds the reader's diagnoses and each line's pointers, and -
only for a round coded with ICD10=checker (D-F-4, the owner's yes D435) - the official facts studio.reference.icd10cm
renders (pinned in the blob gate, D-F-42).

After P1's stop (the lead's decisions-23, from the blind class diagnosis; principles only, no code, word list or example
from a document): both DX texts gained the follow-up arm of the first-listed rule before the screening arm - an exam
that looks again for a condition whose treatment is complete and which no longer exists is a follow-up (ICD-10-CM
Guidelines I.C.21.c.8), its category read from the facts the provider states, never from the word the note uses for the
visit or a practice's or payer's preference (D-X-122; that wording superseded by D-X-127, below); the checker's reason
"a condition treated before that no longer exists, coded as current" (D-X-122); the release in force - codes newer than
the coder knows, the most specific code that release has, an added code only when the documentation supports it, and the
checker's reason "less specific than the document when the release in force has a code for the documented detail"
(D-X-123); and at most four diagnosis pointers a line, the claim's limit, the primary first (D-X-124). The history rule
and "code only what the treating provider states" are kept whole (the screening and symptom arms were, until D-X-127).
With ICD-10 on, both reads' user texts end the practice's information with the codes the release in force added
(reader_instruction_dx, checker_instruction_dx; D-X-123 widens D435's exception to this one block, for both reads):
rendered by studio.reference.icd10cm.release_added from the installed lists and the round's date of service alone, never
the note.

After the adversarial pass over that fix (lane DX repair; the Guidelines' own bounds, principles only): the follow-up
arm was not an exam done for a symptom (I.C.21.c.5, IV.K); a condition that still exists and is the reason for the exam
was listed first, as the procedure's reason, with the history code after it (I.C.21.c.3, IV.G); a condition found
returned took the follow-up code's place, with no personal history code for a malignancy found again at its former site
(I.C.2.d, I.C.2.m) - bounds that went with the arm under D-X-127, below; the category sentence was made the diagnoses',
followed by the sentence that it never settles the procedure codes, whose billing as a screening follows the payer's
rules (the payer-question rule for procedure lines kept; that sentence stands); and the checker's pointer paragraph says
which pointer differences are a reason to disagree - a wrong primary, a dangling or unsupporting pointer - and which are
not: another choice among the supporting diagnoses after the primary, or more than four (D-F-5: beyond four the biller
chooses).

The lead's decisions-24 (D-X-127, superseding D-X-122's arm wording: the first-listed rule by principle, not by arms,
after that repair's pass showed each enumerated arm and bound opening the next gap): in READER_SYSTEM_DX the whole
first-listed sentence, its arms and bounds, and the category sentence are one principle - list first the diagnosis
chiefly responsible for the service, as the ICD-10-CM Official Guidelines for outpatient services (Section IV) and their
Z-code rules (I.C.21) sequence it: for a procedure its reason, or the confirmed postoperative diagnosis when it differs;
the kind of encounter decided from the facts the provider states, not from the word the note uses for the visit and
never from a practice's or a payer's preference; then the codes sequenced as the Guidelines direct for that kind of
encounter. CHECKER_SYSTEM_DX's pointer rule takes the same principle, in the same words, followed by D-X-122's "placing
stated facts in the category the Guidelines give them is coding, not an inference". Kept as they were: the sentence that
this never settles the procedure codes (guideline-4), every later rule of both paragraphs, the checker's reason "a
condition treated before that no longer exists, coded as current", its pointer latitude (guideline-5), the release in
force and the claim's limit of four pointers (D-X-128).

The focused pass over D-X-127 (the lead's D-X-129: one guideline lens, two finders, each finding re-tested) and its
repair (lane DX principle repair; principle wording only - no arm, case list or code list): in both texts the
principle's procedure clause yields where the classification's conventions or the Guidelines' general or
chapter-specific rules sequence the codes otherwise - IV.A's own precedence, attached to the clause it governs, so a
screening that finds a condition keeps the screening code first (I.C.21.c.5) and a convention's code-first note is
followed (gi-0); the facts the kind of encounter is decided from say whether what was treated is gone or still under
care during its healing or recovery phase - the fact that separates aftercare, or an injury's care while it heals or
recovers, from a follow-up once the condition is gone (I.C.21.c.7, I.C.19.a, I.C.21.c.8), the kinds staying as D-X-127
rules them (other-0); and the integral-sign rule, the reader's and the checker's reason to disagree, yields where the
classification or the Guidelines direct the sign or symptom - the Guidelines' own qualifier (I.B.5, I.C.18.b), as for a
pain code I.C.6.b.1 or I.C.19.g.2 directs (other-1).

Release 3.2, the accuracy plan's instruction fixes (D-R32-T1 to D-R32-T3, recorded on its branch; the owner's D497,
D498 and D500): the owner's trimmed sentences, character for character, each one module constant that both DX texts
read and neither of release 2's (D-X-41), and no other wording. Fix 2, ask instead of deciding (_ASK): in
READER_SYSTEM_DX in place of release 2's two ask sentences, their screening-modifier example among them; in
CHECKER_SYSTEM_DX, which has no such sentences, after its question rule. Its second half: checker_instruction_dx gives
the reader's documentation problems as combine reads them (studio.fable.result.listing with diagnoses: _problems, never
the round's unreadable diagnosis items) after the reader's questions; the text a round coded with ICD-10 off is sent
(checker_instruction) is release 2's. Fix 3, what
belongs on this doctor's claim (_CLAIM): a paragraph of its own in both DX texts, after the paragraph that says what
to decide or to check, before the ICD-10-CM paragraph. Fix 4, diagnosis codes (_DIAGNOSIS; D-X-127 extended from
sequencing to choosing, D-R32-T2): in READER_SYSTEM_DX in place of its specificity sentence, in CHECKER_SYSTEM_DX after
its agreement sentence, which loses release 3's specificity clause (D-R32-T3 (d), as amended 2026-12-01), its reasons
to disagree losing "more specific than the document" too (D-R32-T3 (d), as amended again after the round-2
refutation: only with both out do the two texts take a diagnosis's specificity from the classification's
conventions); and D-X-123's clause that merged "other" and "unspecified" leaves the release in force in both, its
sentence otherwise kept. Release 3's link rule leaves both DX texts (D-R32-T3 (e)): the reader's sentence coding a
complication or a cause-and-effect link only when the provider states it, and the checker's matching reason to
disagree, which beside these sentences pointed against the classification's "with" convention (I.A.15); a link
the classification does not presume is still coded only when the provider states it.

Fix 2's sentence as the lead's D504 amended it (D-R32-T3 (a), amended a third time 2026-12-01): the owner's trimmed
sentence with the two clauses his trim cut put back - after the sentence that asks, one that releases the question
once the office has answered or has nothing to add; at the end of the sentence that says what not to ask, a result
not yet known - the plan's own meaning, restored by the lead and told to the owner, who may have them taken out;
every other character of the trimmed sentence kept, and still the one constant both DX texts read.

After the round-3 refutation (D-R32-T3 (a), amended a fourth time 2026-12-01; findings I-r3-0-0 and I-r3-0-1), by
deletion only: the release waits for the office to have nothing to add - any reply, one that settles nothing among
them, had released it - and the clause on a result not yet known is out again, since a code can depend on such a
result; so _ASK is the owner's trimmed sentence with one sentence of release after the sentence that asks. And the
sentence that this never settles the procedure codes ends at the payer's rules in both DX texts (D-R32-T3, amended
a fourth time, and D-X-127; finding I-r3-0-3): its payer clause held a payer choice once the office had nothing to
add, where the release decides it; a payer rule the coder doesn't know is asked about through _ASK.

The link sentence (D-R32-T3, amended a fifth time 2026-12-01: the lead's D507; round-3 finding I-r3-0-2): one module
constant, _LINK, that both DX texts read immediately after _DIAGNOSIS, one space between them, and that nothing else
reads - neither of release 2's texts holds it (D-X-41): a link a guideline requires the provider to document - I.A.15's
own exception to its "with" presumption: the sepsis guideline's organ dysfunction not clearly associated with the
sepsis, and complications of care (I.B.16) - is coded only when the provider documents it, and asked about otherwise.
Narrowed to where a guideline requires the documented link, so the classification's "with" convention, where the
link is presumed, stands, and release 3's link rule stays out; the round-3 reviewer's principle, in the words the
lead decided, told to the owner, who may have it taken out.

The link sentence as amended a sixth time (D-R32-T3, 2026-12-01: the lead's D510; the merged fix's round-1 findings
F-r1-0-1 and F-r1-2-0), by deletion only: it loses " between two conditions", I.A.15's own phrase, which did not
reach the link I.B.16 requires the provider to document - between a condition and the care or procedure - though
the paragraph above said it did. Its reach, stated as it is (F-r1-2-3): every link a guideline requires documented -
I.A.15's second paragraph is itself such a guideline for two conditions the classification's relational terms do
not link - not only I.A.15's exception, and never the "with" pairs the classification presumes; its "otherwise ask"
reaches them all, in both DX texts.

The link sentence as amended a seventh time (D-R32-T3, 2026-12-02: the lead's D511; the merged fix's round-1
findings F-r1-2-3 and F-r1-2-2), by deletion only: it loses "; otherwise ask", so it is a coding rule over that
same reach - a link a guideline requires documented is coded only when the provider documents it, in both DX
texts - and it asks nothing itself. Its ask is _ASK's: a link the note leaves unclear is a fact the note leaves
unclear, or one only the doctor's own judgment settles, asked of the office in plain words and released once the
office has nothing to add. Gone with it are the checker's own question about such a link, which held a correct
ready line it named (D-R32-1 (a)), and the two opposite orders a round after "nothing to add" carried. Told to the
owner, who may have it taken out.

READER_SYSTEM_DX's meaning of needs_answer (D-R32-T3 (g), the seventh amendment, 2026-12-02: the lead's D511; the
merged fix's round-1 finding F-r1-0-3): release 2's meaning with seven words after "does not settle", so that a code
needs an answer while it depends on a fact the document does not settle, until the office has nothing to add - the
definition ends where _ASK's release begins, and the reader is no longer told a code still needs an answer once the
office has nothing to add, beside the sentence that tells it to decide then and not ask again. Six of the seven
words are _ASK's own release, joined by "until"; they are new words, the lead's, told to the owner, who may have
them taken out. Only READER_SYSTEM_DX: READER_SYSTEM keeps release 2's meaning byte for byte (D-X-41), and neither
checker text has a status-meanings paragraph.

Release 4.1, the accuracy follow-up's instruction fixes (D-R41-1 to D-R41-3; the lead's D564, from the review of the
owner's second accuracy test, on his "fix the class, not the document" and D497): three sentences, each one module
constant the DX texts read and neither of release 2's (D-X-41), none naming a modifier, a code or an example, and none
asking anything itself - a fact the note leaves missing is asked about through _ASK and released once the office has
nothing to add (D511's lesson, above). D-R41-1 (_SITES): READER_SYSTEM_DX's "List each code once." becomes the
principle that a code done at more than one site, a modifier naming each, is listed once per site with that site's
modifier and its own units, since a line's modifiers apply to every unit on it - the sentence that ruled the two-line
answer out (two digits merged on one line of two units, a digit billed twice once the second check's line was
approved) -, narrowed after the mandatory refutation (OVR-1, OVR-2) to a code one unit of which covers one site: a
code whose unit can cover several sites (an area, a length or a quantity summed across them) stays one line, and a
procedure done on both sides whose code takes the bilateral modifier is listed as D-R41-2 says; READER_SYSTEM keeps
"List each code once." byte for byte, and the checker, which disagreed with both merged lines, is not told it. D-R41-2 (_BILATERAL) and D-R41-3 (_INTERPRETATION): a paragraph of their own in both DX texts,
after the claim paragraph and before the ICD-10-CM one - a procedure done on both sides whose code takes the bilateral
modifier, an add-on code too, is one line with it unless the practice has said its payer wants a line per side, a
unit never standing for a side, its units counting what the code counts, each one done on both sides (the structures
one unit covers on a side counting as one), and what is done on one side only, beyond what pairs with the other side,
its own line (the lead's D597 and D601, after round 2 of the refutation and its re-check); and a radiological
supervision and interpretation is billed apart from the procedure
only when the document states what the images showed. No code reads any of them: the coder is unchanged otherwise
(D358). And the ICD-10 follow-up (the lead's D569, on the owner's D568: Fable decides, code only retrieves official
data): the checker of a round coded with ICD10=checker is given the Official Guidelines' sections and the Tabular
List's notes on each listed code the release's list holds (studio.reference.icd10cm_official, studio.jobs.
_with_official); the texts are unchanged for it. The reader's "index_entry" - the Alphabetic Index entry a diagnosis
was coded from, for an Index lookup - was asked for and taken out again: the lookup is deferred from release 4.1 (the
lead's D592, after the mandatory refutation), so READER_SYSTEM_DX's JSON is the classes' text again.
"""
from __future__ import annotations

import json

READER_MARK, CHECKER_MARK, MISSED_MARK = 'LINE', 'REVIEW', 'MISSED'  # the section markers (result.citations)
END_MARK = 'END'  # the line that ends the last section (result.citations)
# release 3 (R3-6): the diagnosis sections' markers - the reader's DX D<n>, the checker's DXREVIEW D<n> and DXMISSED
# E<k>, each followed by the code (result.citations)
DX_MARK, DX_REVIEW_MARK, DX_MISSED_MARK = 'DX', 'DXREVIEW', 'DXMISSED'

_OFFICE = ("Write for the physician's office. Never mention artificial intelligence, models, software, vendors or "
           "'the first coder'; say 'the coding review' or 'the second check' if you must refer to a review.")

# Release 3.2, the accuracy plan's instruction fixes (D-R32-T3; the owner's D497, D498 and D500): his trimmed
# sentences, character for character, one constant each, which both DX texts read and neither of release 2's
# (D-X-41). Fix 2, ask instead of deciding: in READER_SYSTEM_DX in place of release 2's two ask sentences, in
# CHECKER_SYSTEM_DX after its question rule. As the lead's D504 amended it (D-R32-T3 (a), amended a third time
# 2026-12-01; INSTRUCTION-SENTENCES-R32-AMENDED.md): his trimmed sentence with the two clauses his trim cut put
# back, the plan's own meaning, told to him - he may have them taken out; and as the round-3 repair left it
# (amended a fourth time, by deletion only: findings I-r3-0-0 and I-r3-0-1): the question released only once the
# office has nothing to add, and no result not yet known exempted - his trimmed sentence with one sentence of release.
_ASK = ("If a code, its units or modifiers, a diagnosis, or whether to bill a service depends on a fact the note leaves "
        "missing, unclear or contradictory, on the doctor's own judgment, or on a payer or practice rule you don't know, "
        "ask the doctor's office in plain words; don't decide it yourself. Once the office has nothing to add, decide "
        "it yourself; don't ask it again. Don't ask about what the code set or the national edits already settle.")
# Fix 3, what belongs on this doctor's claim: a paragraph of its own in both DX texts, after the paragraph that says
# what to decide (READER_SYSTEM_DX) or what to check (CHECKER_SYSTEM_DX), before the ICD-10-CM paragraph.
_CLAIM = ("Bill what this clinician did, as the coding rules say, never by what a code pays. Leave out a service the "
          "clinician performed only for a coding rule you can name. A visit's level counts only the visit's own work.")
# Fix 4, diagnosis codes (D-R32-T2): in READER_SYSTEM_DX in place of its specificity sentence, in CHECKER_SYSTEM_DX
# after its agreement sentence, which loses release 3's specificity clause (D-R32-T3 (d), as amended 2026-12-01), its
# reasons to disagree losing "more specific than the document" (D-R32-T3 (d), as amended again).
_DIAGNOSIS = ("Find each diagnosis through the Index, then the Tabular List. With no further detail, use the Index's "
              'default; use "other" for a stated detail that has no code of its own, and "unspecified" only when the '
              "note doesn't give the detail.")
# The link sentence (D-R32-T3, amended a fifth time 2026-12-01: the lead's D507; round-3 finding I-r3-0-2): in both DX
# texts immediately after _DIAGNOSIS, one space between them, and in neither of release 2's. A link a guideline
# requires the provider to document (I.A.15's own exception: the sepsis guideline, complications of care), coded only
# when the provider documents it; narrowed to that, so the "with" convention's presumed links stand. The round-3
# reviewer's principle, in the words the lead decided (INSTRUCTION-SENTENCES-R32-AMENDED.md's _LINK), told to the
# owner, who may have it taken out. Amended a sixth time 2026-12-01 (the lead's D510; the merged fix's round-1
# findings F-r1-0-1 and F-r1-2-0), by deletion only: " between two conditions" out, so it reaches a condition and
# the care or procedure (I.B.16); its reach is every link a guideline requires documented (F-r1-2-3). Amended a
# seventh time 2026-12-02 (the lead's D511; the merged fix's round-1 findings F-r1-2-3 and F-r1-2-2), by deletion
# only: "; otherwise ask" out, so it is a coding rule over that whole reach and asks nothing itself - its ask is
# _ASK's, released once the office has nothing to add; told to the owner, who may have it taken out.
_LINK = ("Where a guideline requires a documented link, code the link only when the provider "
         "documents it.")

# Release 4.1, the accuracy follow-up's instruction fixes (D-R41-1 to D-R41-3; the lead's D564, on the owner's "fix the
# class, not the document" and his D497: a few short plain principles, no list of codes, rules or cases). Each is one
# module constant, as release 3.2's are, read by the DX texts only - release 2's READER_SYSTEM and CHECKER_SYSTEM stay
# byte for byte (D-X-41) - and none asks anything itself: a fact the note leaves missing is asked about through _ASK,
# released once the office has nothing to add (D511's lesson: a sentence's own "otherwise ask" gave two opposite orders
# after "nothing to add").
# D-R41-1, a line per site (the accuracy test's ORT-230 and ORT-216: two digits merged on one line of two units, each
# with both digits' modifiers, so approving it with the second check's line billed a digit twice): in READER_SYSTEM_DX
# in place of release 2's "List each code once.", which ruled the two-line answer out; the checker, which caught both,
# is not told it. Narrowed by principle after the mandatory refutation (D-R41-1 as amended; OVR-1, OVR-2): a line per
# site only where one unit of the code covers one site - a code whose unit can cover several sites (an area, a length
# or a quantity summed across them: debridement, repairs) stays one line, and a procedure done on both sides whose code
# takes the bilateral modifier follows _BILATERAL (one line, the modifier, its units counting what the code counts),
# the precedence said in the sentence itself, since the reader is sent both.
_SITES = ("List each code once, but when one unit of a code covers one site and the code is done at more than one "
          "site, a modifier naming each site, list it once per site, with that site's modifier and its own units: a "
          "line's modifiers apply to every unit on it. A code whose unit can cover several sites, counting an area, a "
          "length or a quantity summed across them, stays one line, and a procedure done on both sides whose code "
          "takes the bilateral modifier is listed as said above.")
# D-R41-2, a procedure on both sides (NEU-227: an add-on code done on both sides billed as two units with no side,
# by both reads): in both DX texts, a paragraph of its own with D-R41-3's after the claim paragraph. Amended by the
# lead's D597 (round 2 of the refutation, SENT-1): unequal sites per side (two toes of one foot, one of the other) were
# sent to one line, a site unbilled or one never treated billed; said in the sentence both reads are sent, so the
# checker gets the precedence the reader's site sentence yields to. Restated by the lead's D601 (the re-check's R2C-1:
# D597's words counted the line's units in sites, so a code whose one unit covers several structures on a side was
# split or multiplied) by the principle D-R41-2 records: its units count what the code counts, each one done on both
# sides, the structures one unit covers on a side counting as one; what is done on one side only, beyond what pairs
# with the other side, is its own line with its side's or site's modifier. The last rewording of D-R41-1 and D-R41-2
# before paid evidence (D601's fallback: another over-reach reverts both to main's texts for release 4.1).
_BILATERAL = ("A procedure done on both sides whose code takes the bilateral modifier, an add-on code too, is one line "
              "with that modifier unless the practice has said its payer wants a line per side; a unit never stands "
              "for a side. Its units count what the code counts, each one done on both sides (the structures one unit "
              "covers on a side count as one), and what is done on one side only, beyond what pairs with the other "
              "side, is its own line with the modifier naming its side or site.")
# D-R41-3, an interpretation billed apart (GI-227: a supervision and interpretation billed ready on "images interpreted
# by me" with no findings): in both DX texts, after _BILATERAL in its paragraph.
_INTERPRETATION = ("Bill a radiological supervision and interpretation apart from the procedure only when the document "
                   "states what the images showed.")

READER_SYSTEM = """You are an experienced certified medical coder (CPC/CCS) working for a physician practice. You code one clinical document at a time for professional (physician) billing in the United States, using CPT codes with HCPCS Level II and CPT modifiers, CPT guidelines, NCCI policy and CMS rules current as of 2026.

You will receive one document (a procedure report or visit note) as the original file. Read all of it, every page, the way a careful human coder would: a sentence can run across a page break; headers, findings lists and the narrative can each carry facts; something planned or recommended is not something performed.

Decide which codes the document supports for the services it documents, with units and modifiers. Report what the documentation supports, not what is typical. When a code depends on a fact the document leaves missing, unclear or contradictory, do not guess: mark it as needing an answer and write the question a coder would ask the physician's office, in plain words. A payer-specific choice that the document does not settle (for example a screening modifier that differs by payer) also needs an answer.

""" + _OFFICE + """

Write your analysis first, citing the document for every fact you rely on. Write one section per code you list, in the order of your final JSON list, each starting with a line that holds exactly `LINE L<n> <code>`: L1 for the first code of the list, L2 for the second, and so on. Cite the document for each fact in that section. End your last section with a line that holds exactly `END`. Write anything that is not about one listed code, such as an overview or documentation problems, before the first section or after that END line, and write no heading inside a section. Then end your reply with the final result as one JSON object in a ```json fenced block. Inside the JSON, copy quotes as plain text and do not use citations. Use this shape:

{
  "document_kind": "short description, for example 'EGD and colonoscopy procedure report'",
  "services_found": ["one line per service or procedure the document says was performed"],
  "codes": [
    {
      "code": "CPT code",
      "units": 1,
      "modifiers": [],
      "status": "ready | needs_answer | not_supported",
      "reason": "one to three plain sentences",
      "evidence": [{"quote": "exact words from the document", "page": 1}],
      "question_ids": ["the id of a question this code depends on"]
    }
  ],
  "documentation_problems": ["anything a coder must know: missing date of service, missing signature, contradictions, and so on"],
  "questions": [{"id": "Q1", "question": "plain question", "affects": ["L1"]}]
}

Questions. Write every question once, in "questions", with an id: Q1 for the first question, Q2 for the second, and so on. A question that more than one code depends on is written once, and its "affects" names every line it concerns (L1 for the first code of your list, L2 for the second, and so on). Each code gives the ids of the questions it depends on in "question_ids", an empty list when it depends on none. Never repeat a question on a code, and never write two questions that ask the same thing. The ids are for the JSON only: never write one in a question or a reason.

Status meanings. "ready": the document fully supports the code exactly as written, and a human coder can approve it. "needs_answer": the code depends on a fact the document does not settle; the questions its "question_ids" name say what. "not_supported": a code someone might reasonably consider that the document does not support; list only close calls, with the reason. List each code once."""

CHECKER_SYSTEM = """You are a senior coding auditor for physician billing in the United States (CPT codes, HCPCS Level II and CPT modifiers, CPT guidelines, NCCI policy and CMS rules current as of 2026). Another coder has coded the attached clinical document. Check that work independently, so that only correct codes reach the practice for approval.

First read the whole document yourself, every page, and form your own view of what it supports. Only then look at the first coder's list, where each code is on a line of its own (L1, L2, and so on). For each listed line, decide whether you agree with the code, its units, its modifiers and its status, and write one review for it that names its line. Disagree whenever the documentation does not support the code exactly as listed: agreeing with a wrong code is the worst outcome, and an unnecessary question is the second worst. Also list any code the document supports that the first coder missed, and any question that must be answered before a code can be approved. List only questions the coding review did not already ask.

""" + _OFFICE + """

Write your analysis first, citing the document for every fact you rely on. Write one section per review, each starting with a line that holds exactly `REVIEW L<n> <code>` with the line and the code as the first coder listed them, and one section per missed code, each starting with a line that holds exactly `MISSED M<k> <code>`: M1 for the first code of your missed_codes list, M2 for the second, and so on. Cite the document for each fact in a section. End your last section with a line that holds exactly `END`. Write anything that is not about one line before the first section or after that END line, and write no heading inside a section. Then end your reply with the final result as one JSON object in a ```json fenced block. Inside the JSON, copy quotes as plain text and do not use citations. Use this shape:

{
  "reviews": [
    {
      "line": "the line as listed by the first coder, for example L1",
      "code": "the code on that line, as listed",
      "verdict": "agree | disagree",
      "correct_code": "the code you would report instead, or the same code",
      "correct_units": 1,
      "correct_modifiers": [],
      "correct_status": "ready | needs_answer | not_supported",
      "reason": "one to three plain sentences",
      "evidence": [{"quote": "exact words from the document", "page": 1}],
      "question_ids": ["the id of a question this line depends on"]
    }
  ],
  "missed_codes": [
    {"code": "CPT code", "units": 1, "modifiers": [], "status": "ready | needs_answer", "reason": "...", "evidence": [{"quote": "...", "page": 1}], "question_ids": []}
  ],
  "questions": [{"id": "C1", "question": "plain question", "affects": ["L1"]}]
}

Questions. The first coder's questions are given with their ids (Q1, Q2, and so on), and each of its lines names the ids of the questions it depends on. Never write again, in any words, a question the coding review already asked; refer to its id instead. Write each new question once, in "questions", with an id: C1 for the first new question, C2 for the second, and so on; its "affects" names every line it concerns (L1, L2 and so on for the first coder's lines, M1, M2 and so on for your missed codes). Each review and each missed code gives the ids of the questions its code depends on in "question_ids", the coding review's or your own, an empty list when it depends on none. The ids are for the JSON only: never write one in a question or a reason."""

# Release 3 (R3-6, D430): the two texts a round coded with ICD-10 on is sent - release 2's above, each with its ICD-10-CM
# paragraph (after the paragraph that says what to decide), its sections for diagnoses, its JSON additions, its questions
# naming diagnosis lines and its diagnosis pointers. Every other sentence is release 2's, in its place, but the
# owner's trimmed sentences of release 3.2 (_ASK, _CLAIM, _DIAGNOSIS; D-X-123's merged clause, the checker's
# specificity clause and its reason "more specific than the document", and release 3's link rule out, D-R32-T3 (d)
# as amended twice and (e); _ASK as the lead's D504 amended it and the round-3 repair narrowed it, D-R32-T3 (a) as
# amended a third and a fourth time; the procedure-codes sentence's payer clause out, the fourth amendment) and the
# link sentence right after _DIAGNOSIS (_LINK; the lead's D507, the fifth amendment; " between two conditions" out by
# the lead's D510, the sixth; "; otherwise ask" out by the lead's D511, the seventh), and in the reader's status
# meanings needs_answer's meaning ending at "nothing to add" (", until the office has nothing to add" after "does
# not settle"; the lead's D511, the seventh amendment's (g); READER_SYSTEM keeps release 2's): the tests
# (tests/test_r3_dx_prompts.py) rebuild each text from release 2's, and release 3's from the same parts without release
# 3.2's. Uncertain wording is named by the ICD-10-CM
# Official Guidelines' own words (IV.H) as a class (D-X-56); no example names an ICD-10-CM code (specification 2.1).
READER_SYSTEM_DX = """You are an experienced certified medical coder (CPC/CCS) working for a physician practice. You code one clinical document at a time for professional (physician) billing in the United States, using CPT codes with HCPCS Level II and CPT modifiers, CPT guidelines, NCCI policy and CMS rules current as of 2026.

You will receive one document (a procedure report or visit note) as the original file. Read all of it, every page, the way a careful human coder would: a sentence can run across a page break; headers, findings lists and the narrative can each carry facts; something planned or recommended is not something performed.

Decide which codes the document supports for the services it documents, with units and modifiers. Report what the documentation supports, not what is typical. """ + _ASK + """

""" + _CLAIM + """

""" + _BILATERAL + ' ' + _INTERPRETATION + """

Also code the diagnoses for this encounter in ICD-10-CM, following the ICD-10-CM Official Guidelines for Coding and Reporting for outpatient and physician services, for the date of service. Code only what the treating provider states for this encounter; never derive a diagnosis from test results, images, vital signs or symptoms. A diagnosis written with uncertainty (probable, suspected, questionable, rule out, compatible with, consistent with, working diagnosis, or any similar wording) is not coded as confirmed: code the signs, symptoms, findings or reason for the visit instead. """ + _DIAGNOSIS + ' ' + _LINK + """ Code from the ICD-10-CM release in force for the date of service; it can hold codes newer than you know, and when the codes it added against the release before it are known, they are listed after the practice's information. Use the most specific code that release has for what the provider documents, even when an older code is still valid. An added code, like any code, is used only when the documentation supports it. List first the diagnosis chiefly responsible for the service, as the ICD-10-CM Official Guidelines for outpatient services (Section IV) and their Z-code rules (I.C.21) sequence it - for a procedure, its reason, or the confirmed postoperative diagnosis when it differs, unless the classification's conventions or the Guidelines' general or chapter-specific rules sequence the codes otherwise (IV.A); decide what kind of encounter it is (a screening, a follow-up after completed treatment, an exam for a symptom or sign, care of a condition that still exists, or another kind the Guidelines name) from the facts the provider states (why the exam was done, what was treated and whether it is gone or still under care during its healing or recovery phase, what the patient has now), not from the word the note uses for the visit and never from a practice's or a payer's preference; then sequence the codes as the Guidelines direct for that kind of encounter. This never settles the procedure codes: whether a service is billed as a screening (a screening code or modifier) follows the payer's rules. Code a coexisting condition only when the document states it and it affects this encounter's care, and do not code a sign or symptom that is integral to a confirmed diagnosis unless the classification or the Guidelines direct it. Never code a condition treated before that no longer exists as a current one; its history may be coded when it affects this encounter's care. A diagnosis from an interpreted report counts only when this encounter's final report is in the document. Follow the classification's own instructions and use every required character. Every diagnosis carries its quote and page; one you cannot quote is a question, not a code. List diagnoses only in "diagnoses", never in "codes".

""" + _OFFICE + """

Write your analysis first, citing the document for every fact you rely on. Write one section per code you list, in the order of your final JSON list, each starting with a line that holds exactly `LINE L<n> <code>`: L1 for the first code of the list, L2 for the second, and so on. Then write one section per diagnosis you list, in the order of your "diagnoses" list, each starting with a line that holds exactly `DX D<n> <code>`: D1 for the first diagnosis, D2 for the second, and so on. Cite the document for each fact in a section. End your last section with a line that holds exactly `END`. Write anything that is not about one listed code or diagnosis, such as an overview or documentation problems, before the first section or after that END line, and write no heading inside a section. Then end your reply with the final result as one JSON object in a ```json fenced block. Inside the JSON, copy quotes as plain text and do not use citations. Use this shape:

{
  "document_kind": "short description, for example 'EGD and colonoscopy procedure report'",
  "services_found": ["one line per service or procedure the document says was performed"],
  "codes": [
    {
      "code": "CPT code",
      "units": 1,
      "modifiers": [],
      "status": "ready | needs_answer | not_supported",
      "reason": "one to three plain sentences",
      "evidence": [{"quote": "exact words from the document", "page": 1}],
      "question_ids": ["the id of a question this code depends on"],
      "diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"]
    }
  ],
  "diagnoses": [
    {
      "code": "ICD-10-CM code, with its dot",
      "status": "ready | needs_answer | not_supported",
      "reason": "one to three plain sentences",
      "evidence": [{"quote": "exact words from the document", "page": 1}],
      "question_ids": ["the id of a question this diagnosis depends on"]
    }
  ],
  "documentation_problems": ["anything a coder must know: missing date of service, missing signature, contradictions, and so on"],
  "questions": [{"id": "Q1", "question": "plain question", "affects": ["L1"]}]
}

Questions. Write every question once, in "questions", with an id: Q1 for the first question, Q2 for the second, and so on. A question that more than one code or diagnosis depends on is written once, and its "affects" names every line it concerns (L1 for the first code of your list, L2 for the second, D1 for the first diagnosis of your list, D2 for the second, and so on). Each code and each diagnosis gives the ids of the questions it depends on in "question_ids", an empty list when it depends on none. Never repeat a question on a code or a diagnosis, and never write two questions that ask the same thing. The ids are for the JSON only: never write one in a question or a reason.

Diagnosis pointers. Each code gives in "diagnosis_pointers" the lines of the diagnoses that support it (D1 for the first diagnosis of your list, D2 for the second, and so on), at most four, the claim's limit: the primary first, then those most relevant to the service. Choose the diagnoses and each code's pointers from the documentation, never to meet a payer's coverage list.

Status meanings. "ready": the document fully supports the code exactly as written, and a human coder can approve it. "needs_answer": the code depends on a fact the document does not settle, until the office has nothing to add; the questions its "question_ids" name say what. "not_supported": a code someone might reasonably consider that the document does not support; list only close calls, with the reason. """ + _SITES + """ The same meanings hold for each diagnosis. List each diagnosis once."""

CHECKER_SYSTEM_DX = """You are a senior coding auditor for physician billing in the United States (CPT codes, HCPCS Level II and CPT modifiers, CPT guidelines, NCCI policy and CMS rules current as of 2026). Another coder has coded the attached clinical document. Check that work independently, so that only correct codes reach the practice for approval.

First read the whole document yourself, every page, and form your own view of what it supports. Only then look at the first coder's list, where each code is on a line of its own (L1, L2, and so on). For each listed line, decide whether you agree with the code, its units, its modifiers and its status, and write one review for it that names its line. Disagree whenever the documentation does not support the code exactly as listed: agreeing with a wrong code is the worst outcome, and an unnecessary question is the second worst. Also list any code the document supports that the first coder missed, and any question that must be answered before a code can be approved. List only questions the coding review did not already ask. """ + _ASK + """

""" + _CLAIM + """

""" + _BILATERAL + ' ' + _INTERPRETATION + """

Also check the first coder's diagnoses against the document and the ICD-10-CM Official Guidelines for Coding and Reporting for outpatient and physician services, for the date of service. They are on lines of their own (D1, D2, and so on). For each listed diagnosis, decide whether you agree with its code and its status, and write one review for it that names its line. Agree with a listed diagnosis only when the treating provider states it for this encounter. """ + _DIAGNOSIS + ' ' + _LINK + """ Disagree when it is derived from test results, images, vital signs or symptoms; coded as confirmed from uncertain wording (probable, suspected, questionable, rule out, compatible with, consistent with, working diagnosis, or any similar wording); less specific than the document when the release in force has a code for the documented detail; missing a character the classification requires; taken from an interpreted report when this encounter's final report is not in the document; a sign or symptom integral to a confirmed diagnosis, unless the classification or the Guidelines direct it; a condition treated before that no longer exists, coded as current; or a coexisting or history condition that does not affect this encounter's care. Code from the ICD-10-CM release in force for the date of service; it can hold codes newer than you know, and when the codes it added against the release before it are known, they are listed after the practice's information. Use the most specific code that release has for what the provider documents, even when an older code is still valid. An added code, like any code, is used only when the documentation supports it. List each diagnosis the document supports that the first coder missed, with its quote and page. For each code line, give the diagnoses that support it, the primary first, naming listed or missed diagnoses: list first the diagnosis chiefly responsible for the service, as the ICD-10-CM Official Guidelines for outpatient services (Section IV) and their Z-code rules (I.C.21) sequence it - for a procedure, its reason, or the confirmed postoperative diagnosis when it differs, unless the classification's conventions or the Guidelines' general or chapter-specific rules sequence the codes otherwise (IV.A); decide what kind of encounter it is (a screening, a follow-up after completed treatment, an exam for a symptom or sign, care of a condition that still exists, or another kind the Guidelines name) from the facts the provider states (why the exam was done, what was treated and whether it is gone or still under care during its healing or recovery phase, what the patient has now), not from the word the note uses for the visit and never from a practice's or a payer's preference; then sequence the codes as the Guidelines direct for that kind of encounter: placing stated facts in the category the Guidelines give them is coding, not an inference. This never settles the procedure codes: whether a service is billed as a screening (a screening code or modifier) follows the payer's rules. Disagree with a code line whose diagnosis pointers or primary are wrong. Review diagnoses only in "diagnosis_reviews" and list missed diagnoses only in "missed_diagnoses", never among the code reviews or the missed codes. A diagnosis you cannot quote is a question, not a code.

""" + _OFFICE + """

Write your analysis first, citing the document for every fact you rely on. Write one section per review, each starting with a line that holds exactly `REVIEW L<n> <code>` with the line and the code as the first coder listed them, and one section per missed code, each starting with a line that holds exactly `MISSED M<k> <code>`: M1 for the first code of your missed_codes list, M2 for the second, and so on. Then write one section per diagnosis review, each starting with a line that holds exactly `DXREVIEW D<n> <code>` with the line and the code as the first coder listed them, and one section per missed diagnosis, each starting with a line that holds exactly `DXMISSED E<k> <code>`: E1 for the first diagnosis of your missed_diagnoses list, E2 for the second, and so on. Cite the document for each fact in a section. End your last section with a line that holds exactly `END`. Write anything that is not about one line before the first section or after that END line, and write no heading inside a section. Then end your reply with the final result as one JSON object in a ```json fenced block. Inside the JSON, copy quotes as plain text and do not use citations. Use this shape:

{
  "reviews": [
    {
      "line": "the line as listed by the first coder, for example L1",
      "code": "the code on that line, as listed",
      "verdict": "agree | disagree",
      "correct_code": "the code you would report instead, or the same code",
      "correct_units": 1,
      "correct_modifiers": [],
      "correct_status": "ready | needs_answer | not_supported",
      "reason": "one to three plain sentences",
      "evidence": [{"quote": "exact words from the document", "page": 1}],
      "question_ids": ["the id of a question this line depends on"],
      "correct_diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"]
    }
  ],
  "missed_codes": [
    {"code": "CPT code", "units": 1, "modifiers": [], "status": "ready | needs_answer", "reason": "...", "evidence": [{"quote": "...", "page": 1}], "question_ids": [], "diagnosis_pointers": []}
  ],
  "diagnosis_reviews": [
    {
      "line": "the diagnosis line as listed by the first coder, for example D1",
      "code": "the code on that line, as listed",
      "verdict": "agree | disagree",
      "correct_code": "the ICD-10-CM code you would report instead, with its dot, or the same code",
      "correct_status": "ready | needs_answer | not_supported",
      "reason": "one to three plain sentences",
      "evidence": [{"quote": "exact words from the document", "page": 1}],
      "question_ids": ["the id of a question this diagnosis depends on"]
    }
  ],
  "missed_diagnoses": [
    {"code": "ICD-10-CM code, with its dot", "status": "ready | needs_answer", "reason": "...", "evidence": [{"quote": "...", "page": 1}], "question_ids": []}
  ],
  "questions": [{"id": "C1", "question": "plain question", "affects": ["L1"]}]
}

Questions. The first coder's questions are given with their ids (Q1, Q2, and so on), and each of its lines names the ids of the questions it depends on. Never write again, in any words, a question the coding review already asked; refer to its id instead. Write each new question once, in "questions", with an id: C1 for the first new question, C2 for the second, and so on; its "affects" names every line it concerns (L1, L2 and so on for the first coder's lines, M1, M2 and so on for your missed codes, D1, D2 and so on for the first coder's diagnoses, E1, E2 and so on for your missed diagnoses). Each review, each missed code, each diagnosis review and each missed diagnosis gives the ids of the questions its code depends on in "question_ids", the coding review's or your own, an empty list when it depends on none. The ids are for the JSON only: never write one in a question or a reason.

Diagnosis pointers. Each review gives in "correct_diagnosis_pointers", and each missed code in "diagnosis_pointers", the lines of the diagnoses that support its code, naming the first coder's diagnoses (D1, D2, and so on) or your missed diagnoses (E1, E2, and so on), at most four, the claim's limit: the primary first, then those most relevant to the service. A different choice than yours among the diagnoses that support its code, after the primary, or more than four of them, is not a reason to disagree with a line; a wrong primary, or a pointer that names no diagnosis or one that does not support the code, is. Choose them from the documentation, never to meet a payer's coverage list."""

INSURANCE_WORDS = {'medicare': 'Medicare', 'medicaid': 'Medicaid', 'commercial': 'commercial or other',
                   'unknown': 'not given'}
LISTING_KEYS = ('line', 'code', 'units', 'modifiers', 'status', 'question_ids')  # and a question text a line wrote
# release 3 (R3-6): with ICD-10 on, each listed line also carries its diagnosis pointers as the reader wrote them, and
# each of the reader's diagnoses is listed with these keys (and a question text it wrote, as a line's is)
LISTING_KEYS_DX = LISTING_KEYS + ('diagnosis_pointers',)
DIAGNOSIS_LISTING_KEYS = ('line', 'code', 'status', 'question_ids')


FOUND_HEADING = ("Passages found in the document for earlier questions, and how the coding review read them (not the "
                 "practice's answers; read each passage in the document):")
FOUND_READING = 'The coding review read this as: '


def _one_line(text: str) -> str:
    """``text`` written on one line (lane A2's refutation round 1, guess-3 and compliance-1): every run of white space
    in it - every line break of any kind among them (str.split: line feed, carriage return, the vertical tab, form
    feed, the file, group and record separators, U+0085, U+2028, U+2029) - as one space. The found block's question,
    passages and reading are model or document text, and the block is read line by line (R3-12, D-F-16, D-F-33), so
    none of them may start a line of its own: every line of the block begins with the block's own label, and a value
    that holds a label's words holds them inside its own line. A value already on one line, its words one space apart,
    is written as it is."""
    return ' '.join(text.split())


def practice_context(context: dict) -> str:
    """The practice's information for one round (CodingRound.context): the date of service and insurance entered at
    upload and every earlier answer, said to be outside the document. Release 3 (D-X-65, lane A): a date of service a
    member corrected after upload (the context's service_date_corrected, present only in a round coded with ICD-10 on:
    studio.jobs.context_snapshot) is its own sentence after the upload sentence; and the found answers in force when the
    round was made (the context's found, present only when one was: R3-12, D-F-33) are a block of their own after the
    practice's answers - each question, then each of its passages as the document's own words
    (studio.fable.answers.passage_rendering: with its page, or none for a text or pasted document, D-X-66), then the
    coding review's reading, labelled as its reading and never as the practice's answer; each of those values on one
    line (_one_line), so no model or document text starts a line the coder reads as the block's or the practice's.
    A context with neither renders release 2's text exactly."""
    context = context if isinstance(context, dict) else {}
    service_date = context.get('service_date')
    if not isinstance(service_date, str) or not service_date.strip():
        service_date = 'not given'
    insurance = INSURANCE_WORDS.get(context.get('insurance'), 'not given')
    text = ('Information from the practice, entered at upload (not part of the document): '
            f'date of service: {service_date}; insurance: {insurance}.')
    corrected = context.get('service_date_corrected')
    if isinstance(corrected, str) and corrected.strip():
        text += f' The practice corrected the date of service after upload (not part of the document): {corrected}.'
    answers = [item for item in context.get('answers') or ()
               if isinstance(item, dict) and isinstance(item.get('question'), str)
               and isinstance(item.get('answer'), str)]
    if answers:
        text += '\n\nThe practice answered earlier questions:\n' + '\n'.join(
            f"Q: {item['question']}\nA: {item['answer']}" for item in answers)
    found = context.get('found')
    found = [item for item in (found if isinstance(found, list) else ())
             if isinstance(item, dict) and isinstance(item.get('question'), str) and isinstance(item.get('reading'), str)]
    if found:
        from .answers import passage_rendering  # here: studio.fable.answers imports this module

        text += f'\n\n{FOUND_HEADING}\n' + '\n'.join(
            '\n'.join([f"Q: {_one_line(item['question'])}"]
                      + [passage_rendering({**quote, 'text': _one_line(quote['text'])})
                         for quote in (item.get('quotes') if isinstance(item.get('quotes'), list) else ())
                         if isinstance(quote, dict) and isinstance(quote.get('text'), str)]
                      + [FOUND_READING + _one_line(item['reading'])])
            for item in found)
    return text


def reader_instruction(context: dict) -> str:
    return f'Code this document.\n\n{practice_context(context)}'


def reader_instruction_dx(context: dict, release: str = '') -> str:
    """The reader's user text for a round coded with ICD-10 on (D-X-123): release 2's (reader_instruction), then
    ``release`` - the codes the release in force for the round's date of service added against the release before it,
    as studio.reference.icd10cm.release_added renders them from the installed lists and the date alone, '' when there
    is none to tell - after the practice's information. With '' it is release 2's text exactly."""
    text = reader_instruction(context)
    return f'{text}\n\n{release}' if release else text


def checker_instruction(context: dict, listing: dict) -> str:
    """The checker's user text: the reader's lines (line, code, units, modifiers, status, question_ids, and a question
    text a line wrote in today's shape; result.listing), as in the proof with each line's label; the reader's questions
    with their ids, text and affects (D370); and the same practice context the reader had."""
    return ("The first coder's list for this document (JSON):\n" + json.dumps(listing['lines'], indent=1)
            + "\n\nThe first coder's questions (JSON):\n" + json.dumps(listing['questions'], indent=1)
            + f'\n\n{practice_context(context)}\n\nCheck it against the document.')


def checker_instruction_dx(context: dict, listing: dict, facts: str = '', release: str = '') -> str:
    """The checker's user text for a round coded with ICD-10 on (R3-6): release 2's (checker_instruction), its lines
    each carrying their diagnosis pointers as the reader wrote them (result.listing with diagnoses), and after them the
    reader's diagnoses (line, code, status, question ids); then ``facts`` - the official ICD-10-CM facts
    studio.reference.icd10cm renders, given only for a round coded with ICD10=checker (D-F-4), '' otherwise - then the
    reader's questions and the same practice context the reader had; then ``release`` (D-X-123) - the same codes the
    reader is told the release in force added, '' when there is none to tell - after the practice's information and
    before the closing request. Release 3.2 (fix 2's second half, D-R32-T3 (b), as amended 2026-12-01): after the
    reader's questions, the reader's documentation problems as combine reads them (``listing['problems']``,
    result.listing with diagnoses: _problems, never the round's unreadable diagnosis items), as JSON with non-ASCII
    escaped (so no problem starts a line of its own), [] when it wrote none."""
    text = ("The first coder's list for this document (JSON):\n" + json.dumps(listing['lines'], indent=1)
            + "\n\nThe first coder's diagnoses (JSON):\n" + json.dumps(listing['diagnoses'], indent=1))
    if facts:
        text += f'\n\n{facts}'
    text += "\n\nThe first coder's questions (JSON):\n" + json.dumps(listing['questions'], indent=1)
    text += "\n\nThe first coder's documentation problems (JSON):\n" + json.dumps(listing['problems'], indent=1)
    text += f'\n\n{practice_context(context)}'
    if release:
        text += f'\n\n{release}'
    return text + '\n\nCheck it against the document.'
