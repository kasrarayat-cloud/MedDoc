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
nothing to add (D511's lesson, above). D-R41-1 (a line per site, in place of the reader's "List each code once.")
and D-R41-2 (a procedure done on both sides: one line with the bilateral modifier) were REVERTED for release 4.1 by the
lead's D604 - D601's pre-decided fallback, after four rounds of refutation each found an over-reach in their wording
(OVR-1, OVR-2, SENT-1, R2C-1, and different structures one on each side read as one bilateral unit) - so the DX texts
are main's (3d74dea8) but for D-R41-3, and the two return only with paid evidence of the live model's behaviour on
those shapes. D-R41-3 (_INTERPRETATION): a paragraph of its own in both DX texts, after the claim paragraph and before
the ICD-10-CM one - a radiological supervision and interpretation is billed apart from the procedure
only when the document states what the images showed. No code reads any of them: the coder is unchanged otherwise
(D358). And the ICD-10 follow-up (the lead's D569, on the owner's D568: Fable decides, code only retrieves official
data): the checker of a round coded with ICD10=checker is given the Official Guidelines' sections and the Tabular
List's notes on each listed code the release's list holds (studio.reference.icd10cm_official, studio.jobs.
_with_official); the texts are unchanged for it. The reader's "index_entry" - the Alphabetic Index entry a diagnosis
was coded from, for an Index lookup - was asked for and taken out again: the lookup is deferred from release 4.1 (the
lead's D592, after the mandatory refutation), so READER_SYSTEM_DX's JSON is the classes' text again.

Ruling R1 (the owner's D960; the anesthesia build's S2, its plan's sections 4 and 5): READER_SYSTEM_ANES and
CHECKER_SYSTEM_ANES, the texts a round marked 'anesthesia@1' is sent in place of the DX pair (studio.jobs: the round's
own mark, on every path that codes a round), each the matching DX text rebuilt at import by checked
replacement (anchored: every anchor found exactly once, or the import fails) - the plan's A1-A8 in its words and, for
the checker, A1-A8 as checks and its base-units sentence; and the output contract their JSON shapes give (each reader
code and missed code carries an "anesthesia" block, each review a "correct_anesthesia"), read by studio.fable.result.
The DX texts and every constant they read are unchanged, so every other round's requests stay byte-identical. The
section at the end of this module says what each text replaces and where each new paragraph stands. S2's clinical
refutation amended both texts before any paid read was sent, so they stay 'anesthesia@1' (the lead's decisions, D1055
among them): A1 scoped to the anesthesia code and its details, its provider the role of the clinician a line is for, as
the record names them; the reader's needs_answer meaning carrying A5's exception, said once; one sentence listing each
code once with the two-provider exception, which A5 no longer repeats; the checker disputing a pricing modifier that
rests on direction facts the office has not answered, never a role the record names; minutes a number in both shapes;
and no example in the reader's document_kind. S2's second clinical refutation amended them again, still before any paid
read, so they stay 'anesthesia@1' (the lead's Clarification 2, D1055 and D1056), each change by checked replacement of
S2's words: any trainee's part joins A5's facts the office answers, in both texts, and no provider value is a
trainee's; A1 and the checker's agree sentence say that the anesthesia code is chosen from the procedure done and where,
which the note of the procedure sent with the record may show, while the anesthetic, its times and the role of the
clinician come only from the anesthesia record; and A8, in both texts, says minutes are a whole number on a line paid by
anesthesia time and null on any other line, the shapes keeping their number. S2's third clinical re-attack amended
them once more (R3-CLIN-1, the lead's D1057), by checked replacement of the second repair's words: the facts the office
answers are one named set, the direction facts, named in full once in each text, in A5, and every other sentence that
refers to them - the reader's needs_answer meaning, the checker's pricing-modifier check - refers to that whole set by
its name, so no sentence lists a subset and each of the four gets the same order. They stay 'anesthesia@1' by the
lead's decision (D1057): pair A is paid on b3625ffa's texts, and the lead records which revision each paid read used.
S2's fourth repair amended them again, by checked replacement of the third repair's words: A8's last sentence, in both
texts, names the section markers' words exactly as the texts' marker formats write them - the seven, read from the
marker constants and written out in no string of this module (release 4.7's section-word rule) - and says that no
analysis line, bullet, label or heading may begin with one in any letter case, even after a dash, a number, a bullet or
emphasis, unless the line is that marker itself (D1060: pair A's c1t answered round, whose checker began a bullet with
"Line", which the section reader reads as a marker-like line that is no marker, so every diagnosis of that round went to
a person - the reader is unchanged); and A3's example of another event leaves the reader's text (R4-CLIN-4; the
checker's matching check names none). They stay 'anesthesia@1' by the lead's decision: the version is fixed at the first
install, and no anesthesia@1 round persists anywhere.
S2's fifth repair amended A8's last sentence once more, in both texts, by checked replacement of the fourth
repair's words (R5-CLIN-2; the lead's D1072, the rulings' Clarification 4): it also names the shared section
reader's other marker-like leads - a longer word that begins with a section marker's word and is followed by a
line label, and "Diagnosis" followed by a line label or a number - and says none may begin a line even after a
list letter or any other mark (the fifth re-attack: each such line, inserted into pair A's c1t round 1, left its
diagnosis sections unread - the reader is unchanged). No example is given, and they stay 'anesthesia@1' until
the first install.
S2's sixth repair replaced that sentence, in both texts, by one checked replacement of the fifth repair's words
(R6-CLIN-1 and R6-CLIN-2; the lead's D1088, the rulings' Clarification 5 - a principle, not a list of forms, the
owner's D324): each re-attack had found another lead the shared section reader takes for a marker, and each named
form left the next one open. It now says that every analysis line is a full sentence that begins with an ordinary
word, never a heading or a label (a word or an abbreviation followed by a colon, a period or a bracket), and that
no line begins with a section marker's word, named as before, or with "Diagnosis", in any letter case and after
any mark, unless the line is that marker itself. It lists no lead form and gives no example; the reader is
unchanged, and a line it still takes for a marker keeps failing closed (the round's diagnoses go to a person).
They stay 'anesthesia@1' until the first install.
S2's seventh repair gave that sentence back the fifth repair's longer-word clause, in both texts, by one
checked replacement of the sixth repair's words (R7-CLIN-1; the lead's D1093, the rulings' Clarification 6):
the sixth repair's sentence had dropped it, and a full sentence beginning with a longer word that begins with a
section marker's word is still taken for a marker by the shared section reader (the seventh re-attack: each
such line, inserted into pair A's c1t round 1, left its diagnosis sections unread). It now says that no line
begins with a section marker's word, named as before, with a longer word that begins with one, or with
"Diagnosis", in any letter case and after any mark, unless the line is that marker itself. It lists no lead
form and gives no example, and the reader is unchanged. The text chase ends there (Clarification 6): a line the
reader still takes for a marker that the texts do not plainly forbid keeps failing closed (the round's
diagnoses go to a person), a known limit measured on the paid pair B. They stay 'anesthesia@1' until the
first install.
S2's eighth repair made that sentence speak of analysis lines only, in both texts, by one checked replacement
of the seventh repair's words (the lead's D1096, the rulings' Clarification 7): read literally, its "no line
begins with a section marker's word, with a longer word that begins with one, or with "Diagnosis"" also
covered the final JSON's own keys - "missed_codes", "missed_diagnoses", the diagnosis keys -, and a model
renaming a key to obey it would silently drop what that key carries (the eighth re-attack). It now says "no
analysis line begins"; nothing else in the sentence or in either text moves, and the JSON's form is unchanged.
They stay 'anesthesia@1' until the first install.
S8's repair (the lead's D1176 (6), the rulings' Clarification 11) states neuraxial labor analgesia's time, once
in each text, by one checked replacement of the eighth repair's words in each: S7's paid pair G failed on a labor
epidural whose coder summed the anesthesiologist's four face-to-face visits where the record documents the labor
analgesia care from its start to its end - A3's rule for every other anesthetic read on a labor record. After A3's
rule in the reader, and after the time check's in the checker - one constant both read -, each text now says that
for neuraxial labor analgesia the anesthesia time is the continuous labor analgesia care the record documents, from
its start to its end, never only the face-to-face visits within it, whose minutes the line's reason gives too, and
that no payer's cap is applied to it: payer time methods and caps are payer rules, for later (R3 (b), (f)). A3's
rule for every other anesthetic - the sum of the continuous segments, a gap not counted - is unchanged. It names no
payer, cap, number, modifier, code or example. They stay 'anesthesia@1' until the first install (Clarification 4).

The section-word sentence (2026-12-19; the lead's D1129, after the anesthesia texts' D1060): the shared section
reader (studio.fable.result, D-X-83 - fail-closed, and unchanged) reads a line of an answer that begins with a
section marker's word, in any letter case and after any mark, as marker-like, and one that is no marker of the
answer's own sends every diagnosis of the round to a person (SECTIONS_UNREAD): eyes pair E1's checker wrote
"- **Diagnosis:** D1 is the reason for the surgery ...", as anesthesia pair A's had written "- **Line role and
form:** ...". Neither DX text named those words. Both now say, in one sentence right after the one that forbids a
heading inside a section (_MARKER_WORDS_SENTENCE), that before the final JSON no line, bullet, label or heading
begins with a section marker's word - the seven, read from the marker constants in the order the texts introduce
them, the constants result._SECTION_WORDS is built from -, with a longer word that begins with one of them, or with
"Diagnosis" (the reader's DX written out: result._SECTION_LIKE's last branch), in any letter case, even after a
dash, a number, a list letter, a bullet, emphasis or any other mark, unless the line is that marker itself.
"Before the final JSON" keeps the JSON's own keys ("missed_codes", "diagnoses", "diagnosis_reviews" and the like)
out of its reach (the anesthesia texts' D1096). Release 2's texts hold none of it (D-X-41: a round coded with ICD-10
off is never read by the fail-closed reader). The reader is as strict as it was, so a line the sentence does not
forbid that the reader still takes for a marker keeps failing closed - a person reviews that round's diagnoses.
tests/test_section_words.py holds the named words to the reader's own.

The merge of main's release 4.7 into the anesthesia build (2026-12-20; the lead's D1180, on D1153's CLIN-2): each
anesthesia text is built on its DX text, so each would carry the section-word sentence too, beside its own principle
(A8's last sentence, the rulings' Clarifications 5 to 7) - the rule stated twice, in two forms. The branch merged
second decides it: the anesthesia texts keep their own principle and leave the general sentence out, deliberately, by
one checked replacement each, applied first (_GENERAL_SECTION_WORDS, anchored: found exactly once in its DX text at
import, or the import fails). So READER_SYSTEM_ANES and CHECKER_SYSTEM_ANES are byte for byte the texts S8's repair
left - still 'anesthesia@1' (Clarification 4) - and their request pins do not move, while both DX texts carry the
sentence as release 4.7 ships them.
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
# class, not the document" and his D497: a few short plain principles, no list of codes, rules or cases). D-R41-1 (a
# line per site) and D-R41-2 (a procedure on both sides) are REVERTED for release 4.1 (the lead's D604, D601's
# pre-decided fallback: four rounds of refutation each found an over-reach in their wording): the DX texts are main's
# but for D-R41-3, and the two return only with a paid probe of the live model's behaviour on the shapes those rounds
# found, then a sentence written against that evidence. D-R41-3 is one module constant, as release 3.2's are, read by
# the DX texts only - release 2's READER_SYSTEM and CHECKER_SYSTEM stay byte for byte (D-X-41) - and asks nothing
# itself: a fact the note leaves missing is asked about through _ASK, released once the office has nothing to add
# (D511's lesson: a sentence's own "otherwise ask" gave two opposite orders after "nothing to add").
# D-R41-3, an interpretation billed apart (GI-227: a supervision and interpretation billed ready on "images interpreted
# by me" with no findings): in both DX texts, a paragraph of its own after the claim paragraph and before the ICD-10-CM
# one (it shared that paragraph with D-R41-2's sentence until D604 reverted it).
_INTERPRETATION = ("Bill a radiological supervision and interpretation apart from the procedure only when the document "
                   "states what the images showed.")

# The section-word sentence (2026-12-19; the lead's D1129 after D1060; the module docstring): one sentence in both
# DX texts, right after the one that forbids a heading inside a section, and in neither of release 2's (D-X-41). It
# names the words the shared section reader (studio.fable.result, D-X-83, fail-closed and unchanged) takes for a
# section marker's at the start of a line: the seven marker words, read from the marker constants above (the
# constants result._SECTION_WORDS is built from) in the order the texts introduce them, and "Diagnosis", the
# reader's DX written out (result._SECTION_LIKE's last branch) - tests/test_section_words.py proves it names exactly
# the reader's words. "Before the final JSON": the JSON's own keys ("missed_codes", "diagnoses" ...) are outside
# its reach (the anesthesia texts' D1096). It asks nothing and names no code.
_MARKER_WORDS = (READER_MARK, DX_MARK, CHECKER_MARK, MISSED_MARK, DX_REVIEW_MARK, DX_MISSED_MARK, END_MARK)
_MARKER_DIAGNOSIS = 'Diagnosis'
_MARKER_WORDS_SENTENCE = ("Before the final JSON, no line, bullet, label or heading may begin with a section "
                          "marker's word - " + ', '.join(_MARKER_WORDS[:-1]) + f' or {_MARKER_WORDS[-1]} -, with a '
                          f'longer word that begins with one of them, or with "{_MARKER_DIAGNOSIS}", in any letter '
                          'case, even after a dash, a number, a list letter, a bullet, emphasis or any other mark, '
                          'unless the line is that marker itself.')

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

""" + _INTERPRETATION + """

Also code the diagnoses for this encounter in ICD-10-CM, following the ICD-10-CM Official Guidelines for Coding and Reporting for outpatient and physician services, for the date of service. Code only what the treating provider states for this encounter; never derive a diagnosis from test results, images, vital signs or symptoms. A diagnosis written with uncertainty (probable, suspected, questionable, rule out, compatible with, consistent with, working diagnosis, or any similar wording) is not coded as confirmed: code the signs, symptoms, findings or reason for the visit instead. """ + _DIAGNOSIS + ' ' + _LINK + """ Code from the ICD-10-CM release in force for the date of service; it can hold codes newer than you know, and when the codes it added against the release before it are known, they are listed after the practice's information. Use the most specific code that release has for what the provider documents, even when an older code is still valid. An added code, like any code, is used only when the documentation supports it. List first the diagnosis chiefly responsible for the service, as the ICD-10-CM Official Guidelines for outpatient services (Section IV) and their Z-code rules (I.C.21) sequence it - for a procedure, its reason, or the confirmed postoperative diagnosis when it differs, unless the classification's conventions or the Guidelines' general or chapter-specific rules sequence the codes otherwise (IV.A); decide what kind of encounter it is (a screening, a follow-up after completed treatment, an exam for a symptom or sign, care of a condition that still exists, or another kind the Guidelines name) from the facts the provider states (why the exam was done, what was treated and whether it is gone or still under care during its healing or recovery phase, what the patient has now), not from the word the note uses for the visit and never from a practice's or a payer's preference; then sequence the codes as the Guidelines direct for that kind of encounter. This never settles the procedure codes: whether a service is billed as a screening (a screening code or modifier) follows the payer's rules. Code a coexisting condition only when the document states it and it affects this encounter's care, and do not code a sign or symptom that is integral to a confirmed diagnosis unless the classification or the Guidelines direct it. Never code a condition treated before that no longer exists as a current one; its history may be coded when it affects this encounter's care. A diagnosis from an interpreted report counts only when this encounter's final report is in the document. Follow the classification's own instructions and use every required character. Every diagnosis carries its quote and page; one you cannot quote is a question, not a code. List diagnoses only in "diagnoses", never in "codes".

""" + _OFFICE + """

Write your analysis first, citing the document for every fact you rely on. Write one section per code you list, in the order of your final JSON list, each starting with a line that holds exactly `LINE L<n> <code>`: L1 for the first code of the list, L2 for the second, and so on. Then write one section per diagnosis you list, in the order of your "diagnoses" list, each starting with a line that holds exactly `DX D<n> <code>`: D1 for the first diagnosis, D2 for the second, and so on. Cite the document for each fact in a section. End your last section with a line that holds exactly `END`. Write anything that is not about one listed code or diagnosis, such as an overview or documentation problems, before the first section or after that END line, and write no heading inside a section. """ + _MARKER_WORDS_SENTENCE + """ Then end your reply with the final result as one JSON object in a ```json fenced block. Inside the JSON, copy quotes as plain text and do not use citations. Use this shape:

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

Status meanings. "ready": the document fully supports the code exactly as written, and a human coder can approve it. "needs_answer": the code depends on a fact the document does not settle, until the office has nothing to add; the questions its "question_ids" name say what. "not_supported": a code someone might reasonably consider that the document does not support; list only close calls, with the reason. List each code once. The same meanings hold for each diagnosis. List each diagnosis once."""

CHECKER_SYSTEM_DX = """You are a senior coding auditor for physician billing in the United States (CPT codes, HCPCS Level II and CPT modifiers, CPT guidelines, NCCI policy and CMS rules current as of 2026). Another coder has coded the attached clinical document. Check that work independently, so that only correct codes reach the practice for approval.

First read the whole document yourself, every page, and form your own view of what it supports. Only then look at the first coder's list, where each code is on a line of its own (L1, L2, and so on). For each listed line, decide whether you agree with the code, its units, its modifiers and its status, and write one review for it that names its line. Disagree whenever the documentation does not support the code exactly as listed: agreeing with a wrong code is the worst outcome, and an unnecessary question is the second worst. Also list any code the document supports that the first coder missed, and any question that must be answered before a code can be approved. List only questions the coding review did not already ask. """ + _ASK + """

""" + _CLAIM + """

""" + _INTERPRETATION + """

Also check the first coder's diagnoses against the document and the ICD-10-CM Official Guidelines for Coding and Reporting for outpatient and physician services, for the date of service. They are on lines of their own (D1, D2, and so on). For each listed diagnosis, decide whether you agree with its code and its status, and write one review for it that names its line. Agree with a listed diagnosis only when the treating provider states it for this encounter. """ + _DIAGNOSIS + ' ' + _LINK + """ Disagree when it is derived from test results, images, vital signs or symptoms; coded as confirmed from uncertain wording (probable, suspected, questionable, rule out, compatible with, consistent with, working diagnosis, or any similar wording); less specific than the document when the release in force has a code for the documented detail; missing a character the classification requires; taken from an interpreted report when this encounter's final report is not in the document; a sign or symptom integral to a confirmed diagnosis, unless the classification or the Guidelines direct it; a condition treated before that no longer exists, coded as current; or a coexisting or history condition that does not affect this encounter's care. Code from the ICD-10-CM release in force for the date of service; it can hold codes newer than you know, and when the codes it added against the release before it are known, they are listed after the practice's information. Use the most specific code that release has for what the provider documents, even when an older code is still valid. An added code, like any code, is used only when the documentation supports it. List each diagnosis the document supports that the first coder missed, with its quote and page. For each code line, give the diagnoses that support it, the primary first, naming listed or missed diagnoses: list first the diagnosis chiefly responsible for the service, as the ICD-10-CM Official Guidelines for outpatient services (Section IV) and their Z-code rules (I.C.21) sequence it - for a procedure, its reason, or the confirmed postoperative diagnosis when it differs, unless the classification's conventions or the Guidelines' general or chapter-specific rules sequence the codes otherwise (IV.A); decide what kind of encounter it is (a screening, a follow-up after completed treatment, an exam for a symptom or sign, care of a condition that still exists, or another kind the Guidelines name) from the facts the provider states (why the exam was done, what was treated and whether it is gone or still under care during its healing or recovery phase, what the patient has now), not from the word the note uses for the visit and never from a practice's or a payer's preference; then sequence the codes as the Guidelines direct for that kind of encounter: placing stated facts in the category the Guidelines give them is coding, not an inference. This never settles the procedure codes: whether a service is billed as a screening (a screening code or modifier) follows the payer's rules. Disagree with a code line whose diagnosis pointers or primary are wrong. Review diagnoses only in "diagnosis_reviews" and list missed diagnoses only in "missed_diagnoses", never among the code reviews or the missed codes. A diagnosis you cannot quote is a question, not a code.

""" + _OFFICE + """

Write your analysis first, citing the document for every fact you rely on. Write one section per review, each starting with a line that holds exactly `REVIEW L<n> <code>` with the line and the code as the first coder listed them, and one section per missed code, each starting with a line that holds exactly `MISSED M<k> <code>`: M1 for the first code of your missed_codes list, M2 for the second, and so on. Then write one section per diagnosis review, each starting with a line that holds exactly `DXREVIEW D<n> <code>` with the line and the code as the first coder listed them, and one section per missed diagnosis, each starting with a line that holds exactly `DXMISSED E<k> <code>`: E1 for the first diagnosis of your missed_diagnoses list, E2 for the second, and so on. Cite the document for each fact in a section. End your last section with a line that holds exactly `END`. Write anything that is not about one line before the first section or after that END line, and write no heading inside a section. """ + _MARKER_WORDS_SENTENCE + """ Then end your reply with the final result as one JSON object in a ```json fenced block. Inside the JSON, copy quotes as plain text and do not use citations. Use this shape:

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


# --- the anesthesia texts (ruling R1, the owner's D960; the anesthesia build plan, sections 4 and 5) --------------------
# A round made in an anesthesia workspace with ICD-10 on ('anesthesia@1', studio.jobs.round_anesthesia) is sent these two
# texts in place of the DX pair. Each is the matching DX text rebuilt by checked replacement (anchored): every anchor is
# found exactly once, at import - a DX text that loses or repeats one fails the import, never an anesthesia text that
# silently kept a DX sentence - and every DX sentence the plan does not name is kept, in its place. The DX texts and every
# constant they read (_ASK, _CLAIM, _OFFICE, _DIAGNOSIS, _LINK, _INTERPRETATION) are untouched, so every other round's
# requests stay byte-identical (tests/test_request_identity.py). The shared sentences the plan names are replaced, never
# added to: the reader's "(a procedure report or visit note)" sentence by A1; _ASK's release sentence by A5, which
# carries its own exception, so there are never two opposite orders; _CLAIM by A7; and the reader's "List each code
# once." by one sentence that also carries the exception for two anesthesia providers who each bill the anesthetic (the
# lead's decision on S2's own deviation: no rule said twice, so A5 no longer says it). A2, A3, A4 and A6 are a paragraph
# of their own after the interpretation paragraph, before the ICD-10-CM one (the DX texts' place for a new paragraph),
# and A8 one after the JSON shape. A1-A8 are the plan's words, character for character, but A1 and A5 as S2's clinical
# refutation amended them; the checker's are A1-A8 rewritten as checks - A5's and A7's reach it as the shared constants
# reach CHECKER_SYSTEM_DX, with A5's direction facts also a check - and the plan's base-units sentence, word for word:
# the CMS facts may give base units (the build's S4), and the text is final now, so they need no anesthesia@2.
# S2's clinical refutation (the lead's decisions; made before any paid read was sent, so the texts stay 'anesthesia@1'):
# - S2-CLIN-2: the reader's needs_answer status meaning carries A5's exception - for the direction facts a line needs an
#   answer until the office answers them - so the reader's A5 ends at its question and the order is said once; by
#   checked replacement in the reader alone (READER_SYSTEM_DX's meaning, and the checker, which has none, as they were);
# - S2-CLIN-3 (the lead's D1055): a block's provider is the role of the clinician the line is for, as the record names
#   them; who personally performed, directed or supervised, and the concurrency, are the office's answers, never read
#   from the record - so A1, the shape's provider and the checker's agree and disagree sentences say so, and the checker
#   disputes a pricing modifier resting on direction facts the office has not answered, never a role the record names;
#   the assistant's value is written out ('anesthesiologist_assistant'), so no value reads like a modifier's letters;
# - S2-CLIN-4: both shapes write minutes as a number, unquoted, as the DX shape writes its numbers (the parser reads a
#   JSON integer or ASCII digits, studio.fable.result.anesthesia_block);
# - S2-CLIN-5: A1 is scoped to the anesthesia code and its details; the diagnosis rules stay as they are;
# - the reader's document_kind gives no example (the DX shape's stays in READER_SYSTEM_DX).
# No sentence here names a modifier, a code or an example (house style, as release 4.1's), but A3's own "such as", which
# the plan gives - and which S2's fourth repair takes out of the text the reader is sent (R4-CLIN-4, below); the
# section-word sentence names the section markers' words, the texts' own markers, one of which (DX) has a modifier's
# shape and is none. Fable decides every code: nothing here is a code list, a rule table or a routing by code (D358, D568;
# tests/test_no_rule_engine.py), and a change to either text once a paid read has been sent makes 'anesthesia@2'
# (ruling R1).

# The output contract (the plan's section 5): the block each reader code and each missed code carries under
# ANESTHESIA_BLOCK, and each review under CORRECT_ANESTHESIA, its fields in this order, each taking the values given here
# (the texts' JSON shapes are built from them, and studio.fable.result.anesthesia_block reads the block against them).
# No output schema is sent: citations cannot be combined with structured outputs, so result.py does the checking.
# ANESTHESIA_BLOCK is the JSON field's name, which the plan gives the same word as the category's slug: it is never
# compared with a slug, and the category is read by studio.features.anesthesia_for alone (tests/test_features.py).
ANESTHESIA_BLOCK = 'anesthesia'
CORRECT_ANESTHESIA = 'correct_anesthesia'
ANESTHESIA_FIELDS = ('kind', 'provider', 'add_on_to', 'date', 'segments', 'minutes', 'physical_status', 'mode',
                     'procedure')
ANESTHESIA_KINDS = ('time', 'no_time', 'qualifying', 'separate')
# the role of the clinician a line is for, as the record names them (S2-CLIN-3, the lead's D1055): never who personally
# performed, directed or supervised, which is the office's answer (ruling R3 (e)); the assistant's value written out.
# S2's second clinical refutation, R2-CLIN-3 (the lead's Clarification 2): no line is ever for a trainee, so 'resident'
# and 'student' are no values - a trainee's part is the office's answer (A5) - and a block naming either does not read
ANESTHESIA_PROVIDERS = ('anesthesiologist', 'crna', 'anesthesiologist_assistant', 'not_documented')
ANESTHETIC_MODES = ('general', 'spinal', 'epidural', 'peripheral_block', 'mac', 'other', 'not_documented')
# an anesthesia round's listing: each line also carries its block as the reader wrote it (the plan's section 5: the
# checker's listing gains the block)
LISTING_KEYS_ANES = LISTING_KEYS_DX + (ANESTHESIA_BLOCK,)
# the block as both texts' shapes give it: the provider described as that role (S2-CLIN-3), and minutes a number written
# unquoted, as the DX shape writes its numbers (S2-CLIN-4)
_PROVIDER_ROLE = 'the role of the clinician this line is for, as the record names them'
_ANESTHESIA_SHAPE = ('{"kind": "' + ' | '.join(ANESTHESIA_KINDS) + '", "provider": "' + _PROVIDER_ROLE + ': '
                     + ' | '.join(ANESTHESIA_PROVIDERS) + '", "add_on_to": "L<n> or null", "date": "YYYY-MM-DD or null", '
                     '"segments": [{"start": "HH:MM", "stop": "HH:MM"}], "minutes": 1, "physical_status": "as written, or '
                     'null", "mode": "' + ' | '.join(ANESTHETIC_MODES) + '", "procedure": {"quote": "exact words from the '
                     'document", "page": 1}}')

# A1-A8 and the base-units sentence, the plan's words character for character (BUILD-PLAN-v1.md, section 4) - but A1
# and A5 as S2's clinical refutation amended them, by the lead's decisions: A1's second sentence scoped to the anesthesia
# code and its details (S2-CLIN-5), its provider the role of the clinician the line is for, as the record names them
# (S2-CLIN-3, D1055); A5 without its last sentence, which the reader's once sentence carries (no rule said twice)
_A1 = ("You will receive one document as the original file: an anesthesia record, sometimes with the note of the "
       "procedure it was for. Take the anesthesia code and its details only from the anesthesia record: the "
       "anesthetic, its times and the role of the clinician each line is for, as the record names them. A procedure "
       "note alone, or a record of sedation given by the doctor doing the procedure, is not one: list no anesthesia "
       "code from it, and say in documentation_problems what is missing.")
_A2 = ("Choose the anesthesia code from the procedure done and where, by the code descriptors: the specific code first, a "
       "body region's not-otherwise-specified code before the general unlisted one. One anesthetic gets one anesthesia "
       "code, and an add-on only with its primary. When several procedures shared one anesthetic, list every code you "
       "considered: the one the rules choose as the line, each other as not_supported, naming its procedure.")
_A3 = ("Read each anesthesia time exactly as written; never construct or round one, or take it from another event such "
       "as the end of surgery or arrival in recovery. Anesthesia time is the sum of the continuous segments the record "
       "documents, each with its own start and stop; a gap is not counted. A missing, unclear or inconsistent time, or "
       "an unexplained gap, is a question.")
_A4 = ("Report physical status and emergency status only as the anesthesia provider wrote them; never derive them from "
       "diagnoses, the hour or the kind of procedure. Report a qualifying circumstance only when the record documents "
       "what it needs, on a line of its own. Say in the reason whether this claim's payer pays it, or that it depends on "
       "the payer.")
_A5 = ("Once the office has nothing to add, decide it yourself and don't ask it again, except who personally performed, "
       "directed or supervised the anesthesia, the most cases directed at once across all patients and payers, and "
       "whether every condition of medical direction was met: never read these from the record, even when it seems to "
       "say; ask them in one question, and a line that depends on them needs an answer until the office answers.")
_A6 = ("Report a block, catheter, line or echocardiogram apart from the anesthesia only for the purpose the record "
       "documents and as the anesthetic mode allows; one that is part of the anesthetic or its monitoring is not "
       "reported. When its purpose, who placed it, whether the surgeon asked for it or whether the anesthetic depended "
       "on it is not written, ask.")
_A7 = ("Bill what each anesthesia provider did, on that provider's own line, as the coding rules say, never by what a "
       "code pays. When the insurance is not given, ask the payer before final modifiers. Name in each reason the rule "
       "you rely on and its year, and say when it is one payer's or contractor's.")
_A8 = ("On a line paid by anesthesia time, give its minutes in its anesthesia details and leave units null. Write "
       "modifiers in claim order: the pricing modifier first, then informational ones, physical status last. Begin no "
       "analysis line with a section marker's word unless it is the marker.")
_BASE_UNITS = ("For a Medicare claim the facts may give CMS's base units for codes on the lines: check that one "
               "anesthetic carries the listed code with the highest, and say which you compared; base units are never "
               "a line's units.")
# the DX sentences A1 and A5 replace (the plan's section 4: replaced, never added to) - _ASK's release sentence read
# from _ASK itself, from its first words to its full stop, never written here a second time (the owner's sentences have
# one literal each: tests/test_r3_dx_prompts.py)
_DOCUMENT_SENTENCE = "You will receive one document (a procedure report or visit note) as the original file."
_RELEASE_SENTENCE = _ASK[_ASK.index('Once the office has nothing to add,'):
                         _ASK.index("don't ask it again.") + len("don't ask it again.")]
# the reader's "List each code once.", and the one sentence that carries it with the exception for two anesthesia
# providers who each bill the anesthetic (the lead's decision on S2's own deviation)
_ONCE_SENTENCE = ' List each code once.'
_ONCE_SENTENCE_ANES = (' List each code once, except that when two anesthesia providers each bill the anesthetic, its '
                       'anesthesia code is listed once for each, on lines of their own.')
# S2-CLIN-2, in the reader alone: its needs_answer meaning from the release on - anchored on its end, so the seven words
# before it stay READER_SYSTEM_DX's own (tests/test_r3_dx_prompts.py: no other constant holds them) - carrying A5's
# exception; and A5's clause that said it, which the reader's A5 no longer holds (one order, said once)
_NEEDS_ANSWER_END = 'nothing to add; the questions'
_NEEDS_ANSWER_END_ANES = ('nothing to add - or, for who personally performed, directed or supervised the anesthesia, the '
                          'most cases directed at once and whether every condition of medical direction was met, until '
                          'the office answers them; the questions')
_A5_ORDER = ', and a line that depends on them needs an answer until the office answers.'
# the reader's document_kind: the DX shape's example, and the neutral words in its place
_DOCUMENT_KIND = "\"short description, for example 'EGD and colonoscopy procedure report'\""
_DOCUMENT_KIND_ANES = '"short description of the document"'
# S2's second clinical refutation (the lead's Clarification 2, D1055 and D1056; made before any paid read was sent, so
# the texts stay 'anesthesia@1'): each change an (anchor, replacement) applied by anchored() to the words above - A1,
# A5, A8 and the checker's checks as S2's first refutation left them - every anchor found exactly once at import:
# - R2-CLIN-3: A5's facts the office answers, never read from the record, add any trainee's part - in both texts,
#   through A5, and said there alone (the reader's needs_answer meaning and the checker's pricing-modifier sentence keep
#   the three direction facts they name);
_A5_FACTS_END = ', and whether every condition of medical direction was met: never read these'
_A5_FACTS_END_TRAINEE = (", whether every condition of medical direction was met, and any trainee's part: never read "
                         "these")
# - R2-CLIN-4: where the anesthesia code comes from - chosen from the procedure done and where, which the note of the
#   procedure sent with the record may show; the anesthetic, its times and the role of the clinician a line is for
#   come only from the anesthesia record - in A1 and in the checker's agree sentence, so no sentence is left that a code
#   chosen from the procedure note's procedure must break;
_A1_SOURCE = ('Take the anesthesia code and its details only from the anesthesia record: the anesthetic, its times '
              'and the role of the clinician each line is for, as the record names them.')
_A1_SOURCE_SENT = ('The anesthesia code is chosen from the procedure done and where, which the note of the procedure '
                   'sent with the record may show; the anesthetic, its times and the role of the clinician each line '
                   'is for, as the record names them, come only from the anesthesia record.')
_AGREE_SOURCE = ('Agree with an anesthesia code only when the anesthesia record supports it and its details: the '
                 'anesthetic, its times and the role of the clinician the line is for, as the record names them;')
_AGREE_SOURCE_SENT = ('Agree with an anesthesia code only when it is chosen from the procedure done and where, which '
                      'the note of the procedure sent with the record may show, and its details - the anesthetic, its '
                      'times and the role of the clinician the line is for, as the record names them - come only from '
                      'the anesthesia record;')
# - minutes' null: the block's description, A8's (and the checker's A8's) - minutes a whole number on a line paid by
#   anesthesia time, null on any other line; the shapes keep "minutes": 1, a number (S2-CLIN-4).
_A8_MINUTES = 'give its minutes in its anesthesia details and leave units null.'
_A8_MINUTES_NULL = ('give its minutes in its anesthesia details, a whole number, and leave units null; on any other '
                    'line, minutes are null.')
_A8_CHECKS_MINUTES = 'its minutes belong in its anesthesia details and its units are null:'
_A8_CHECKS_MINUTES_NULL = ('its minutes belong in its anesthesia details, a whole number, and its units are null; on '
                           'any other line, minutes are null:')
# S2's third clinical re-attack (the lead's D1057; the texts stay 'anesthesia@1' by his decision - pair A is paid on
# b3625ffa's texts, and he records which revision each paid read used), R3-CLIN-1: the facts the office answers are one
# named set, the direction facts - who personally performed, directed or supervised, the most cases directed at once,
# whether every condition of medical direction was met, and any trainee's part (R2-CLIN-3) - named in full once in each
# text, in A5, and every other sentence that refers to them refers to that whole set by its name: the reader's
# needs_answer meaning and the checker's pricing-modifier check, which named three of the four (so a line resting on a
# trainee's part was given two opposite orders). Each an (anchor, replacement) applied by anchored() to the words S2's
# second repair left, every anchor found exactly once at import: A5's facts as _A5_SENT names them, the needs_answer
# meaning's as _NEEDS_ANSWER_END_ANES names them, and the pricing-modifier check's as _ANESTHESIA_CHECKS_SENT does
_DIRECTION_FACTS_NAME = 'the direction facts'
_DIRECTION_FACTS = ("who personally performed, directed or supervised the anesthesia, the most cases directed at once "
                    "across all patients and payers, whether every condition of medical direction was met, and any "
                    "trainee's part")
_DIRECTION_FACTS_NAMED = f'{_DIRECTION_FACTS_NAME} ({_DIRECTION_FACTS})'
_NEEDS_ANSWER_FACTS = ('who personally performed, directed or supervised the anesthesia, the most cases directed at '
                       'once and whether every condition of medical direction was met')
_PRICING_FACTS = ('facts the office has not answered - who personally performed, directed or supervised the '
                  'anesthesia, the most cases directed at once across all patients and payers, or whether every '
                  'condition of medical direction was met - and')
_PRICING_FACTS_NAMED = f'{_DIRECTION_FACTS_NAME} before the office answers them, and'


def anchored(text: str, swaps) -> str:
    """``text`` with each (anchor, replacement) of ``swaps`` applied in turn, each anchor found in the text as it stands
    exactly once; AssertionError, raised (never an assert statement, which -O would drop), naming the anchor and how
    many times it was found, otherwise - so an anesthesia text is never built from a DX text that lost or repeated a
    sentence it replaces."""
    for anchor, replacement in swaps:
        found = text.count(anchor)
        if found != 1:
            raise AssertionError(f'the anesthesia texts are built on {anchor[:60]!r}, found {found} times, not once')
        text = text.replace(anchor, replacement, 1)
    return text


# S2's second clinical refutation: A1, A5 and A8 as the texts send them - each S2's words above with its change applied
# by anchored(), every anchor found exactly once at import (R2-CLIN-4, R2-CLIN-3, minutes' null)
_A1_SENT = anchored(_A1, [(_A1_SOURCE, _A1_SOURCE_SENT)])
_A5_SENT = anchored(_A5, [(_A5_FACTS_END, _A5_FACTS_END_TRAINEE)])
_A8_SENT = anchored(_A8, [(_A8_MINUTES, _A8_MINUTES_NULL)])
# _ASK with A5 in place of its release sentence (principle 7.4.11, "a question, not a default", is _ASK's first sentence,
# kept), and _CLAIM's paragraph A7 - each one constant both anesthesia texts read, as both DX texts read _ASK and _CLAIM;
# but the reader's A5 ends at its question, the order after it being its status meanings' (S2-CLIN-2: _ASK_ANES_READER)
# S2's third clinical re-attack (R3-CLIN-1): A5 as both texts send it - the second repair's words with the direction
# facts named as one set, in full, here alone (anchored, its anchor found exactly once at import)
_A5_NAMED = anchored(_A5_SENT, [(_DIRECTION_FACTS, _DIRECTION_FACTS_NAMED)])
_ASK_ANES = anchored(_ASK, [(_RELEASE_SENTENCE, _A5_NAMED)])
_A5_READER = anchored(_A5_NAMED, [(_A5_ORDER, '.')])
_ASK_ANES_READER = anchored(_ASK, [(_RELEASE_SENTENCE, _A5_READER)])
_CLAIM_ANES = _A7
# the reader's anesthesia paragraph, and the checker's checks: A1-A6 rewritten as checks (A5's direction facts among
# them, beside _ASK_ANES - a pricing modifier resting on them disputed until the office answers, never a role the
# record names: S2-CLIN-3, D1055), then the plan's base-units sentence
_ANESTHESIA_READER = f'{_A2} {_A3} {_A4} {_A6}'
_ANESTHESIA_CHECKS = (
    "Agree with an anesthesia code only when the anesthesia record supports it and its details: the anesthetic, its "
    "times and the role of the clinician the line is for, as the record names them; a procedure note alone, or a record "
    "of sedation given by the doctor doing the procedure, supports none. "
    "Disagree with an anesthesia code not chosen from the procedure done and where, by the code descriptors: the "
    "specific code first, a body region's not-otherwise-specified code before the general unlisted one. Disagree when "
    "one anesthetic carries more than one anesthesia code, or an add-on is listed without its primary; when several "
    "procedures shared one anesthetic, the line is the code the rules choose, and each other code considered is "
    "not_supported. Disagree with a time not read exactly as written - one constructed, rounded or taken from another "
    "event - and with minutes that are not the sum of the continuous segments the record documents, each with its own "
    "start and stop, a gap not counted; a missing, unclear or inconsistent time, or an unexplained gap, is a question. "
    "Disagree with a physical status or an emergency status other than as the anesthesia provider wrote it, or derived "
    "from diagnoses, the hour or the kind of procedure, and with a qualifying circumstance reported without the record "
    "documenting what it needs, or not on a line of its own; such a line's reason says whether this claim's payer pays "
    "it, or that it depends on the payer. Disagree with a pricing modifier that rests on facts the office has not "
    "answered - who personally performed, directed or supervised the anesthesia, the most cases directed at once across "
    "all patients and payers, or whether every condition of medical direction was met - and with a line that depends on "
    "them and is ready before the office answers, never with the role of the clinician a line is for, as the record "
    "names them; when two anesthesia providers each bill the anesthetic, the code is listed once for each, on lines of "
    "their own. Disagree with a block, catheter, line or echocardiogram reported apart from the anesthesia for a "
    "purpose the record does not document or that the anesthetic mode does not allow, and with one that is part of the "
    "anesthetic or its monitoring; when its purpose, who placed it, whether the surgeon asked for it or whether the "
    f"anesthetic depended on it is not written, it is a question. {_BASE_UNITS}")
# A8 for the checker, after its JSON shape as the reader's is after its own: the minutes and units of a line paid by
# anesthesia time, and the modifiers' order, as checks (and so in its own reviews and missed codes); its last sentence
# is A8's own, about the checker's own analysis
_A8_CHECKS = ("On a line paid by anesthesia time, its minutes belong in its anesthesia details and its units are null: "
              "disagree with a line that gives them otherwise, and write your reviews and missed codes the same way. "
              "Disagree with modifiers not in claim order: the pricing modifier first, then informational ones, "
              "physical status last. Begin no analysis line with a section marker's word unless it is the marker.")
# S2's second clinical refutation: the checks and the checker's A8 as the checker's text sends them - each with its
# change applied by anchored() (R2-CLIN-4, minutes' null)
_ANESTHESIA_CHECKS_SENT = anchored(_ANESTHESIA_CHECKS, [(_AGREE_SOURCE, _AGREE_SOURCE_SENT)])
_A8_CHECKS_SENT = anchored(_A8_CHECKS, [(_A8_CHECKS_MINUTES, _A8_CHECKS_MINUTES_NULL)])
# S2's third clinical re-attack (R3-CLIN-1): the checks as the checker's text sends them, the pricing-modifier check
# referring to the direction facts by their name, and the reader's needs_answer meaning the same - the whole set, never
# three of the four (each anchored, its anchor found exactly once at import)
_ANESTHESIA_CHECKS_NAMED = anchored(_ANESTHESIA_CHECKS_SENT, [(_PRICING_FACTS, _PRICING_FACTS_NAMED)])
_NEEDS_ANSWER_END_NAMED = anchored(_NEEDS_ANSWER_END_ANES, [(_NEEDS_ANSWER_FACTS, _DIRECTION_FACTS_NAME)])
# S2's fourth repair (the lead's decisions after the third repair's re-attack; the texts stay 'anesthesia@1' - the version
# is fixed at the first install, and no anesthesia@1 round persists anywhere), each an (anchor, replacement) applied by
# anchored() to the words the third repair left, every anchor found exactly once at import:
# - the section-word sentence (D1060; pair A's c1t answered round): A8's last sentence, in both texts, named the class
#   of word and not the words, and the checker began an analysis bullet "- **Line role and form:** ..." that the shared
#   section reader (studio.fable.result, D-X-83 - unchanged) reads as a marker-like line that is no marker, so every
#   diagnosis of that round went to a person. It now names the section markers' words exactly as the texts' marker
#   formats write them - read from the marker constants above, never written here a second time; every word the
#   section reader reads as a marker's (result._SECTION_WORDS), in both texts, since it reads them in either answer -
#   and where none may begin a line;
_SECTION_WORD = "Begin no analysis line with a section marker's word unless it is the marker."
_SECTION_WORDS = (READER_MARK, DX_MARK, CHECKER_MARK, MISSED_MARK, DX_REVIEW_MARK, DX_MISSED_MARK, END_MARK)
_SECTION_WORDS_NAMED = ("No analysis line, bullet, label or heading may begin with a section marker's word - "
                        + ', '.join(_SECTION_WORDS[:-1]) + f' or {_SECTION_WORDS[-1]} - in any letter case, even after '
                        'a dash, a number, a bullet or emphasis, unless the line is that marker itself.')
# - R4-CLIN-4: A3's example of another event a time is never taken from leaves the reader's text (the checker's
#   matching check names none)
_A3_EXAMPLE = ' such as the end of surgery or arrival in recovery.'
_A8_WORDS = anchored(_A8_SENT, [(_SECTION_WORD, _SECTION_WORDS_NAMED)])
_A8_CHECKS_WORDS = anchored(_A8_CHECKS_SENT, [(_SECTION_WORD, _SECTION_WORDS_NAMED)])
_ANESTHESIA_READER_TIMES = anchored(_ANESTHESIA_READER, [(_A3_EXAMPLE, '.')])
# S2's fifth repair (the lead's D1072, the rulings' Clarification 4; the texts stay 'anesthesia@1' until the first
# install), an (anchor, replacement) applied by anchored() to the words the fourth repair left, its anchor found
# exactly once at import - R5-CLIN-2: the section-word sentence also names the shared section reader's other
# marker-like leads (studio.fable.result's _SECTION_LIKE and _SECTION_LEAD, unchanged): a longer word that begins
# with a section marker's word and is followed by a line label (its longer-word branch), "Diagnosis" followed by
# a line label or a number (its last branch, R3-7's end rule, the label's letter written or not), and a section
# marker's word after a list letter or any other mark (its lead: anything before the word that is no letter, and
# list letters) - the fifth re-attack inserted each, as one analysis line, into pair A's c1t round 1 checker, and
# its diagnosis sections no longer read exactly. No example is given (Clarification 4)
_SECTION_LEADS = ' - in any letter case, even after a dash, a number, a bullet or emphasis,'
_SECTION_LEADS_NAMED = (' -, with a longer word that begins with one of them and is followed by a line label, or '
                        'with "Diagnosis" followed by a line label or a number, in any letter case, even after a '
                        'dash, a number, a list letter, a bullet, emphasis or any other mark,')
_SECTION_WORDS_LED = anchored(_SECTION_WORDS_NAMED, [(_SECTION_LEADS, _SECTION_LEADS_NAMED)])
_A8_WORDS_LED = anchored(_A8_WORDS, [(_SECTION_WORDS_NAMED, _SECTION_WORDS_LED)])
_A8_CHECKS_WORDS_LED = anchored(_A8_CHECKS_WORDS, [(_SECTION_WORDS_NAMED, _SECTION_WORDS_LED)])
# S2's sixth repair (the lead's D1088, the rulings' Clarification 5; the texts stay 'anesthesia@1' until the first
# install), one (anchor, replacement) applied by anchored() to the words the fifth repair left, in each text, its
# anchor found exactly once at import - R6-CLIN-1 and R6-CLIN-2: the section-word sentence states a principle, not
# a list of lead forms (the owner's rule-by-principle, D324). Each re-attack found another lead the shared section
# reader (studio.fable.result's _SECTION_LIKE and _SECTION_LEAD, unchanged) takes for a marker - "Diagnosis" with a
# section's word before its label, a short abbreviation or a Roman numeral with its mark before the word - and each
# named form left the next one open. The sentence now says that every analysis line is a full sentence that begins
# with an ordinary word, never a heading or a label (a word or an abbreviation followed by a colon, a period or a
# bracket), and that no line begins with a section marker's word - named as before, read from the marker constants,
# never written here a second time - or with "Diagnosis", in any letter case and after any mark, unless the line is
# that marker itself. It lists no lead form and gives no example; a line the reader still takes for a marker keeps
# failing closed (the round's diagnoses go to a person)
_SECTION_PRINCIPLE = ('Every analysis line is a full sentence that begins with an ordinary word, never a heading or a '
                      'label (a word or an abbreviation followed by a colon, a period or a bracket); and no line begins '
                      "with a section marker's word - " + ', '.join(_SECTION_WORDS[:-1])
                      + f' or {_SECTION_WORDS[-1]} - or with "Diagnosis", in any letter case and after any mark, unless '
                      'the line is that marker itself.')
_A8_WORDS_PRINCIPLE = anchored(_A8_WORDS_LED, [(_SECTION_WORDS_LED, _SECTION_PRINCIPLE)])
_A8_CHECKS_WORDS_PRINCIPLE = anchored(_A8_CHECKS_WORDS_LED, [(_SECTION_WORDS_LED, _SECTION_PRINCIPLE)])
# S2's seventh repair (the lead's D1093, the rulings' Clarification 6; the texts stay 'anesthesia@1' until the first
# install), one (anchor, replacement) applied by anchored() to the words the sixth repair left, its anchor found
# exactly once at import - R7-CLIN-1: the principle gains back the fifth repair's longer-word clause, which the
# sixth repair's sentence dropped. A full sentence that begins with a longer word that begins with a section
# marker's word, a line label after it, is still taken for a marker by the shared section reader
# (studio.fable.result's _SECTION_LIKE, its longer-word branch - unchanged), and the sixth repair's words did not
# forbid it. The sentence now says that no line begins with a section marker's word - named as before, read from
# the marker constants -, with a longer word that begins with one, or with "Diagnosis", in any letter case and
# after any mark, unless the line is that marker itself: _SECTION_PRINCIPLE with that clause put in, then each
# text's A8 with the sixth repair's sentence replaced by it. It lists no lead form and gives no example. The text
# chase ends here (Clarification 6): a line the reader still takes for a marker that the texts do not plainly
# forbid keeps failing closed (the round's diagnoses go to a person), a known limit measured on the paid pair B
_SECTION_OR_DIAGNOSIS = ' - or with "Diagnosis",'
_SECTION_LONGER_OR_DIAGNOSIS = ' -, with a longer word that begins with one, or with "Diagnosis",'
_SECTION_PRINCIPLE_LONGER = anchored(_SECTION_PRINCIPLE, [(_SECTION_OR_DIAGNOSIS, _SECTION_LONGER_OR_DIAGNOSIS)])
_A8_WORDS_LONGER = anchored(_A8_WORDS_PRINCIPLE, [(_SECTION_PRINCIPLE, _SECTION_PRINCIPLE_LONGER)])
_A8_CHECKS_WORDS_LONGER = anchored(_A8_CHECKS_WORDS_PRINCIPLE, [(_SECTION_PRINCIPLE, _SECTION_PRINCIPLE_LONGER)])
# S2's eighth repair (the lead's D1096, the rulings' Clarification 7; the texts stay 'anesthesia@1' until the first
# install), one (anchor, replacement) applied by anchored() to the words the seventh repair left, its anchor found
# exactly once at import: the principle is about analysis lines only. Read literally, the seventh repair's "no line
# begins with a section marker's word, with a longer word that begins with one, or with "Diagnosis"" also covered the
# final JSON's own keys - "missed_codes", "missed_diagnoses", the diagnosis keys -, and a model renaming a key to obey
# it would silently drop what that key carries (the eighth re-attack). The sentence now says "no analysis line
# begins" - nothing else in it or in either text moves, and the JSON's form is unchanged -: _SECTION_PRINCIPLE_LONGER
# with that one change, then each text's A8 with the seventh repair's sentence replaced by it, one checked replacement
# in each
_NO_LINE_BEGINS = 'no line begins'
_NO_ANALYSIS_LINE_BEGINS = 'no analysis line begins'
_SECTION_PRINCIPLE_ANALYSIS = anchored(_SECTION_PRINCIPLE_LONGER, [(_NO_LINE_BEGINS, _NO_ANALYSIS_LINE_BEGINS)])
_A8_WORDS_ANALYSIS = anchored(_A8_WORDS_LONGER, [(_SECTION_PRINCIPLE_LONGER, _SECTION_PRINCIPLE_ANALYSIS)])
_A8_CHECKS_WORDS_ANALYSIS = anchored(_A8_CHECKS_WORDS_LONGER,
                                     [(_SECTION_PRINCIPLE_LONGER, _SECTION_PRINCIPLE_ANALYSIS)])
# S8's repair (the lead's D1176 (6), the rulings' Clarification 11; S7's paid pair G, c13h - for a labor epidural the
# coder summed the anesthesiologist's four face-to-face visits, 70 minutes, where the record documents labor analgesia
# care from 03:10 to 10:55, 465 minutes, as the dossier's case 13 key and the blind coder give it): neuraxial labor
# analgesia's time, one rule said once in each text - after A3's rule in the reader, after the time check's in the
# checker, one constant both read -: the continuous labor analgesia care the record documents, from its start to its
# end, never only the face-to-face visits within it, whose minutes the line's reason gives too (the block's form has no
# field for them, and a block holding any other key does not read), and no payer's cap applied to it (payer time
# methods and caps are payer rules, for later: R3 (b), (f)). A3's rule for every other anesthetic - the sum of the
# continuous segments, a gap not counted - stands. Each an (anchor, replacement) applied by anchored() to the words the
# eighth repair left, its anchor found exactly once at import; no payer, cap, number, modifier, code or example named.
# The texts stay 'anesthesia@1' until the first install (Clarification 4)
_LABOR_TIME = ("for neuraxial labor analgesia, the anesthesia time is the continuous labor analgesia care the record "
               "documents, from its start to its end, never only the face-to-face visits within it - the line's reason "
               "gives their minutes too - and no payer's cap is applied to it")
_A3_GAP = 'each with its own start and stop; a gap is not counted.'
_CHECK_GAP = 'each with its own start and stop, a gap not counted;'
_ANESTHESIA_READER_LABOR = anchored(_ANESTHESIA_READER_TIMES, [(_A3_GAP, f'{_A3_GAP[:-1]} - but {_LABOR_TIME}.')])
_ANESTHESIA_CHECKS_LABOR = anchored(_ANESTHESIA_CHECKS_NAMED, [(_CHECK_GAP, f'{_CHECK_GAP[:-1]} - but {_LABOR_TIME};')])
# The merge of main's release 4.7 into the anesthesia build (2026-12-20; the lead's D1180, on D1153's CLIN-2; the module
# docstring): both DX texts now carry the section-word sentence (_MARKER_WORDS_SENTENCE, release 4.7's D1129), right
# after the sentence that forbids a heading inside a section, and each anesthesia text is built on its DX text - so each
# would state the rule twice, in two forms, beside its own principle (A8's: _SECTION_PRINCIPLE_ANALYSIS, the rulings'
# Clarifications 5 to 7). Each leaves the general sentence out, deliberately, by this one (anchor, replacement), applied
# first, its anchor found exactly once in the DX text at import: the anesthesia texts are byte for byte the texts S8's
# repair left (still 'anesthesia@1'; tests/test_anesthesia_prompts.py's ANESTHESIA_TEXTS), the DX texts release 4.7's
_GENERAL_SECTION_WORDS = f' {_MARKER_WORDS_SENTENCE}'

READER_SYSTEM_ANES = anchored(READER_SYSTEM_DX, [
    (_GENERAL_SECTION_WORDS, ''),
    (_DOCUMENT_SENTENCE, _A1_SENT),
    (_ASK, _ASK_ANES_READER),
    (_CLAIM, _CLAIM_ANES),
    (f'\n\n{_INTERPRETATION}\n\n', f'\n\n{_INTERPRETATION}\n\n{_ANESTHESIA_READER_LABOR}\n\n'),
    (_DOCUMENT_KIND, _DOCUMENT_KIND_ANES),
    ('      "diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"]\n    }',
     '      "diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"],\n'
     f'      "{ANESTHESIA_BLOCK}": {_ANESTHESIA_SHAPE}\n    }}'),
    ('\n}\n\nQuestions. Write every question once',
     f'\n}}\n\n{_A8_WORDS_ANALYSIS}\n\nQuestions. Write every question once'),
    (_NEEDS_ANSWER_END, _NEEDS_ANSWER_END_NAMED),
    (_ONCE_SENTENCE, _ONCE_SENTENCE_ANES),
])
CHECKER_SYSTEM_ANES = anchored(CHECKER_SYSTEM_DX, [
    (_GENERAL_SECTION_WORDS, ''),
    (_ASK, _ASK_ANES),
    (_CLAIM, _CLAIM_ANES),
    (f'\n\n{_INTERPRETATION}\n\n', f'\n\n{_INTERPRETATION}\n\n{_ANESTHESIA_CHECKS_LABOR}\n\n'),
    ('      "correct_diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"]\n    }',
     '      "correct_diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"],\n'
     f'      "{CORRECT_ANESTHESIA}": {_ANESTHESIA_SHAPE}\n    }}'),
    ('"question_ids": [], "diagnosis_pointers": []}',
     f'"question_ids": [], "diagnosis_pointers": [], "{ANESTHESIA_BLOCK}": {_ANESTHESIA_SHAPE}}}'),
    ("\n}\n\nQuestions. The first coder's questions are given",
     f"\n}}\n\n{_A8_CHECKS_WORDS_ANALYSIS}\n\nQuestions. The first coder's questions are given"),
])
