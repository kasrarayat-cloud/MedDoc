"""Reading the two final messages (BUILD-SPEC 4.4-4.6; the fix passes, FIX-SPEC sections 1-3 and FIX-SPEC-2 sections
1-4): the final JSON, the code lines, the combination of the two reads, the questions and the citations per line.

The final answer (FIX-SPEC-2 section 1). The message's text blocks are joined in order. A fenced block opens at a line
holding three or more backticks or tildes, with any info string or none, in any case (a backtick fence's info string
holds no backtick), and closes at the next line holding at least as many of the same character and nothing else, or
runs to the end of the text. The final answer is the LAST fenced block; when it does not parse as strict JSON, the widest
{...} span of the whole text, read only when it reaches the last block (so an earlier block is never read in its place);
else the answer is Unreadable and the round fails (nothing is resent). Text after the last fenced block that holds a "{"
could be the final answer itself, so the code cannot tell which is final: Unreadable too. Strict JSON: a repeated key,
NaN, Infinity, -Infinity, a number too large to be finite, and the NUL character or a lone surrogate in any key or string
make the text unparseable.

Shape (FIX-SPEC-2 section 2): every field is read in the shape the instructions give it, and the only conversions are
lossless ones:
- the reader's ``codes`` and the checker's ``reviews`` are lists, ``missed_codes`` a list when present;
- a code line (a reader code or a missed code) names a code of the code shape (four digits and then a digit or F, T or
  U; or a capital letter and four digits), the CPT book's marks before it read as the code they mark ("+22614" is
  22614, "#+22853" is 22853: a lossless conversion, D390), and a status the instructions allow (the reader's three;
  ready or
  needs_answer for a missed code); a "line" label it writes on itself, when it writes one, is its own place in its list
  (the code cannot tell which numbering was meant otherwise);
- units: a whole number of zero or more (the reader writes 0 for a code it does not support: measured on the recorded
  answers, it is a value and is shown as written), a string of digits only read as that number, or null or absent (not
  given);
- modifiers: a list of strings, an integer item read as its decimal string, a blank item - which carries nothing -
  removed; null or absent they are not given;
- reason: a string, a list of strings joined with one space, or null or absent;
- a line's or a review's question: a string, a list of strings (one question each, tied to that line), an object with a
  string "question" and an optional "id" (read as a top-level question's is), or null or absent; the line shows its
  questions one per line of text;
- the top-level questions: a list, or a single object read as a list of one; an item is a string or an object with a
  string "question", an optional "affects" (codes or line labels: a list of strings or integers, or one of them) and an
  optional "id" (D370: a string that is not blank, or an integer read as its decimal string; an id in any other shape
  is no id - the question is kept and shown, and no reference reaches it);
- documentation_problems: a list, or a single value read as a list of one; an item that is no string is kept as its
  JSON text, never dropped;
- every review names its code as a non-empty string (read with the CPT book's marks set aside, as a code line's is;
  matched to a line with white space and letter case aside, as before - a review is never Unreadable for its code's
  form, and one that names no line's code is shown as such);
any other shape is Unreadable, so nothing Fable wrote is dropped, altered or guessed. A question is blank when nothing
is left of its text once U+FEFF and white space are removed (blank_question, the one test of it: every text the customer
page's trim() empties is blank to it, and it also calls blank U+001C to U+001F and U+0085, which the page keeps), and a
blank question carries nothing.
A review's other fields (correct_*) and the evidence items are kept where they can be read; the operator console shows
both answers whole.
What a line, a missed code or a review gives in "question_ids" (D370) never makes an answer Unreadable (today's answers
have no such field, and an Unreadable round costs a paid read): a list of items, or a single item read as a list of one.
An item is an id (a string that is not blank, or an integer read as its decimal string), or an object with a string
"question" that is not blank - question text written on the item, read as the same object in its "question" is, with
its optional "id"; a blank or null item names nothing; an item in any other shape, an object without such a "question"
among them, names no question and is kept as written for the operator console (dangling_references). A string item is
always an id, so question text written there as a plain string names no question and reaches only the operator console:
a known limit (D378), since telling such text from a malformed id such as "Q1, Q2" would mean guessing.

Line identity (FIX-SPEC 1). Every final code row carries ``line``: the reader's codes are "L1".."Ln" in the order of its
JSON list, the checker's missed codes "M1".."Mk" in theirs. The checker is given each reader line with its label and the
ids of the questions it names, and the reader's questions with their ids (listing); every review names the line it
reviews.

Combination (BUILD-SPEC 4.5; FIX-SPEC 1; FIX-SPEC-2 section 3), the only glue logic: a review belongs to a reader line
when it names that line and the code on that line. A reader line keeps the reader's status only when the reviews that
belong to it all say exactly ``agree`` (at least one) and no other review reaches it; otherwise it is ``needs_review``,
both reasons kept. A review that belongs to no line is unmatched: it reaches the reader line it names and every line
carrying its code; one that reaches no line that way - it names no line, or one that does not exist, and carries a code
no line holds - is placed nowhere, and the code cannot tell which line it is about, so it reaches EVERY line. An
unmatched review can only send lines to a human, never make one ready, and the code never picks a line for it; the
customer reads its reason as a note on the encounter (unmatched_reviews, studio.customer). Every missed code is a line of
its own, ``needs_review``. The problems are the reader's documentation_problems.

Release 3.2, fix 1 (D-R32-1; FIX-PLAN.json fix 1), only in a round coded with ICD-10 on (``diagnoses``; with ICD-10 off
none of it runs, D-X-41): the rule also reads what each review that belongs to a line states - its correct_code,
correct_units, correct_modifiers and correct_status (a diagnosis review's correct_code and correct_status), each read
losslessly as the line's own field is read, absent, null or blank stating nothing (_said) - and the round's questions.
A ready line the rule above keeps goes to needs_review when a review of it states another value, a question of the
round names it (_Questions.names) or names no line at all - its stored lines empty, so it may concern any line, as a
review placed nowhere reaches every line: the merged fix's refutation round 1, F-r1-0-2; not one a review names by an
id or writes on itself with one, whose lines are empty only because that review is placed nowhere and which reaches
only what D-X-52 lets the review reach: round 2, F-r2-0-0; unless the reader wrote it, which holds whatever
review names it: the final fix's refutation, D519 -, the line itself writes a
reference that names no question - an id naming none, an item of question_ids naming nothing, a diagnosis's question
in a shape no question has: refutation round 2, L-r2-0-0 (its own question text and question objects name it
already) - or a review of it writes a question, or a reference to one, on itself - its own text, a question object, an
id (one naming no question too), an item of question_ids naming nothing: refutation round 1, L-r1-0-4; a
not_supported line it keeps goes to needs_review when a review gives
correct_status ready or needs_answer and no other code, one read then supporting that very code (_held); needs_answer
lines and the missed lines are as before. When every review of a line held for what a review states agrees, its second
check shows the first that states another value - every other line shows the review release 3 shows (refutation round
1, L-r1-1-0); and a line held while every review of it agrees carries CPT Studio's sentence, HELD_WHILE_AGREEING, under
'studio_reason'. It only holds; pointers are not read here (guideline-5 carries a pointer dispute in the verdict).

Release 3.2, fix 6 (D-R32-6; FIX-PLAN.json fix 6), the same rounds only, and only when their diagnosis sections read
exactly and no diagnosis review is unplaced: one dispute, one hold. A code line the reader listed ready, held only by
the reviews that belong to it, is ready again when each of them is an exact agreement (_exact) or a carried disagreement
(_carried) - one that changes no correct_* field and whose pointers differ from the reader's only by leaving out, or
adding, diagnoses the same check disputes (_disputed: a D line one of whose reviews is not an exact agreement, and every
E line, each only while the round holds it for a person - needs_review, and a decision can be recorded on it: refutation
round 1, L-r1-0-0; a disputed line both lists name explains no difference in their order, L-r1-0-1), the check's list
naming at least one line (L-r1-0-3), the reader's naming only its own D lines (an E label it writes names none:
L-r2-0-1), the primaries equal or the reader's a disputed line the check leaves out - at least one carried. It never
releases a hold from D-R32-1, an unmatched or unplaced review or unread sections, nor a line a review of which writes a
question, or a reference to one, on itself (L-r1-0-2), or that itself writes a reference to one (L-r2-0-0), and never
readies a line the reader did not list ready; the second check, the pointers and the questions stay as written, and the
disputed diagnosis stays with a person.

Questions (FIX-SPEC 3; D370, D372: each question is written once, with an id, and lines refer to it). The round's
questions are the reader's top-level questions in their order, then the checker's, then each line's own questions - its
"question" (today's shape) and the question objects in its question_ids - when the text is not listed yet (the reader's
lines in order, then the missed codes), then the questions the reviews define on themselves (below), then those of the
fallback (below). Two questions whose text is the same with case and whitespace folded are one question - today's
merge, the only comparison of wordings - and nothing else makes two questions one: not even an id, so a duplicate id
stays two questions. A question object an item writes on itself (in its "question" or its question_ids) that carries an
id also defines that id among its author's questions, after the author's top-level ones (the reader's for a reader
line; the checker's for a missed code or a review), and its id is one of the ids the item names. A review's own
questions are shown on its second check and asked only by the fallback, as today, except one that carries an id: it is
one of the checker's questions, so it is asked, naming the lines the review is about. Each question names the lines it
affects: its own "affects" (line labels, or codes: every line carrying the code), the line it is written on, every
reader line and missed code whose ids name it, and the lines of every review whose ids name it or that defines it (the
line the review belongs to; for a review that belongs to no line, the lines it reaches by naming them or their code -
none for one placed nowhere). An id names every question carrying it, compared case-insensitively, among the questions
its author was shown: a reader line's ids the reader's questions; a missed code's or a review's the reader's and the
checker's (the checker is given the reader's questions with their ids, those its lines define among them). An id that
names no question carries no text; the operator console lists it (dangling_references), and the ids both answers define
(shared_ids): a reference of the checker's to one reaches every question carrying it in either answer, which is one
question where their texts are the same, never fewer. A needs_answer line that no question names by its affects or by
its "question" text (today's naming) gets the questions the reviews that agreed with it wrote on themselves; when there
are none and no question names the line at all - by an id or a question object either - it gets CPT Studio's own
question about it, so a member can always answer it. A code row shows as its question its own question texts and then
the text of every question its ids name, one per line of text (a text already shown on it once); a question that names
the line only by its affects, or by another item's id, is not repeated there. Its second check shows the same of the
review shown. Each question is stored as {id (q1, q2.. in order), text, lines, codes, source}. The merge costs in
proportion to what it reads: no step rescans what an earlier one built.

Citations (FIX-SPEC 1; FIX-SPEC-2 section 4): the joined text is read line by line. A marker is a whole line holding
exactly ``LINE L<n> <code>`` (reader), ``REVIEW L<n> <code>`` or ``MISSED M<k> <code>`` (checker), case-sensitive,
optionally after a run of '#' and one space (trailing spaces aside); the code may carry the CPT book's marks ('+', '#',
at most one each, either order: _written_code). A section starts at a marker and ends at the next
marker, at a line holding exactly END (the reader and the checker are asked to end their last section with one) or at
the start of the final answer - its fence, or the start of its widest span - after which nothing starts a section; a
line that looks like a marker but is not one, a heading (a line starting with '#', or a line all in bold), a thematic
break (---) and a code fence end it too. A citation is filed under a marker's line only when it is in that marker's
section and the marker's code is the code on that line. Anything else goes under ``_document``: a citation outside
every section, and every citation of a text block whose own text holds a section change - a marker or END among them -
because the code cannot tell which part of the block each one belongs to.

Diagnoses (release 3, R3-7; the owner's D430). Read only for a round coded with ICD-10 on - combine, listing and
citations take ``diagnoses=True`` (studio.jobs passes the round's own mode, D-X-54) - so with ICD-10 off every function
here reads exactly as release 2's does (tests/test_r3_dx_parity.py holds them to release 2's pinned copy). CPT reading
is unchanged in both modes: a dotted ICD-10-CM code in "codes" still makes the answer Unreadable, a dotless one of HCPCS
shape ("Z1211") still reads as a ready code line, and a diagnosis review filed in "reviews" is still unplaced and sends
every code line to review (D-F-41: pinned as they read, counted by the gates, never checked). Read leniently where code
lines are strict (D-F-6), so a diagnosis never makes an answer Unreadable:
- the diagnosis shape is QuillMD's - a capital letter, two capital letters or digits, then optionally a dot and one to
  four capital letters or digits - and a dotless code of that shape is read with the dot after its third character
  (lossless, the D390 precedent), wherever a diagnosis code is named: a diagnosis, a diagnosis review's code and
  correct_code, a missed diagnosis, a question's affects and a diagnosis section's marker; a code of any other form is
  kept exactly as written (shown as no ICD-10-CM code shape);
- "diagnoses", "diagnosis_reviews" and "missed_diagnoses" are lists, a single value read as a list of one; an item that
  is no object, or names no code, is kept as its JSON text in the round's problems, and keeps its place in its list, so
  the lines after it keep the labels their markers and pointers give them;
- the reader's diagnoses are the lines D1..Dn and the checker's missed ones E1..Ek, by their place in their lists, each
  {line, code, listed_status, reason, question, evidence, status, listed_by, second_check}; a status the instructions do
  not allow is kept as written (listed_status) and the line is needs_review; a reason or a question in another shape is
  kept (a reason as its JSON text; a question for the console's dangling references, given ``diagnoses``);
- the combination on D lines, the same glue rule: a D line keeps the reader's status only when the diagnosis reviews
  that belong to it (naming its line and its code, read dotted, case and white space aside) all say exactly agree (at
  least one) and no diagnosis review is unplaced; otherwise needs_review, both reasons kept. A diagnosis review that
  belongs to no D line - it names none, or another code, or cannot be read - is unplaced and reaches every D and E line,
  never a code line; a code review never reaches a D or E line (D-X-52). Every missed diagnosis is needs_review. Release
  3.2 (D-R32-1): a D line is held, or moved from not_supported, on its reviews' correct_code and correct_status and on the
  round's questions exactly as a code line is; and (D-R32-6) a code line consults the same check's diagnosis disputes,
  only to release a hold those disputes already carry (module docstring: one dispute, one hold);
- the official list (release 3.2, D-R32-5: D-F-4 as amended by the owner's D461 and D497), read by studio.jobs on the
  stored D rows through checked_diagnoses, each row carrying the list's fact of its code: a D line both reads keep ready
  stays ready only when list_reading confirms its code (LIST_STATE_READINGS: every state of the lists classified once),
  else needs_review with the fact's sentence under 'studio_reason'; a D line whose code the list rejects takes the
  second check's own code when diagnosis_corrections names it (the sections read exactly, nothing unplaced, every review
  of it disagreeing and naming that one code with correct_status ready - never needs_answer, a code the second check
  did not decide: the merged fix's refutation round 1, F-r1-0-0 - and writing no question, or reference to one, on
  itself - its code then depends on a question still open: round 2, F-r2-0-1 -, no other line carrying it, and
  the line none the round asks about - asked_about(), the lines combine's hold reads as asked: "a correction is never
  adopted on a line the round asks about", the final fix's refutation, D519) and
  the list confirms that code - code the correction, listed_code the code listed, needs_review, LIST_CORRECTED; the
  page shows CPT Studio's reason first (reason_shown_first), and the line's reviews, which name the code listed, stay
  placed on it (unplaced_diagnosis_reviews; refutation round 2, L-r2-1-0). Between two codes the list accepts nothing
  changes;
- pointers are kept exactly as written: an L row's diagnosis_pointers the reader's, an M row's the checker's, each only
  when written, and beside them on an L row's second check, as its diagnosis_pointers, the shown review's
  correct_diagnosis_pointers (D-F-32). A pointer names the D or E line whose label it is (resolve_pointers); one naming
  none is kept and listed for the console (dangling_pointers). Nothing chooses between or replaces pointers;
- questions: "affects" and question ids may name D and E lines, an affected dotless diagnosis code read dotted too; a
  needs_answer diagnosis that no question names gets CPT Studio's own question, as a code line does; the operator
  console's lists (dangling_references, shared_ids) read the D and E lines and the diagnosis reviews as the combination
  reads them, given ``diagnoses`` - the round's own mode, so a round coded with ICD-10 off keeps release 2's lists;
- citations: DX D<n>, DXREVIEW D<n> and DXMISSED E<k> markers start and end sections as the code markers do, for the
  answer that writes them, a quote filed under a D or E line only when its marker's code (read dotted) is that line's
  code - and only when the round's diagnosis sections can be read exactly. The diagnosis section reader fails closed
  (D-X-83, the lead's decisions-7; refutation rounds 2 and 3). A line is marker-like when - read as written and as
  D-X-83's normalizations leave it (compatibility forms folded, invisible characters, markup and markdown's emphasis and
  code marks removed, inside a word too, and a hyphen - a dash of any script - joining two letters or digits removed:
  "**D**X", "<b>DX</b>", "DX-REVIEW" read DX, DX and DXREVIEW), each part of it after another line break too, and after
  anything that is not an ASCII letter (white space, emphasis, bullets, dashes, quote, table and heading marks,
  brackets, list numbers of any script) and at most three list letters with their marks ("a)", "(a)(i)", "1.a.i.",
  "xviii.") - it begins with a section's word in any letter case: LINE, REVIEW, MISSED, DX, DXREVIEW, DXMISSED or END,
  as a word of its own ("End-stage" reads Endstage, prose), jammed to a label or a number ("DXD1", "DX1"), or leading a
  longer word that a line label follows ("DXREV D1"); or with "diagnosis", any section's words, and a D or E label, its
  letter written or not, whose number does not go on as a code ("Diagnosis D2:", "Diagnosis 2:", "Diagnosis review D1",
  R3-7's own end rule; "Diagnosis: D3A.026" names a code). An answer's sections are read exactly when every marker-like
  line before its final answer is one of its own markers, exactly as above and naming a listed line with that line's
  code (as the instructions write each marker), or END, in the instructions' order - the reader's code sections, then
  its diagnosis sections, each in its list's order; the checker's reviews (one per listed line, in any order), missed
  codes, then diagnosis reviews (likewise) and missed diagnoses -, none repeated, END once and last, and END after a
  last section that is a diagnosis section (diagnosis_sections_read). When either answer's are not, the WHOLE round is
  unusable for its diagnoses: no citation of it is filed under a D or E line - no partial filing, ever - and combine
  (given sections_read=False) reads each D and E line's state from what remains (the lead's D-X-134: the read that
  cannot be read exactly contributes nothing): a D line the reader itself ruled not_supported stays not_supported when
  the reader's own answer read exactly (reader_sections_read) - the checker can only hold or demote a line, and
  nothing offers a code no read supports -, and when the reader's answer is the one that cannot be read, that ruling is
  the unread read's, so the line is what the round read exactly makes it (not_supported only where an exact agreement
  holds it there; refutation clinical-0); every other line, one the reader proposes and every one the checker added, is
  unconfirmed and goes to needs_review; each carries SECTIONS_UNREAD (_unread_status). Code lines have no such path:
  their combination is release 2's whatever the diagnosis sections read, and D-X-134 loosens no part of the
  marker-like reading. A marker-like line that is
  not a marker ends the section it is in, as END does, so the quote after it goes to the document and never to the line
  before it, a code line's above all; a line led by no such word ("Diagnosis: polyp", "The diagnosis is K63.5.") ends
  nothing, and an answer whose only marker-like lines are its own exact markers reads as release 2 reads it.

The anesthesia block (ruling R1, the owner's D960; the anesthesia build's S2, its plan's section 5). Read only in a
round marked 'anesthesia@1' - combine and listing take ``anesthesia`` (studio.jobs passes the round's own mark, never
the live workspace) - so every other round reads exactly as before. Each reader code and each missed code carries an
"anesthesia" block, its fields and their values prompts.ANESTHESIA_FIELDS' (anesthesia_block reads them). Read
leniently, as the diagnoses are: a block missing, or one that cannot be read, holds a ready line - it goes to
needs_review - and leaves a line of any other status as it was (S2's clinical refutation, S2-CLIN-1: a hold only moves a
line toward a person, so it never makes a needs_answer or not_supported line one a member can approve), each with CPT
Studio's own reason (ANESTHESIA_UNREAD) and what was written kept in the round's problems (ANESTHESIA_WRITTEN); it never
makes an answer Unreadable, and it never changes the line. A block that reads is copied onto its row as written, its
absent fields null; a line's minutes stay in its block and its units as it wrote them (the plan's settlement a: nothing
moves minutes into units, and no time unit is computed; minutes written as ASCII digits are stored as their whole
number, S2-CLIN-4). The listing the checker is given carries each line's block as
the reader wrote it. A review's correct_anesthesia is not read at this revision: what a review states of a block, and the
holds on a block's times, are a later step's (the plan's section 6).

Waiting stays waiting (S2's second clinical refutation, R2-CLIN-1 and R2-CLIN-2; the lead's Clarification 2), in a round
marked 'anesthesia@1' alone: a reader line the reader listed needs_answer stays needs_answer whatever its reviews say,
and so does a reader line a review that belongs to it marks correct_status needs_answer; a missed code the checker
listed needs_answer is needs_answer, not release 2's needs_review (_waiting). Each keeps its second check as the
combination reads it - a disagreement beside the line, shown as before - and the questions name it as they name any
line (a missed code's question ids among them), a waiting line no question names getting CPT Studio's own
question; it is never decidable before the office answers, so the encounter awaits the answer and studio.decisions
refuses it as it refuses any waiting line. A round that asked the office nothing - no question of the reader's or the
checker's - holds those lines for a person instead: needs_review, with CPT Studio's reason that the direction facts
were never asked in it (DIRECTION_UNASKED), its questions read again without them. Every other round's combination
is release 3.2's. S2's third clinical re-attack (R3-CLIN-3; the lead's D1057, the rulings' Clarification 3): the rule
changes nothing else - it is applied after every rule a DX round applies, so the round is first read exactly as a DX
round reads it, its questions attributed and D-R32-1's holds (the D519 hold of a reader's question naming no line
among them) and asked_about's lines read alike, and only then are the waiting lines' statuses and reasons set: the
diagnoses, every line that is not waiting and every question of the reader's or the checker's are a DX round's
given the same reads, a review's own question text included (asked only where a DX round asks it); a waiting line
no question names gets CPT Studio's own question, added after the DX round's questions, and a waiting line carries
no HELD_WHILE_AGREEING, which says a person decides it. And the never-asked hold applies only in a round made before
the office answered anything - round 1; combine's ``answered``, which studio.jobs reads from the round's context
(R3-CLIN-4) -: in an answered round a waiting line that no question names waits on CPT Studio's own question exactly
as in a DX round, its encounter awaiting the answer.

S2's fourth repair (the lead's decisions after the third repair's re-attack). R4-CLIN-1: a waiting line is a
needs_answer row, so the DX round's fallback applies to it - when no question names it by its affects or a line's own
"question" text, what the reviews that belong to it write on themselves is asked about it (_review_questions): each
such text that is none of the round's questions yet is asked as a question of the checker's naming that waiting line,
after the DX round's questions (one question a text, so two waiting lines whose reviews write the same words are asked
it together), and the never-asked hold counts it as asked. A text the DX round asks already is never folded into that
question, so every question the DX round asks names what it names there (R3-CLIN-3), and the line, if no question names
it, waits on CPT Studio's own question. The reorder of R3-CLIN-3 had lost this fallback: a waiting line whose review
wrote the second check's question on itself, with no id, was asked nothing, the never-asked hold fired, and the line
went to a person with no question for the office to answer. Every line that is not waiting, every question the DX round
asks and every hold are as in a DX round. R4-CLIN-2 (the lens's R4BI-1): the never-asked hold drops only the questions
about the waiting lines it holds, and nothing else (_without_held) - it read the round's questions again from the
final statuses, which also dropped CPT Studio's own question about a D or E line that SECTIONS_UNREAD had moved off
needs_answer, a question the DX round of the same reads asks; a question naming a held line and another line keeps the
other, and the questions kept are numbered again by their places. R4-CLIN-3 (the lead's decision; the build plan's S5
floor under D960's always-ask rule, brought forward): in a round made before any office answer, a time line - its
block's kind as its own block declares it (_timed), never its code - that the DX reading leaves ready or needs_review
waits for the office too, whatever its reviews say and whether or not a review is placed on it: every rule above treats
it as a waiting line - it waits on a question of the round that names it, its own reviews' questions among them, else on
CPT Studio's own question, and in a round that asked the office nothing it goes to a person with DIRECTION_UNASKED
(Clarification 2). A line whose block declares no kind, as written, keeps the unread block's rule (S2's fifth repair,
below), a not_supported or needs_answer line is not moved by it, and an answered round is read as before. No question is
read for its words, so the floor never decides which question is the direction question: a time line no question names
waits on CPT Studio's own question, as every waiting line does (R3-CLIN-3, R3-CLIN-4).

S2's fifth repair (the lead's D1072, the rulings' Clarification 4). R5-CLIN-1: the floor reads the kind from the block
as written - the reader's line's or the missed code's own "anesthesia" value, an object whose "kind" is exactly
_TIME_KIND (_declared_kind) - whether or not the rest of the block reads; it read only blocks anesthesia_block reads, so
a near miss that still declared a time line (one field outside its values) left its line decidable before the office
answered. Such a line waits exactly as the same line with a block that reads - on a question that names it, else on CPT
Studio's own; held for a person with DIRECTION_UNASKED in a round that asked the office nothing - and the unread
block's rule then adds only what it adds to any waiting line: CPT Studio's reason unless the line carries one already
(ANESTHESIA_UNREAD), no block on the row, and what was written kept in the problems. A block that cannot be read at
all - none, no object, an object with no "kind" that is exactly that word - declares no kind, so its line keeps the
unread block's rule alone (a ready one to a person). No code is read, and an answered round is read as before.

S2's sixth repair (the lead's D1088, the rulings' Clarification 5). R6-CLIN-3: CPT Studio's own question for a
waiting line - the one an anesthesia round's waiting rule asks about a waiting line no question names, after the DX
round's questions - is always its own question, naming only that line (_Questions.apart): it never merges into
another question whose words are the same, and no question merges into it. Asked through today's merge, it folded
into a question of the round with the same text - a question of the reader's naming only a diagnosis line, in the
words CPT Studio uses for the waiting line's code, then named the waiting line too, its lines no longer the DX
round's (R3-CLIN-3) - and two waiting lines carrying one code were asked one question. Each now gets a question of
its own in the same words, the page showing each with its own line. Every other question merges as before - the
reader's, the checker's, the reviews' own and the DX round's fallback, CPT Studio's own question about a
needs_answer line of the DX reading among them -, so every round that is not an anesthesia round is combined
exactly as before.

S2's seventh repair (the lead's D1093, the rulings' Clarification 6) narrows that. R7-CLIN-2 with R6-CLIN-3: CPT
Studio's own questions merge only with each other (_Questions.studio, which replaces _Questions.apart). Two
waiting lines of one code are named by ONE question in CPT Studio's words, as before the sixth repair: the page
and the next round show a question's words and codes, never its lines, so two questions in the same words could
not be told apart (R7-CLIN-2). CPT Studio's own question never merges into a coder's question - the reader's,
the checker's, a review's own - and a coder's question never merges into one of CPT Studio's (R6-CLIN-3), so
every question of the reader's or the checker's names what it names in the DX round of the same reads. The DX
round's fallback merges as before (Clarification 3): its question for a line the reader itself lists
needs_answer folds into a question in its words as in the DX round, and when it stands as CPT Studio's own, the
waiting rule's question in the same words names that question's lines and its own together. Every other
question merges as before, so every round that is not an anesthesia round is combined exactly as before.

S2's eighth repair (the lead's D1096, the rulings' Clarification 7). A final answer missing a key its form requires is
never read as nothing there. In an anesthesia round the form is the JSON shape each anesthesia text gives its final
answer, read from the text at import (ANESTHESIA_FORMS), and every key of it this module reads is required, at every
level - the answer's lists, each item of a list of objects, each quote; the reader's document_kind and services_found
and a review's correct_anesthesia are read by nothing, and a line's anesthesia block keeps its own reading
(anesthesia_block), which now also reads a block that lacks one of its fields, or a procedure without its page, as
unread. A key the answer leaves out, or an item that is no object where the form gives one, is a gap (form_gaps), and
the part it is in is read as unread. A gap in the diagnosis part - the reader's diagnoses, the checker's diagnosis
reviews and missed diagnoses, or a key of one of their items - leaves the round's diagnoses unread exactly as unread
sections do (form_reads: combine's sections_read False, and reader_read False when the gap is the reader's - the read
that cannot be read contributes nothing, D-X-134; studio.jobs gives the same to the corrections and the citations). And
a gap anywhere fails the round closed toward a person: every ready line, code or diagnosis, goes to needs_review, and no
other status moves - a waiting line stays waiting, a not_supported line not_supported (S2-CLIN-1) -, each code line
with CPT Studio's own reason, ANSWER_PART_UNREAD, unless it carries one already, each diagnosis line it moves with the
same reason, and each gap named in the round's problems. Applied last, beside the unread block's rule, so no later rule
readies a line it held. A key present with an empty list, or null, is read as before: nothing there. Every round that
is not an anesthesia round is read exactly as before.

S2's ninth repair (the lead's D1103, the rulings' Clarification 8). R9-1: a gap never makes a readable review
disappear. A gap that is the checker's alone, anywhere in its diagnosis part - a missed diagnosis's reason, a quote's
page, one review's question ids, the missed-diagnoses list renamed -, in a round whose diagnosis sections read exactly,
leaves the checker's diagnosis reviews read as written, so the reader's ruling of a D line not_supported no longer
stands whatever the second check says: form_reads gives reader_read False there too, and each D line takes the status
the round's reading of what is there gives it (_unread_status's branch for a read that is not exact, D-X-134's own
"never less review than an exact read gives it") - a reader's not_supported line stays so only where its reviews, at
least one, all say exactly agree, none is unplaced and D-R32-1 holds none of them, else it goes to a person, and every
other D and E line goes to a person, as unread sections send it. The eighth repair read such a gap as the checker's
sections unread, so D-X-134 kept a reader's not_supported diagnosis not_supported though a complete, placed review of
the checker disputed it (disagree, or agree stating correct_status ready, or a review placed nowhere), with no person
to decide it. Where the sections themselves could not be read exactly, D-X-134 reads the round as before, and a gap of
the reader's reads as built; the corrections and the citations read sections_read alone, so none is adopted, and no
quote filed under a D or E line, in a round with a gap in its diagnosis part, as the eighth repair built it. A
not_supported line whose only sign of support was the key the answer left out stays not_supported (R9-3), and a line
whose waiting would rest on a key left out goes to a person, needs_review with the gap named (R9-2): known limits
(Clarification 8). R9-4: each line's anesthesia block key is required like every other key of the form - present,
null still no block -, so a block written under another key, or left out, is a gap, named in the problems in place of
an 'as written' line for that line (it wrote nothing); what the key holds keeps the block's own reading
(anesthesia_block), and a block present that cannot be read keeps the unread block's rule and its 'as written' line
(S2-CLIN-1). R9-5: a value that is neither a list nor null where the form gives a list of objects - a single quote
object, say, which _evidence reads as no quote at all - is a gap (GAP_LIST) wherever it stands, never walked as a list
of one (form_gaps says what each reader makes of it). Every round that is not an anesthesia round is read exactly as
before, and so is every anesthesia answer that carries every key of its form, each list written as a list.

S2's tenth repair (the lead's D1105, the rulings' Clarification 9). R10-1: in an anesthesia round, whether the
diagnosis sections (and the reader's own) were read exactly is read past the gaps (round_reads). A section marker
that cannot be placed only because a named gap took away the line it names - a missed-codes, missed-diagnoses or
diagnoses list left out, renamed or written as no list, an item of one that is no object or whose code is left out
(gap_lines) - is the gap's, already named, never an unplaced marker: it stands where that line's marker would, so it
still repeats nothing and rises (_taken_place). So a gap that is the checker's alone, every other marker placed, reads
as Clarification 8 says even when the reply's analysis names the line the gap took, as a reply written from the
complete answer does; until then such a marker left the sections unread, and D-X-134 kept a reader's not_supported
diagnosis not_supported though a complete, placed review disputed it. Sections that cannot be read for any other
reason read exactly as before (D-X-83, D-X-134). studio.jobs gives the combination and the corrections that one
reading, and the citations read the same (citations' ``taken``: a taken line's section cites under the document).
R10-2: in an anesthesia round every value present in a shape the form does not give its key is a named gap, as a
missing key is, so the round-wide hold of Clarification 7 applies: a list or an object where the form gives a code or
a word, a number for a code or a word (GAP_TEXT), text or a fraction where it gives a whole number (GAP_NUMBER), a
single value where it gives a list of words (GAP_LIST, as R9-5 names one where it gives a list of objects), and a
line's block written as no object (GAP_OBJECT, beside the unread block's own rule). Null still means nothing there,
and a key no reader reads stays unchecked. Never read as another value: a review's stated field so written - a
correct code as a list, an object or a number, a correct status as a list, modifiers as one text - states nothing, as
the field left out does (_said); it stated another value until then, which kept a not_supported line not_supported
though its review agreed and stated correct_status ready of that very code (D-R32-1 (b)). Every other reader reads
such a value as it read it, the gap named beside it, and an item whose code is so written is no line, its marker the
gap's (R10-1).

S2's eleventh repair (the lead's D1108, the rulings' Clarification 10). R11-1: a list a gap broke has lost its places
from the first item the gap took on. In the reader's diagnoses, the checker's missed codes or its missed diagnoses, an
item a named gap took - no object, its code left out or in another shape - may hold several lines (a list inside the
list, a list of codes, one text naming several codes) or push the later items down a place, so a reply written from
the complete answer names lines past the list's end, or lines that are there with another code. A section marker of
that list's letter naming the taken item's line or any later one, that no line places, is the gap's (GapLines.takes,
_taken_place) and stands where that line's marker would, still repeating nothing and rising; until then only the
taken item's own label was, so such a reply's sections read as unread and D-X-134 kept a reader's not_supported
diagnosis not_supported though a complete, placed review disputed it. A marker naming a line before that item, or one
a line places (its label and its code), reads as before; a quote is filed under a line only where its marker's label
and code are that line's (_section_events), and a diagnosis review belongs only to the D line holding its code
(_dx_place; an unplaced one reaches every D and E line, D-X-52) - so reading the sections past a broken list files no
quote and places no review on another line's code. The combination, the corrections and the citations take that one
reading (round_reads, gap_lines). R11-2: "a value in a shape the form does not give it" is every value the form gives
a shape, items included - an item of a list of words (a line's or a missed code's diagnosis_pointers, a review's
correct_diagnosis_pointers, question_ids, modifiers and correct_modifiers, a question's affects, the documentation
problems) that is not text - an object, a list, a number, true or false, or null - is a named gap where it stands
(GAP_TEXT), so Clarification 7's round-wide hold applies; until then the walk read no item of such a list, and a
pointer written as an object left its line ready with no gap named. What reads of it still reads as before: an integer
modifier or id as its decimal string, a question object as the question it writes, a pointer naming no line kept for
the console, a reader that cannot show such an item (a line's modifiers, a question's affects) making the answer
Unreadable. R11-3: the values inside a line's anesthesia block are checked against the shapes the form gives them -
kind, provider and mode text; segments a list of {start, stop} objects of text; add_on_to, date and physical_status
text or null; minutes a whole number or null; procedure null or {quote: text, page: a whole number or null} -: the
block is walked as any object of the form is, so each field it leaves out is a named gap (GAP_KEY; the block's own
reading read such a block as no block, the unread block's rule, and named no gap) and each value in another shape a
gap where it stands. What it holds keeps its own reading (anesthesia_block): minutes written as ASCII digits are
still stored as their number (S2-CLIN-4), now with the gap named; a block that does not read keeps the unread block's
rule and its 'as written' line, the gap named beside them when a shape caused it, and a value of its shape outside its
values (a kind or a mode no value of the form names, a date that is no day) or a key outside the fields leaves the
block unread as before, no gap. Null, an empty list and blank text written as a whole value still mean nothing there,
a marker naming no line (L0, D0) still leaves the sections unread, and Clarification 8's third bullet stands. Every
round that is not an anesthesia round is read exactly as before.

The anesthesia build's S5 (the plan's sections 5 and 6; the lead's D1119). Item 3, ordered modifiers: in an anesthesia
round a review's correct_modifiers is compared with its line's modifiers in order - the claim's order, the pricing
modifier first and physical status last (A8) - not as a multiset (_said's ``ordered``), each item read as before, so the
same modifiers in another order are other modifiers: D-R32-1 holds a ready line an agreeing review states them of, its
second check showing that review and HELD_WHILE_AGREEING its reason ("another ... modifiers"), and such a review is no
carried disagreement (D-R32-6). Every other round compares them as a multiset, as before.
Item 1, the validation holds that are no code list (the plan's section 6; the rulings' "Holds never change a line"):
after every rule above, each line's block that reads is checked (_block_holds) - each segment stops after it starts
and the segments run forward within a day, in order, not overlapping, passing midnight once at most (_times: each time
read as the first moment at or after the one before it); minutes are the sum of the segments; a line paid by anesthesia
time - the kind its block declares, never its code - gives no units and, when ready, minutes, and a line of any other
kind gives no minutes; the block's date, when it gives one, is the round's date of service, when the round has one
(combine's ``service_date``, studio.jobs' _lists_date); and across the round's lines it has not ruled not_supported,
whose blocks read, one primary time line per provider, an add-on naming a listed primary - a line of the round that
reads, is no add-on and is not ruled not_supported - and one code on two providers' time lines with equal minutes. A
ready line whose block fails a check goes to needs_review, CPT Studio's reason the checks' sentences in order (TIMES_*,
TIME_LINE_*, OTHER_LINE_MINUTES, DATE_NOT_THE_SERVICE_DATE, then TWO_PRIMARIES, ADD_ON_*, MINUTES_APART); a line of any
other status keeps it, and no check changes anything else of a line. A block that cannot be read is checked by none of
them (the unread block's rule holds its line). The floor under the always-ask
rule - a ready time line in a round with no office answer held, keyed on the kind its block declares - is S2's, built
in its fourth and fifth repairs (_timed, _declared_kind: such a line waits for the office), and stands.
Item 2, the stated-review hold (the plan's section 5): a review placed on a line whose correct_anesthesia states other
minutes, segments, kind, provider or add_on_to than the line's block that reads - each read as the block's own reading
reads it, null a value where the form gives null a meaning (minutes, add_on_to) - holds a ready line the same way,
CPT Studio's reason naming the fields (STATED_ANESTHESIA), after the block's own sentences; a correct_anesthesia that
is no object can only hold (STATED_ANESTHESIA_UNREAD). Read leniently: left out, null or blank it states nothing, and
it stays out of the form's gap walk (_FORM_UNREAD) - a deviation from Clarification 7's "every key read is required",
recorded for the lead. The second check's details are read for the hold alone; copying them onto the line's second
check is the surfaces' step (the plan's section 7), not built here.

S8's repair (the lead's D1176, the rulings' Clarification 11), after the build's one refutation. L4-1: the floor holds,
besides a time line, every line whose own modifiers carry a pricing modifier that rests on the direction facts - AA,
AD, QK, QX, QY or QZ, as the rulings name them (_priced: letter case, white space and a mark between two modifiers
written as one text aside), whatever kind its block declares and whether or not it reads -, never its code: a no_time
line, a supervision line or an add-on of no time on a guessed pricing modifier was decidable in round 1 until then.
L1-CLIN-1 and L4-2: the floor stands in an answered round too. A line it holds there is released only when every
question of the previous round - the last one coded before it, studio.jobs' reading of it (prior_round, PriorRound) -
that concerns it has an answer: one that named it there (its label, or its code), one that named no line, and one that
named a code line there whose own fields rest on the direction facts (_direction_line: a block of time or of no time,
a block that did not read, a pricing modifier) - any of which may have asked them, read by the questions' ids and
lines, never their words; an answer is the answer to the question of its round it was given for, as recorded with it,
and two questions of one round that cannot be told apart count as answered only when both are. A line a question that
concerns it leaves unanswered waits - needs_answer, CPT Studio's reason DIRECTION_UNANSWERED, on a question that names
it, else on CPT Studio's own (_unanswered) - so a partial answer (the end time alone, a diagnosis alone) never releases
a pricing modifier the office was asked and did not answer; until then any answer released every line. A line waiting
by its own reads waits as before. L4-4: ordered modifiers read the first and the last in place and those between as a
multiset (_said_modifiers) - the texts order the pricing modifier first and the physical status last, and nothing
between them, so two reads that differ only in the informational modifiers' order agree. L4-5: the one-primary check
never counts a line both reads leave not supported - the reader's not_supported line that the second check also rules
not_supported, or leaves unreviewed (_left_not_supported) -, so such a candidate no longer holds the agreed primary
with a sentence neither read asserts. Every round that is not an anesthesia round is read exactly as before.
"""
from __future__ import annotations

import bisect
import json
import math
import re
import unicodedata
from collections import Counter
from datetime import date
from typing import Any, NamedTuple, Optional

from .prompts import (ANESTHESIA_BLOCK, ANESTHESIA_FIELDS, ANESTHESIA_KINDS, ANESTHESIA_PROVIDERS, ANESTHETIC_MODES,
                      CHECKER_MARK, CHECKER_SYSTEM_ANES, CORRECT_ANESTHESIA, DIAGNOSIS_LISTING_KEYS, DX_MARK,
                      DX_MISSED_MARK, DX_REVIEW_MARK, END_MARK, LISTING_KEYS, LISTING_KEYS_ANES, LISTING_KEYS_DX,
                      MISSED_MARK, READER_MARK, READER_SYSTEM_ANES)

READY, NEEDS_ANSWER, NOT_SUPPORTED, NEEDS_REVIEW = 'ready', 'needs_answer', 'not_supported', 'needs_review'
READER_STATUSES = (READY, NEEDS_ANSWER, NOT_SUPPORTED)
MISSED_STATUSES = (READY, NEEDS_ANSWER)  # what the checker is told a missed code's status is (prompts.CHECKER_SYSTEM)
FINAL_STATUSES = (READY, NEEDS_ANSWER, NEEDS_REVIEW, NOT_SUPPORTED)
AGREE, DISAGREE = 'agree', 'disagree'
DOCUMENT_KEY = '_document'
READER_LINE, MISSED_LINE = 'L', 'M'  # the line labels' letters: L1..Ln (the reader's codes), M1..Mk (missed codes)
# CPT Studio's own question for a needs_answer line that no question names (FIX-SPEC 3): the member can always answer.
UNASKED_QUESTION = 'What does the coding review need to know to finish code {code}?'

_CODE_SHAPE = r'(?:[0-9]{4}[0-9FTU]|[A-Z][0-9]{4})'
_CODE = re.compile(_CODE_SHAPE)
_DIGITS = re.compile(r'[0-9]+')
_MARKER = re.compile(rf'(?:#+ )?(LINE|REVIEW|MISSED) ([LM][1-9][0-9]*) (?:\+#?|#\+?)?({_CODE_SHAPE})[ \t\r]*')
# a line that reads like a marker but is not one - led (after any list or emphasis marks) by LINE, REVIEW or MISSED in
# any case and naming a code further on, or naming a line label after one of them anywhere ("**LINE L2 45380**",
# "- REVIEW L1 45385", "Line 2 45380", "Review of 45380:"): it ends the current section, so a citation after it never
# falls to the line before it; prose such as "the first coder missed 2 polyps" ends nothing
_MARKER_LIKE = re.compile(
    rf'^[\s#*>_`~+.()\-0-9]*(?i:line|review|missed)\b.*?(?<![A-Za-z0-9]){_CODE_SHAPE}(?![A-Za-z0-9])'
    r'|(?i:\b(?:line|review|missed)[ \t]*[:#.-]?[ \t]*[lm][0-9])')
# a heading that is not a marker: a line starting with '#' (the instructions' own word for a heading line), or a line
# that is all bold or underlined ("**Summary**")
_HEADING = re.compile(r'[ \t]*#|[ \t]*(\*\*|__)(?=\S).*\S\1:?[ \t\r]*$')
_RULE = re.compile(r'[ \t]*([-*_])[ \t]*(?:\1[ \t]*){2,}\r?')  # a thematic break: ---, ***, ___, - - -
_FENCE = re.compile(r'[ \t]*(`{3,}|~{3,})(.*)')  # a line opening or closing a fenced block (the run, then the rest)
# PostgreSQL text cannot hold NUL, and a lone surrogate cannot be encoded at all
_UNSTORABLE = re.compile('[\x00\ud800-\udfff]')
# the markers each answer writes, and the letter of the lines each names
_ROLE_MARKS = {'reader': {READER_MARK: READER_LINE}, 'checker': {CHECKER_MARK: READER_LINE, MISSED_MARK: MISSED_LINE}}

# Release 3 (R3-7): the diagnosis lines' letters - D1..Dn the reader's diagnoses, E1..Ek the checker's missed ones - and
# the diagnosis shape (QuillMD's): a capital letter, two capital letters or digits, then optionally a dot (read in when
# absent, after the third character) and one to four capital letters or digits
DX_LINE, DX_MISSED_LINE = 'D', 'E'
_DX_SHAPE = r'[A-Z][A-Z0-9]{2}(?:\.?[A-Z0-9]{1,4})?'
_DX_CODE = re.compile(_DX_SHAPE)
# a diagnosis section's marker: a whole line holding exactly DX D<n>, DXREVIEW D<n> or DXMISSED E<k> and a code of the
# diagnosis shape, optionally after a run of '#' and one space (trailing spaces aside), case-sensitive
_DX_MARKER = re.compile(rf'(?:#+ )?({DX_REVIEW_MARK}|{DX_MISSED_MARK}|{DX_MARK}) '
                        rf'([{DX_LINE}{DX_MISSED_LINE}][1-9][0-9]*) ({_DX_SHAPE})[ \t\r]*')
_DX_ROLE_MARKS = {'reader': {DX_MARK: DX_LINE}, 'checker': {DX_REVIEW_MARK: DX_LINE, DX_MISSED_MARK: DX_MISSED_LINE}}
# Release 3 (D-X-83, the lead's decisions-7: the diagnosis section reader fails closed, ending a word-by-word end rule
# that refutation round 2 found both too narrow - a bullet, a letter or a dash before "DX D1" ended nothing,
# C-r2-clinical-0 - and too wide - "DX: D3A.026" read as the label D3, C-r2-repairs-0; built out in refutation round 3,
# whose CHECK found D-X-83's normalizations only partly built). A line is marker-like when, read as written or as
# D-X-83's normalizations leave it (_section_folded), it begins - after a lead (_SECTION_LEAD: anything that is not an
# ASCII letter - white space, emphasis, bullets, dashes, arrows, quote, table and heading marks, brackets, list numbers
# of any script ("1.", "①", "¹", "Ⅱ", "½", "2º") - and at most three list letters with their
# marks: one to four letters before ".", ")" or "]", or one letter or a Roman numeral before ".", ")", "]", ">", ":" or
# a hyphen that no letter or digit follows ("a)", "(a)(i)", "1.a.i.", "I. A.", "xviii.", "b:", "b- "; "A-line" is one
# word, as the fold reads a hyphen)) - with a section's word (_SECTION_WORDS) in any letter case: as a word of its own
# (followed by nothing, by neither a letter, a digit nor a hyphen, or by a hyphen and no letter: "End-stage" and
# "Line-by-line" are prose), jammed to a label or a number ("DXD1", "LINE-L2", "DX1"), or leading a longer word that a
# line label follows ("DXREV D1", "DXMISS E1", "Lines L1 and L2": the marker's shape with its word written another
# way); or with "diagnosis" - DX written out -, any of the section's words after it, then a D or E label, its letter
# written or not, whose number does not go on as a code (R3-7's own end rule, with D-X-83's missing label letter:
# "Diagnosis D2:", "Diagnosis 2:", "Diagnosis review D1"; "Diagnosis: D3A.026", "Diagnosis: D12.5" and "Diagnosis
# E11.9" name a code). _section_folded reads a line as D-X-83's normalizations leave it: compatibility forms folded to
# their letters and digits (a fullwidth or mathematical letter, a circled number), invisible format characters and
# combining marks removed, markup removed ("<b>DX</b>", "\textbf{DX}"), markdown's emphasis and code marks removed
# inside a word too ("**D**X"), and a hyphen between two letters or digits removed - a hyphen joins words, so
# "DX-REVIEW" reads DXREVIEW (refutation round 3's medium) and "End-stage" reads Endstage, prose. Each part of a line
# after another line break (U+2028, U+0085, a lone carriage return: _SECTION_BREAK) is read the same way
# (_section_like_at). Known limits, failing closed: a dotless code that is a label's letter and digits only
# ("Diagnosis: D125") reads as the label it also is, and a count after "diagnosis" ("Diagnosis: 2 polyps") as a
# label's number. Prose, failing open (recorded, refutation round 3): a word before the section's word ("Next, DX
# D1", "Step 2: DX D1", as lane A's reader reads its own markers), a line with no section's word ("D1 K63.5",
# "Second diagnosis: K57.30"), the word's letters apart ("D.X.", "D X") and letters of another script that only look
# like a section's word's ("DХ" with a Cyrillic letter).
_SECTION_WORDS = (DX_REVIEW_MARK, DX_MISSED_MARK, CHECKER_MARK, MISSED_MARK, READER_MARK, DX_MARK, END_MARK)
_SECTION_LEAD = (r'[^A-Za-z]*(?:(?:[A-Za-z]{1,4}[.)\]]'
                 r'|(?:[A-Za-z]|[IVXLCDMivxlcdm]{2,8})(?:[.):\]>]|-(?![A-Za-z0-9])))[^A-Za-z]*){0,3}')
_SECTION_WORD = '|'.join(_SECTION_WORDS)
_SECTION_LABEL = f'[{DX_LINE}{DX_MISSED_LINE}{READER_LINE}{MISSED_LINE}]'
_SECTION_LIKE = re.compile(
    rf'{_SECTION_LEAD}(?:(?i:{_SECTION_WORD})(?:-?(?i:{_SECTION_LABEL})?[0-9]'
    r'|(?![A-Za-z0-9-])|-(?![A-Za-z])'
    rf'|[A-Za-z]*[\W_]*(?i:{_SECTION_LABEL})[0-9]+(?![A-Za-z0-9]|\.[A-Za-z0-9]))'
    rf'|(?i:diagnosis)(?:[\W_]*(?i:{_SECTION_WORD})(?![A-Za-z0-9]))*[\W_]*(?i:[{DX_LINE}{DX_MISSED_LINE}])?[0-9]+'
    r'(?![A-Za-z0-9]|\.[A-Za-z0-9]))')
# what _section_folded removes besides the compatibility forms, format characters and combining marks: markup (a
# tag, "<b>", a command and its braces, "\textbf{", or a character reference, "&nbsp;"), markdown's emphasis and
# code marks, and a hyphen - a dash of any script read as one - joining two letters or digits; an ASCII line
# holding none of their characters reads the same folded (_FOLD_NEEDED)
_FOLD_TAG = re.compile(r'<[^<>\n]*>|\\[A-Za-z]+\*?|[{}]|&#?[A-Za-z0-9]+;')
_FOLD_MARKS = re.compile(r'[*_~`]+')
_FOLD_HYPHEN = re.compile(r'(?<=[A-Za-z0-9])-(?=[A-Za-z0-9])')
_FOLD_NEEDED = re.compile(r'[<*_~`\\{}&-]')
# a line break other than '\n' inside one of an answer's lines (str.splitlines' others); a carriage return that ends
# the line is the '\r\n' pair's and breaks nothing (a marker may end with one)
_SECTION_BREAK = re.compile('\r(?!$)|[\x0b\x0c\x1c-\x1e\x85\u2028\u2029]')
# the order the instructions give each answer's sections (prompts: the reader's code sections, then its diagnosis
# sections, each in its list's order; the checker's reviews, its missed codes, then its diagnosis reviews and its
# missed diagnoses), END last: a marker's place is its kind's place here and its label's number (END's is 0), and an
# answer's places rise - but for the checker's reviews of the reader's lines (_SECTIONS_IN_ANY_ORDER: the instructions
# ask one review per listed line and give them no order, so a kind's labels need only never repeat; refutation round
# 3's narrowing of an over-trigger that could misfile nothing - each section is filed under its own marker's line) -;
# and END follows a diagnosis section (_SECTIONS_NEEDING_END: an answer whose last section is a diagnosis section and
# writes no END after it would file what follows, an overview's quotes, under that D or E line; refutation round 3)
_SECTION_ORDER = {'reader': (READER_MARK, DX_MARK, END_MARK),
                  'checker': (CHECKER_MARK, MISSED_MARK, DX_REVIEW_MARK, DX_MISSED_MARK, END_MARK)}
_SECTIONS_IN_ANY_ORDER = (CHECKER_MARK, DX_REVIEW_MARK)
_SECTIONS_NEEDING_END = (DX_MARK, DX_REVIEW_MARK, DX_MISSED_MARK)
# CPT Studio's own reason, under 'studio_reason' on each D and E line of a round whose diagnosis sections could not be
# read exactly (D-X-83: the decision's words, as a sentence) - a D line the reader ruled not_supported that keeps that
# status there (the lead's D-X-134, _unread_status) included: the sentence says what could not be read, never that the
# line needs a person
SECTIONS_UNREAD = "The reply's diagnosis sections could not be read exactly."
# Release 3.2, fix 1 (D-R32-1; FIX-PLAN.json fix 1): what a review states of the line it belongs to, read only in a round
# coded with ICD-10 on - a code review's four correct_* fields, a diagnosis review's two (_said) - and CPT Studio's own
# reason, under 'studio_reason' on a line D-R32-1 holds while every review of it says exactly agree, which the page shows
# as the line's second check in place of "agrees" (studio.customer.check_json)
STATED = ('correct_code', 'correct_units', 'correct_modifiers', 'correct_status')
DX_STATED = ('correct_code', 'correct_status')
HELD_WHILE_AGREEING = ("The second check's agreement does not settle this code: it listed another status, code, units "
                       "or modifiers for it, or a question in this review concerns it, so this code needs your review.")
# Release 3.2, fix 5 (D-R32-5; D-F-4 as amended by the owner's D461 and D497; FIX-PLAN.json fix 5): what each state of
# the official list's fact of a code says of it for a diagnosis line (list_reading) - every state of
# studio.reference.icd10cm.STATES classified exactly once (tests/test_r3_dx_job.py holds the two equal): it confirms the
# code can be submitted for the date, rejects the code, or leaves it undetermined; 'date_unknown' (no date entered)
# confirms only where every installed release reads the code valid, and a state no reading classifies is undetermined.
# This module never imports the lists: the facts are studio.jobs' to read and to pass in.
LIST_CONFIRMS, LIST_REJECTS, LIST_UNDETERMINED = 'confirms', 'rejects', 'undetermined'
LIST_CONFIRMS_IN_EVERY_RELEASE = 'confirms where every installed release reads it valid'
LIST_STATE_READINGS = {'valid': LIST_CONFIRMS, 'date_unknown': LIST_CONFIRMS_IN_EVERY_RELEASE,
                       'header': LIST_REJECTS, 'not_in_release': LIST_REJECTS, 'not_icd10cm': LIST_REJECTS,
                       'not_a_shape': LIST_REJECTS, 'no_release_for_date': LIST_UNDETERMINED,
                       'not_installed': LIST_UNDETERMINED, 'not_checked': LIST_UNDETERMINED}
# the label studio.jobs' second lookup asks a candidate correction under: no line carries it (D-R32-5 (d))
CORRECTION_LABEL = '{line} correction'
# CPT Studio's own reasons, under 'studio_reason' on a D line D-R32-5 changes, which the page, the reports and the exports
# show before the coding review's reason (studio.customer.diagnosis_json): the code listed on a line that took the second
# check's code; and, on a line held for a list fact with no sentence (a stored lookup missing it), this one - a line held
# for any other fact carries that fact's own sentence
LIST_CORRECTED = ("The coding review listed {listed}, which the official ICD-10-CM list does not accept for this date of "
                  "service; the code shown is the second check's, so it needs your review.")
LIST_NO_FACT = 'The official ICD-10-CM list gave no fact for this code, so it was not checked.'
# The anesthesia build's S2 (ruling R1, the owner's D960; the plan's section 5): CPT Studio's own reason, under
# 'studio_reason', on a line of an anesthesia round whose block is missing or cannot be read (combine with anesthesia) -
# unless the line carries one already - whatever its status (a ready one held, any other kept: S2-CLIN-1), and the entry
# the round's problems keep of what it wrote, the block's JSON as written ('null' for none)
ANESTHESIA_UNREAD = "The reply's anesthesia details for this line are missing or could not be read."
ANESTHESIA_WRITTEN = '{line} {code} anesthesia details as written: {written}'
# S2's second clinical refutation (R2-CLIN-1, R2-CLIN-2; the lead's Clarification 2, "waiting stays waiting"): CPT
# Studio's own reason, under 'studio_reason', on a line of an anesthesia round that waits for the office's answer
# (_waiting) in a round that asked the office nothing - no question of the reader's or the checker's (_CODERS, the
# sources a question of theirs is stored under) - so the line goes to a person: the direction facts were never asked in
# it (ruling R3 (e): never read from the record, the office's answers alone). S2's third clinical re-attack
# (R3-CLIN-4; the lead's D1057): only in a round made before the office answered anything (combine's ``answered``
# False, round 1); an answered round's waiting line no question names waits on CPT Studio's own question instead
DIRECTION_UNASKED = ("This code waits for the office's answer, but this coding review asked the office nothing: who "
                     "personally performed, directed or supervised the anesthesia, the most cases directed at once, "
                     "whether every condition of medical direction was met and any trainee's part were never asked in "
                     "it, so this code needs your review.")
_CODERS = ('reader', 'checker')
# S2's fourth repair, R4-CLIN-3 (the lead's decision; the plan's S5 floor, brought forward): the kind of a line paid by
# anesthesia time as its own block declares it (prompts.ANESTHESIA_KINDS) - the floor keys on it, never on a code -
# checked against the contract at import, so the floor can never key on a kind the texts do not give
_TIME_KIND = 'time'
if _TIME_KIND not in ANESTHESIA_KINDS:
    raise AssertionError(f'the anesthesia contract gives no kind {_TIME_KIND!r}: the floor would read nothing')
# S8's repair, L4-1 (the lead's D1176 (2), the rulings' Clarification 11): the pricing modifiers that rest on the
# direction facts, as the rulings name them - the floor reads a line's own modifiers for one of them (_priced), never
# its code, and reads no other list of words -, a mark between two modifiers written as one text, and the kinds of a
# line apart from the anesthetic's time: a qualifying circumstance and a line reported apart, which (their modifiers
# carrying no pricing modifier) no question about them asks the direction facts for (_direction_line) - checked against
# the contract at import, so the reading can never key on a kind the texts do not give
PRICING_MODIFIERS = ('AA', 'AD', 'QK', 'QX', 'QY', 'QZ')
_MODIFIER_PARTS = re.compile('[^0-9A-Za-z]+')
_NO_TIME_KIND = 'no_time'
_APART_KINDS = tuple(kind for kind in ANESTHESIA_KINDS if kind not in (_TIME_KIND, _NO_TIME_KIND))
if _NO_TIME_KIND not in ANESTHESIA_KINDS or not _APART_KINDS:
    raise AssertionError('the anesthesia contract gives no kind of no time, or none apart from the anesthetic')
# S8's repair, L1-CLIN-1 and L4-2 (the lead's D1176 (1), the rulings' Clarification 11): CPT Studio's own reason on a
# line the floor keeps waiting in an answered round, a question of the previous round that concerns it unanswered
# (_unanswered) - the office's partial answer, said as what the code knows: not which question, nor its words
DIRECTION_UNANSWERED = ("This code waits for the office's answer: the office has not answered every question the last "
                        "coding review asked about it, or that may ask who personally performed, directed or "
                        "supervised the anesthesia, the most cases directed at once, whether every condition of "
                        "medical direction was met and any trainee's part.")
_LINE_LABEL = re.compile(f'{READER_LINE}[1-9][0-9]*')  # an add-on's primary: a reader line's label
_CLOCK = re.compile('(?:[01][0-9]|2[0-3]):[0-5][0-9]')  # a segment's start or stop, HH:MM
_ISO_DAY = re.compile('[0-9]{4}-[0-9]{2}-[0-9]{2}')  # the block's date, YYYY-MM-DD
# The anesthesia build's S5, item 1 (the plan's section 6, the validation holds that are no code list; the rulings'
# "Holds never change a line"): CPT Studio's own reasons, under 'studio_reason', on a ready line of an anesthesia round
# that its block's checks hold (_block_holds) - each a fact of what the reply wrote, in plain words, saying no more than
# the code knows, never a coding or payer rule; a line held for several carries each sentence, in the order the checks
# run, as its one reason. The times are read as _times reads them: a stop at its start is no stop after it; segments
# that need a day or more to run forward overlap or are out of order, or pass midnight more than once
TIMES_STOP_AT_START = "This line's time segment {start} to {stop} does not stop after it starts."
TIMES_OUT_OF_ORDER = "This line's time segments overlap, are out of order or span a day or more."
TIMES_NO_SEGMENTS = "This line gives anesthesia minutes ({minutes}) but no time segments."
TIMES_NOT_THE_SUM = "This line's anesthesia minutes ({minutes}) are not the sum of its time segments ({total} minutes)."
TIME_LINE_UNITS = "This line is paid by anesthesia time but gives units ({units}), where a time line gives minutes."
TIME_LINE_NO_MINUTES = 'This line is paid by anesthesia time but gives no minutes.'
OTHER_LINE_MINUTES = 'This line is not paid by anesthesia time but gives minutes ({minutes}).'
DATE_NOT_THE_SERVICE_DATE = "This line's anesthesia date ({date}) is not the date of service ({service})."
# and the checks across the round's lines (the same plan's section 6), each read among the lines the round has not
# ruled not supported whose blocks read: one primary time line per provider, an add-on naming a listed primary, and one
# code on two providers' time lines with equal minutes
TWO_PRIMARIES = 'This line and {others} are each a primary anesthesia time line for the same provider ({provider}).'
ADD_ON_NO_LINE = 'This line is an add-on to {primary}, but the round lists no line {primary}.'
ADD_ON_TO_AN_ADD_ON = 'This line is an add-on to {primary}, which is an add-on itself.'
ADD_ON_TO_UNREAD = "This line is an add-on to {primary}, whose anesthesia details could not be read."
ADD_ON_TO_NOT_SUPPORTED = 'This line is an add-on to {primary}, which the round rules not supported.'
MINUTES_APART = 'Code {code} is on the time lines of different providers ({lines}) with different minutes ({minutes}).'
_DAY_MINUTES = 24 * 60  # the clock's day: a segment's times carry no date of their own
# The anesthesia build's S5, item 2 (the plan's section 5: "a review that states different minutes, segments, kind,
# provider or add_on_to holds a ready line"): CPT Studio's own reason on a ready line a review placed on it states other
# anesthesia details of (_stated_holds) - the fields it states otherwise, named in the form's order - or whose stated
# details cannot be read at all; each field's name as the sentence gives it
STATED_ANESTHESIA = 'The second check gave other anesthesia details for this line: {fields}.'
STATED_ANESTHESIA_UNREAD = "The second check's anesthesia details for this line could not be read."
_STATED_ANESTHESIA = (('minutes', 'its minutes'), ('segments', 'its time segments'), ('kind', 'its kind'),
                      ('provider', 'its provider'), ('add_on_to', 'the line it is an add-on to'))
_STATED_NULLABLE = ('minutes', 'add_on_to')  # where the form gives null a meaning: no minutes, no primary
if not {field for field, _name in _STATED_ANESTHESIA} | set(_STATED_NULLABLE) <= set(ANESTHESIA_FIELDS):
    raise AssertionError('the stated-review hold names a field the anesthesia contract does not give')
# S2's eighth repair (the lead's D1096, the rulings' Clarification 7; module docstring): the form each anesthesia text
# gives its final answer - from 'Use this shape:' to the paragraph after it, read as JSON at import, found exactly once
# in each text or the import fails -, so a key the form requires is read from the text the coder is sent and never
# written here a second time; the keys of it no reader reads (the reader's document_kind and services_found, a
# review's correct_anesthesia, which is not read at this revision) left out of the gaps, and each line's anesthesia
# block, whose key is required like any other (present; null still no block: S2's ninth repair, R9-4, the lead's
# D1103, the rulings' Clarification 8 - the block key was left out of the gaps until then, so a block written under
# another key read as no block, unnamed) while what it holds keeps its own reading (anesthesia_block) - and, S2's
# eleventh repair (R11-3, the lead's D1108, the rulings' Clarification 10), is walked as any object of the form is,
# each field required and each value in the shape the form gives it (it was never walked until then, so a field left
# out, or minutes written as text, named no gap); the
# lists of the diagnosis part, a gap in which leaves the round's diagnoses unread; CPT Studio's own reason on a line of
# a round with a gap - what could not be read, never that the line needs a person (as SECTIONS_UNREAD and
# ANESTHESIA_UNREAD say it) -; and what the round's problems keep of each gap, naming the answer as the office is told
# of it ('the coding review', 'the second check'): a key left out, an item that is no object, and (the ninth repair,
# R9-5) a value that is neither a list nor null where the form gives a list of objects; and (the tenth repair, R10-2,
# the lead's D1105, the rulings' Clarification 9) any value present in a shape the form does not give its key - a
# list or an object where it gives a code or a word, a single value where it gives a list (of objects or of words), a
# number for a code or a word, text where it gives a whole number, no object where it gives a line's block (or a
# block's procedure) - its items (the eleventh repair, R11-2: an item of a list of words that is not text) and a
# block's own values (R11-3) among them. The anesthesia build's S5, item 2: a review's correct_anesthesia is now read,
# by the stated-review hold alone (_stated_holds), and stays out of the gaps on purpose - read leniently, as a
# correct_* field of a DX round is (_said): left out, null or blank it states nothing, and a value it cannot read can
# only hold its line; making it a key the walk requires (a review leaving it out holding the whole round) is not built
# here and is left to the lead's decision
_FORM_LEAD = 'Use this shape:\n\n'
_FORM_UNREAD = ('document_kind', 'services_found', CORRECT_ANESTHESIA)
_UNWRITTEN = object()  # a key an answer left out (R9-4): no value a parsed answer can hold
_DIAGNOSIS_PART = ('diagnoses', 'diagnosis_reviews', 'missed_diagnoses')
ANSWER_PART_UNREAD = "Part of the reply's final answer is missing, so it could not be read in full."
GAP_KEY = 'The {answer} final answer as written has no "{key}"{where}.'
GAP_OBJECT = 'The {answer} final answer as written has no object at {where}.'
GAP_LIST = 'The {answer} final answer as written has no list at {where}.'
GAP_TEXT = 'The {answer} final answer as written has no text at {where}.'
GAP_NUMBER = 'The {answer} final answer as written has no whole number at {where}.'
_ANSWERS = {'reader': "coding review's", 'checker': "second check's"}


# The CPT book's marks before a code: "+" an add-on, "#" a resequenced code, at most one of each, in either order.
_BOOK_MARKS = re.compile(rf'(?:\+#?|#\+?)({_CODE_SHAPE})')


def _written_code(value: object) -> object:
    """A code as Fable wrote it, with the CPT book's marks read as the code they mark: "+22614" is 22614 and "#+22853"
    is 22853 (owner direction 2026-11-22, D390: nothing in CPT Studio may drop a code Fable writes, and spine and joint
    cases are built on add-on codes, some of them resequenced). A lossless conversion of the shape in the sense of
    FIX-SPEC-2 section 2, the code itself saying what the mark says; everything else is returned exactly as written, so
    the rest of that section stands - on a code line, white space, lower case, a mark with a space after it or repeated,
    another symbol, or a code joined to a modifier ("22614-62") still make the answer unreadable rather than altered or
    guessed (a review's code, a correction and a target are kept as written and matched as before).

    Read wherever an answer names a code - a code line, a missed code, a review's code, the checker's correction, a
    question's target and a section marker - so a marked line and a marked review of it agree (refutation N2-1-1..4).
    A round stored before this reading is read again whenever a page shows it, so the release that installs it must
    find no stored round holding a marked code: on cpt.quillmd.com there was none (read-only, 2026-11-22: 0 of 8
    rounds), and that release's pre-app check reads it again before its switch and stops if one appears (refutation
    N3-1-1). Plumbing only - it decides no code (D358)."""
    if isinstance(value, str):
        marked = _BOOK_MARKS.fullmatch(value)
        if marked:
            return marked.group(1)
    return value


class Unreadable(Exception):
    """The answer holds no final JSON this step can show; the message says what was missing (for the operator)."""


def message_text(message: object) -> str:
    """The message's text blocks joined in order (the analysis and the final JSON)."""
    return ''.join(block['text'] for block in _blocks(message)
                   if block.get('type') == 'text' and isinstance(block.get('text'), str))


# --- the final answer -----------------------------------------------------------------------------------------------

class _Block(NamedTuple):
    start: int  # where its opening fence starts
    body: int  # where its content starts: the line after the opening fence
    end: int  # where its content ends: the closing fence's line, or the end of the text
    after: int  # where the text after it starts: after the closing fence's line


def _fenced_blocks(text: str) -> list[_Block]:
    """The text's fenced blocks, in order (module docstring)."""
    blocks, opened, offset = [], None, 0
    for line in text.split('\n'):
        start, offset = offset, offset + len(line) + 1
        fence = _FENCE.fullmatch(line)
        if fence is None:
            continue
        run, rest = fence.group(1), fence.group(2)
        if opened is None:
            if run[0] == '`' and '`' in rest:
                continue  # a backtick fence's info string holds no backtick: this is inline code, not a fence
            opened = (start + fence.start(1), run[0], len(run), min(offset, len(text)))
        elif run[0] == opened[1] and len(run) >= opened[2] and not rest.strip():
            blocks.append(_Block(opened[0], opened[3], start, min(offset, len(text))))
            opened = None
    if opened is not None:
        blocks.append(_Block(opened[0], opened[3], len(text), len(text)))
    return blocks


def _strict_object(pairs: list) -> dict:
    keys = [key for key, _ in pairs]
    if len(set(keys)) != len(keys):
        raise ValueError('an object repeats a key')
    return dict(pairs)


def _no_constant(name: str):
    raise ValueError(f'{name} is not JSON')


def _finite(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError('a number too large to be finite')
    return value


def _unstorable(value: object) -> bool:
    """Whether a key or a string anywhere in ``value`` holds a character the database cannot store."""
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            if _UNSTORABLE.search(item):
                return True
        elif isinstance(item, dict):
            stack.extend(item)
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
    return False


def _loads(text: str) -> tuple[bool, object]:
    """(True, the value) when ``text`` is strict JSON (module docstring), else (False, None)."""
    try:
        value = json.loads(text, object_pairs_hook=_strict_object, parse_constant=_no_constant, parse_float=_finite)
    except (ValueError, RecursionError):  # RecursionError: nesting deeper than the parser allows
        return False, None
    return (False, None) if _unstorable(value) else (True, value)


def final_answer(text: str) -> Optional[tuple[object, int]]:
    """(the final answer, where it starts in ``text``: its block's opening fence, or its widest span's "{"), or None
    when the text holds none this step can read (module docstring)."""
    blocks = _fenced_blocks(text)
    last = blocks[-1] if blocks else None
    if last is not None:
        if '{' in text[last.after:]:
            return None  # what follows the last fenced block could be the final answer: the code cannot tell
        parsed, value = _loads(text[last.body:last.end])
        if parsed:
            return value, last.start
    first, final = text.find('{'), text.rfind('}')
    if first != -1 and final > first and (last is None or final >= last.start):
        parsed, value = _loads(text[first:final + 1])
        if parsed:
            return value, first
    return None


def last_json(text: str) -> object:
    """The final answer (FIX-SPEC-2 section 1), or None. Never an earlier fenced block."""
    found = final_answer(text)
    return found[0] if found is not None else None


def read_reader(message: object) -> dict:
    """The reader's final JSON object, as it was written; Unreadable when it cannot be shown (module docstring)."""
    parsed = _final_object(message, 'reader')
    if not isinstance(parsed.get('codes'), list):
        raise Unreadable('the reader result has no list of codes')
    _reader_lines(parsed)
    _asked(parsed, 'reader')
    return parsed


def read_checker(message: object) -> dict:
    """The checker's final JSON object, as it was written; Unreadable when it cannot be shown."""
    parsed = _final_object(message, 'checker')
    if not isinstance(parsed.get('reviews'), list):
        raise Unreadable('the checker result has no list of reviews')
    missed = parsed.get('missed_codes')
    if missed is not None and not isinstance(missed, list):
        raise Unreadable('the checker result lists its missed codes in something other than a list')
    for item in parsed['reviews']:
        _review(item)
    _missed_lines(parsed)
    _asked(parsed, 'checker')
    return parsed


def listing(reader: dict, *, diagnoses: bool = False, anesthesia: bool = False) -> dict[str, list[dict]]:
    """What the checker is given of the reader's answer (FIX-SPEC 1; D370): {'lines': each reader line's line, code,
    units, modifiers and status as the customer is shown them, the ids it names (question_ids, as read: the id of each
    question object it writes among them) and - only when it wrote one without an id, as in today's shape - its own
    question text; 'questions': the reader's top-level questions, each {'id' (as read, or None), 'question',
    'affects'}, then every question a line defines on itself with an id, {'id', 'question', 'affects': the lines it is
    written on} - one entry for one id and text (folded), so a question is never listed twice}.

    With ``diagnoses`` (a round coded with ICD-10 on, release 3, R3-6): each line also carries its diagnosis_pointers
    exactly as the reader wrote them ([] when it wrote none), and 'diagnoses' lists the reader's diagnosis lines (their
    line, code as read, status as written, question ids, and a question text written without an id), the questions they
    define on themselves with an id joining 'questions' after the code lines'; and, from release 3.2 (fix 2's second
    half, D-R32-T3 (b)), 'problems': the reader's documentation problems as combine reads them (_problems), which the
    checker's user text gives after the questions.

    With ``anesthesia`` (ruling R1, the anesthesia build's S2: a round marked 'anesthesia@1', whose diagnoses are read
    too): each line also carries its anesthesia block exactly as the reader wrote it, under ANESTHESIA_BLOCK
    (LISTING_KEYS_ANES; None when it wrote none) - the plan's section 5, so the checker checks times, providers and modes
    against the reader's own; without it every listing is what it was."""
    questions, listed_by = [], {}
    for asked in _asked(reader, 'reader'):
        questions.append({'id': asked.id, 'question': asked.text, 'affects': asked.affects})
        if asked.id is not None:
            listed_by.setdefault((_key(asked.id), _folded(asked.text)), questions[-1])

    def own_questions(line):  # the questions a line defines on itself, with their ids
        for item in line['asked']:
            if item.id is None:
                continue
            entry = listed_by.get((_key(item.id), _folded(item.text)))
            if entry is None:
                entry = listed_by[(_key(item.id), _folded(item.text))] = {'id': item.id, 'question': item.text,
                                                                           'affects': []}
                questions.append(entry)
            if line['line'] not in entry['affects']:
                entry['affects'].append(line['line'])

    lines, keys = [], LISTING_KEYS_ANES if anesthesia else LISTING_KEYS_DX if diagnoses else LISTING_KEYS
    for line, item in zip(_reader_lines(reader), reader.get('codes') or ()):
        values = {**line, 'status': line['listed_status'], 'question_ids': line['refs'].ids,
                  'diagnosis_pointers': item.get('diagnosis_pointers', []), ANESTHESIA_BLOCK: item.get(ANESTHESIA_BLOCK)}
        listed = {key: values[key] for key in keys}
        own = [entry.text for entry in line['asked'] if entry.id is None]
        if own:
            listed['question'] = _question_text(own)
        lines.append(listed)
        own_questions(line)
    out = {'lines': lines, 'questions': questions}
    if diagnoses:
        out['diagnoses'] = []
        for line in _dx_lines(reader, 'diagnoses', DX_LINE)[0]:
            values = {'line': line['line'], 'code': line['code'], 'status': line['listed_status'],
                      'question_ids': line['refs'].ids}
            listed = {key: values[key] for key in DIAGNOSIS_LISTING_KEYS}
            own = [entry.text for entry in line['asked'] if entry.id is None]
            if own:
                listed['question'] = _question_text(own)
            out['diagnoses'].append(listed)
            own_questions(line)
        # release 3.2 (D-R32-T3 (b)): for the checker's text; the listing without diagnoses has none (D-X-41)
        out['problems'] = _problems(reader.get('documentation_problems'))
    return out


# --- the combination --------------------------------------------------------------------------------------------------

def combine(reader: dict, checker: dict, *, diagnoses: bool = False, sections_read: bool = True,
            reader_read: bool = False, anesthesia: bool = False, answered: bool = False,
            service_date: Optional[date] = None, prior: Optional[PriorRound] = None) -> dict[str, list]:
    """{'codes', 'questions', 'problems'} of a round from the two parsed results (module docstring). With ``diagnoses``
    (a round coded with ICD-10 on, release 3, R3-7): also 'diagnoses' - the D rows, then the E rows -, each code row's
    pointers as written, questions over code and diagnosis lines alike, and the JSON text of every diagnosis item that
    cannot be read after the documentation problems. The code lines' combination is release 2's either way, but for
    release 3.2's D-R32-1 and D-R32-6 with ``diagnoses`` (module docstring: a line held, or moved from not_supported,
    for what a review of it states, a question naming it, or it or a review of it asking one; a ready line held only
    by a disagreement its diagnosis disputes already carry, ready again): a diagnosis review never reaches a code line
    otherwise, nor a code review a diagnosis line (D-X-52).

    ``sections_read`` (D-X-83): whether the round's diagnosis sections could be read exactly - studio.jobs passes
    diagnosis_sections_read of the round's two messages - and ``reader_read`` whether the reader's own answer could
    (reader_sections_read; read only when ``sections_read`` is False, and False unless the caller says so: a reader's
    ruling is never taken as read on no word of it). When they could not, each D and E row's status is
    _unread_status's (the lead's D-X-134: a D line the reader ruled not_supported stays not_supported when its answer
    read exactly, and is what the round read exactly makes it when it did not; every other D and E row is
    needs_review), with CPT Studio's reason under 'studio_reason' (SECTIONS_UNREAD) beside the reader's reason and the
    second check, which are kept as read; codes, questions and problems are those the round reads either way.

    ``anesthesia`` (ruling R1, the anesthesia build's S2: a round marked 'anesthesia@1', studio.jobs passes the round's
    own mark): each code row - the reader's lines and the checker's missed codes - also carries its block under
    ANESTHESIA_BLOCK, as anesthesia_block reads it from that line's own item: the precedent of the pointers copied onto
    the rows above, read leniently as the diagnoses are. A block missing, or one that cannot be read - no object, a key
    outside the plan's fields, a field outside its values -, leaves None there; a ready line goes to needs_review, and a
    line of any other status keeps it (S2's clinical refutation, S2-CLIN-1: a needs_answer line stays needs_answer, its
    question still to be answered, and a not_supported line stays not_supported, so the encounter's state and the
    decisions a member may record are those of the same line with a block that reads); each such line carries CPT
    Studio's own reason (ANESTHESIA_UNREAD, under 'studio_reason' unless the line carries one already, as a line D-R32-1
    held does) and keeps what was written in the round's problems (ANESTHESIA_WRITTEN, after the diagnoses'): it never
    makes the answer Unreadable, and it changes nothing else of the line - its code, units, modifiers, reason, quotes,
    question and second check are as without it. Applied last, so no later rule readies a line it held. Without it a
    block is never read, and every row is what it was. The anesthesia build's S6 (the plan's section 5): a reader
    line's second check also carries, under ANESTHESIA_BLOCK, the anesthesia details the review it shows states
    (correct_anesthesia), as anesthesia_block reads a line's block - None where that review states none that reads
    whole -, as its pointers are carried; nothing reads them but the page (studio.customer), so every status, reason,
    question and hold is as without them.

    ``anesthesia`` also keeps waiting lines waiting (S2's second clinical refutation, R2-CLIN-1 and R2-CLIN-2; the
    lead's Clarification 2; module docstring): a reader line listed needs_answer, a reader line a review that belongs
    to it marks correct_status needs_answer and a missed code listed needs_answer are needs_answer whatever the second
    check says - set before the questions are read, so one no question names gets CPT Studio's own question, and no
    later hold moves it - each with its second check as read; in a round that asked the office nothing (no question of
    the reader's or the checker's), they are needs_review with DIRECTION_UNASKED instead, and the round's questions are
    read again without them. A block that cannot be read keeps a line's reason (the first CPT Studio gives it) and is
    kept in the problems. S2's third clinical re-attack (R3-CLIN-3): the waiting rule is applied after every rule
    above, the round first read exactly as a DX round reads it - so its diagnoses, every line that is not waiting and
    every question of the reader's or the checker's are a DX round's given the same reads, and asked_about's lines are
    the lines its holds read as asked; only the waiting lines' statuses and reasons differ, a waiting line no question
    names asked about by CPT Studio's own question, after the DX round's questions. ``answered`` (R3-CLIN-4, read only
    with ``anesthesia``): whether the office had answered anything when the round was made - studio.jobs passes whether
    the round's context holds an office answer -; the never-asked hold applies only when it had not (round 1), and in
    an answered round a waiting line no question names waits on CPT Studio's own question, as in a DX round. S2's
    fourth repair, R4-CLIN-1: a waiting line is a needs_answer row, so the DX round's fallback applies to it - what the
    reviews that belong to it write on themselves, when no question names it by its affects or a line's own "question"
    text and the text is none of the round's questions yet, is asked about it as a question of the checker's, after the
    DX round's questions (_review_questions), and the never-asked hold counts it as asked; a text the DX round asks
    already is never folded into that question. R4-CLIN-2: the never-asked hold drops only the questions about the
    lines it holds (_without_held), never reading the questions again - so a D or E line ``sections_read`` False moved
    off needs_answer keeps the question the DX round of the same reads asks about it. R4-CLIN-3 (the build plan's S5
    floor): with ``answered`` False, a time line (_timed: the kind its own block declares, never its code) that the DX
    reading leaves ready or needs_review waits as a waiting line does - on a question that names it, else on CPT
    Studio's own; held for a person with DIRECTION_UNASKED in a round that asked the office nothing. S2's fifth repair,
    R5-CLIN-1 (Clarification 4): that kind is read from the block as written (_declared_kind), whether or not the rest
    of the block reads, so a near miss that declares a time line waits as one that reads does, its unread block's reason
    and problem beside it; a block that cannot be read at all declares no kind and keeps the unread block's rule.
    S2's sixth repair, R6-CLIN-3 (Clarification 5): CPT Studio's own question for a waiting line no question names is
    always its own, naming only that line (_Questions.apart) - never folded into a question with the same words, and
    none folded into it. S2's seventh repair narrows that, R7-CLIN-2 with R6-CLIN-3 (Clarification 6): CPT Studio's
    own questions merge only with each other (_Questions.studio) - one question in CPT Studio's words names every
    waiting line of its code that no question names, as before the sixth repair -, never with a question of the
    reader's or the checker's, in either direction.

    S2's eighth repair (the lead's D1096, the rulings' Clarification 7; module docstring), with ``anesthesia`` alone: a
    final answer that lacks a key its form requires is read as that part unread, never as nothing there (form_gaps). A
    gap in the diagnosis part reads the round's diagnoses as unread sections do (form_reads: ``sections_read`` False,
    ``reader_read`` False when the gap is the reader's); and a gap anywhere sends every ready line, code or diagnosis,
    to needs_review - no other status moves -, each code line with ANSWER_PART_UNREAD unless it carries a reason, each
    diagnosis line it moves with the same, and each gap in the problems, last. A key present with an empty list, or
    null, is read as before.

    S2's ninth repair (the lead's D1103, the rulings' Clarification 8; module docstring), with ``anesthesia`` alone:
    a gap that is the checker's alone in its diagnosis part, in a round whose sections read exactly, erases none of its
    reviews that read - form_reads gives ``reader_read`` False there, so each D line takes the status the round's
    reading of what is there gives it (_unread_status), never less review (R9-1); each line's block key is required, so
    a block written under another key, or left out, is a gap, named in place of its 'as written' line (R9-4); and a
    value that is neither a list nor null where the form gives a list of objects is a gap (R9-5).

    S2's tenth repair (the lead's D1105, the rulings' Clarification 9; module docstring), with ``anesthesia`` alone:
    every value present in a shape the form does not give its key is a gap, as a missing key is (R10-2: form_gaps),
    and what a review states of its line so written states nothing (_said), never another value; ``sections_read`` and
    ``reader_read`` are those studio.jobs reads past the gaps (R10-1: round_reads).

    S2's eleventh repair (the lead's D1108, the rulings' Clarification 10; module docstring), with ``anesthesia`` alone:
    studio.jobs reads the sections past a list a gap broke from the first item it took on (R11-1: round_reads,
    GapLines.takes); and an item of a list of words that is not text is a gap where it stands (R11-2: form_gaps), what
    reads of it read as before, as is a field a line's block leaves out or a value of it in another shape (R11-3), the
    block keeping its own reading.

    The anesthesia build's S5 (module docstring), with ``anesthesia`` alone: a review's correct_modifiers is compared
    with its line's in order, not as a multiset (item 3); and each line's block is checked (_block_holds, item 1) - a
    ready line whose block fails a check goes to needs_review with CPT Studio's reason, the check's sentences, and
    nothing else of it changes -, as is a ready line a review placed on it states other minutes, segments, kind,
    provider or add_on_to of (_stated_holds, item 2). ``service_date`` (read only with ``anesthesia``): the round's date
    of service, a date or None - studio.jobs passes _lists_date's - which a block's date is checked against.

    S8's repair (the lead's D1176, the rulings' Clarification 11; module docstring), with ``anesthesia`` alone: the
    floor holds every line whose own modifiers carry a pricing modifier that rests on the direction facts, as a time
    line (L4-1: _priced); in a round with ``answered``, a line the floor holds waits, with DIRECTION_UNANSWERED, while a
    question of the previous round that concerns it has no answer (L1-CLIN-1, L4-2: _unanswered) - ``prior``, that
    round as studio.jobs reads it (prior_round), which it gives every answered anesthesia round; None, as for a caller
    that read no previous round, releases them as before, and a PriorRound whose questions could not be read holds every
    one -; ordered modifiers agree on the same first and last modifier and the same ones between in any order (L4-4);
    and the one-primary check never counts a line both reads leave not supported (L4-5: _left_not_supported)."""
    return _combination(reader, checker, diagnoses=diagnoses, sections_read=sections_read, reader_read=reader_read,
                        anesthesia=anesthesia, answered=answered, service_date=service_date, prior=prior)[0]


def asked_about(reader: dict, checker: dict) -> list[str]:
    """The labels of the lines the reader listed - code and diagnosis lines, in the round's order - that a round coded
    with ICD-10 on asks about (release 3.2, D-R32-5 (b) as amended by the final fix's refutation, the lead's D519: "a
    correction is never adopted on a line the round asks about"): those combine's hold reads as asked (asks(), D-R32-1
    (a)) - a question of the round naming the line or naming no line, the line's own reference, a review of it asking
    - whatever their status, the sections read or not (asks() reads neither). Computed by combine's own code from the
    round's two parsed answers, so the hold and the adoption read the round alike; the round's stored questions cannot
    say a line's own reference that names no question, nor which review names a question whose lines are empty. Never
    stored: studio.jobs gives it to diagnosis_corrections and checked_diagnoses. An anesthesia round's combination
    reads the round as this does: its waiting rule is applied after the hold (S2's third clinical re-attack,
    R3-CLIN-3), so combine with ``anesthesia`` holds exactly the lines this gives and attributes every question as
    this does."""
    return _combination(reader, checker, diagnoses=True)[1]


def _combination(reader: dict, checker: dict, *, diagnoses: bool, sections_read: bool = True,
                 reader_read: bool = False, anesthesia: bool = False, answered: bool = False,
                 service_date: Optional[date] = None, prior: Optional[PriorRound] = None) -> tuple[dict, list]:
    """(combine's dict, the labels asked_about gives - none without ``diagnoses``): combine's body, so that the lines
    the round asks about are read where the hold reads them."""
    # S2's eighth repair (the lead's D1096, the rulings' Clarification 7): in an anesthesia round the keys its form
    # requires that either answer leaves out, read before anything else - a gap in the diagnosis part reads the round's
    # diagnoses as unread sections do (form_reads), and the last step below holds the round's ready lines
    gaps = form_gaps(reader, checker) if anesthesia else []
    if gaps:
        sections_read, reader_read = form_reads(reader, checker, sections_read, reader_read, gaps)
    lines, missed = _reader_lines(reader), _missed_lines(checker)
    by_label = {line['line']: line for line in lines}
    every = lines + missed
    matched: dict[str, list[dict]] = {label: [] for label in by_label}
    reached = dict.fromkeys(by_label, 0)  # the unmatched reviews that reach each reader line by naming it or its code
    unplaced = 0  # the unmatched reviews placed nowhere: each reaches every line
    about = []  # (each review, the lines a question it names by id is about: its line, or the lines it reaches)
    for item in checker.get('reviews') or ():
        review = _review(item)
        if diagnoses and 'correct_diagnosis_pointers' in item:  # release 3: for the line's second check, as written
            review['pointers'] = item['correct_diagnosis_pointers']
        if anesthesia:  # the anesthesia build's S6 (the plan's section 5): the anesthesia details a review states, as
            # anesthesia_block reads a line's - None for none it states that read whole -, stored on its line's second
            # check by _second_check when it is the review shown, as the pointers are; read for nothing else
            review[ANESTHESIA_BLOCK] = anesthesia_block(item.get(CORRECT_ANESTHESIA))
        label, hits = _placement(review, by_label, every)
        if label is not None:
            if diagnoses:  # release 3.2 (D-R32-1): what it states of its line, beside its verdict
                review['said'] = _said(item, by_label[label], STATED,  # S2's tenth repair (R10-2): shapes read
                                       shapes=_STATED_FORMS['reviews'] if anesthesia else None,
                                       ordered=anesthesia)  # the anesthesia build's S5, item 3: modifiers in order
            matched[label].append(review)
        elif hits:
            for hit in hits & reached.keys():
                reached[hit] += 1
        else:
            unplaced += 1
        about.append((review, [label] if label is not None else [row['line'] for row in every if row['line'] in hits]))
    rows, shown, held = [], [], set()
    for line in lines:
        found = matched[line['line']]
        agrees = bool(found) and all(review['verdict'] == AGREE for review in found)
        kept = agrees and not reached[line['line']] and not unplaced
        status = line['listed_status'] if kept else NEEDS_REVIEW
        if diagnoses and kept and _held(line['listed_status'], found):  # release 3.2 (D-R32-1 (a), (b))
            status = NEEDS_REVIEW
            held.add(line['line'])
        shown.append(_shown_review(found, agrees, contrary=line['line'] in held))  # D-R32-1 (d): a line it holds
        rows.append({**_stored(line), 'status': status, 'listed_by': 'reader',
                     'second_check': {**_second_check(shown[-1], agrees), 'reviews': len(found),
                                      'unmatched': reached[line['line']], 'unplaced': unplaced}})
    for line in missed:
        rows.append({**_stored(line), 'status': NEEDS_REVIEW, 'listed_by': 'checker', 'second_check': None})
        shown.append(None)
    codes, problems = rows, _problems(reader.get('documentation_problems'))
    if diagnoses:  # release 3 (R3-7): the pointers as written, then the diagnosis lines, combined by the same rule
        missed_items = checker.get('missed_codes') if isinstance(checker.get('missed_codes'), list) else []
        for row, item, review in zip(rows, list(reader.get('codes') or ()) + missed_items, shown):
            if 'diagnosis_pointers' in item:
                row['diagnosis_pointers'] = item['diagnosis_pointers']
            if review is not None and 'pointers' in review:
                row['second_check']['diagnosis_pointers'] = review['pointers']
        found_dx = _combined_diagnoses(reader, checker,  # S2's tenth repair (R10-2): shapes read in an anesthesia round
                                       shapes=_STATED_FORMS['diagnosis_reviews'] if anesthesia else None)
        rows, every, shown = rows + found_dx.rows, every + found_dx.lines, shown + found_dx.shown
        about, matched = about + found_dx.about, {**matched, **found_dx.matched}
        problems = problems + found_dx.problems
        held |= found_dx.held
    questions = _questions(reader, checker, rows, every, about, matched)
    for row, line, review in zip(rows, every, shown):  # what each line shows as its question (module docstring)
        row['question'] = _question_text(questions.texts(line['asked'], line['named']))
        if review is not None:
            row['second_check']['question'] = _question_text(questions.texts(review['asked'], review['named']))
    out, asked = {'codes': codes, 'questions': questions.out(), 'problems': problems}, []
    if diagnoses:
        own_refs = {line['line']: line['refs'] for line in every}  # each line's own references (L-r2-0-0)
        # a question of the round that names no line (its stored lines empty): nothing says which line it concerns, so
        # it concerns every ready line, as a review placed nowhere reaches every line (D-R32-1 (a) as amended by the
        # merged fix's refutation round 1, F-r1-0-2) - but not one a review names by an id or writes on itself with
        # one: its lines are empty then only because that review is placed nowhere, which adds no line, and the review
        # holds what D-X-52 lets it reach, never a line of the other kind (round 2, F-r2-0-0; _questions sets
        # review['named'] for every review in ``about``, the question it writes on itself with an id among them) -
        # unless the reader wrote it: a question the reader writes that names no line holds every ready line, whatever
        # review names it (the final fix's refutation, the lead's D519; its source is the reader's when the reader
        # asked it first, a review that writes the same text on itself asking the same question)
        reviews_name = {number for review, _lines in about for number in review['named']}
        unnamed = any(not question['lines'] and (question['source'] == 'reader' or number not in reviews_name)
                      for number, question in enumerate(out['questions']))

        def asks(label):  # release 3.2 (D-R32-1 (a) as amended by refutation rounds 1 and 2, L-r1-0-4 and L-r2-0-0, and
            # by the merged fix's round 1, F-r1-0-2): a question of the round names no line at all; a
            # question of the round names the line; the line itself writes a reference - any id of its question_ids,
            # an item of them naming nothing, on a diagnosis line a question in a shape no question has (one naming a
            # question names the line already; one naming none still says the line depends on a question); or a review
            # that belongs to it writes a question, or a reference to one, on itself - its own text, a question object,
            # an id (one naming no question too), an item of question_ids naming nothing; a review's question without
            # an id is asked only by the fallback, so names() never sees it
            return (unnamed or questions.names(label) or bool(own_refs[label].ids or own_refs[label].unread)
                    or any(review['asked'] or review['refs'].ids or review['refs'].unread
                           for review in matched.get(label, ())))
        for row in rows:  # release 3.2 (D-R32-1 (a)): a ready line a question names, or it or a review of it asks, held
            if row['status'] == READY and row['listed_by'] == 'reader' and asks(row['line']):
                row['status'] = NEEDS_REVIEW
                held.add(row['line'])
        if sections_read and not found_dx.unplaced:  # release 3.2 (D-R32-6): one dispute, one hold
            disputed = _disputed(found_dx)
            for row, line, item in zip(codes, lines, reader.get('codes') or ()):
                found = matched[line['line']]
                if (row['status'] == NEEDS_REVIEW and line['listed_status'] == READY and line['line'] not in held
                        and not reached[line['line']] and not unplaced and not asks(line['line'])
                        and found and all(_exact(review) or _carried(review, item, found_dx.rows, disputed)
                                          for review in found)
                        and any(_carried(review, item, found_dx.rows, disputed) for review in found)):
                    row['status'] = READY
        for row in rows:  # and every line D-R32-1 holds, its reviews all agreeing, carries CPT Studio's sentence (e)
            if row['line'] in held and row['listed_by'] == 'reader' and row['status'] == NEEDS_REVIEW:
                row['studio_reason'] = HELD_WHILE_AGREEING
        if not sections_read:  # D-X-83 as D-X-134 refines it: what no exact read confirms goes to a person
            for row in found_dx.rows:
                row.update(status=_unread_status(row, reader_read), studio_reason=SECTIONS_UNREAD)
        out['diagnoses'] = found_dx.rows
        # release 3.2 (D-R32-5 (b) as amended by the final fix's refutation, the lead's D519): the lines the reader
        # listed that asks() holds, whatever their status - asked_about's, never stored
        asked = [row['line'] for row in rows if row['listed_by'] == 'reader' and asks(row['line'])]
    # the anesthesia build's S2, its second clinical refutation (R2-CLIN-1, R2-CLIN-2; the lead's Clarification 2): in an
    # anesthesia round a line that waits for the office's answer stays waiting whatever the second check says - applied
    # here, after every rule above (S2's third clinical re-attack, R3-CLIN-3; the lead's D1057): the round was read
    # exactly as a DX round reads it - its questions attributed, its holds and asked_about's lines read - so the
    # diagnoses, every line that is not waiting and every question of the reader's or the checker's are a DX round's,
    # and only the waiting lines' statuses and reasons move. No hold above moves a waiting line again
    blocks, written, keyed = [], [], []
    if anesthesia:  # ruling R1 (the anesthesia build's S2): each code line's block as written and as read, once - the
        # floor below reads the kind it declares, and the last step copies it onto the row. S2's ninth repair (R9-4):
        # and whether the line wrote its block key at all - one it left out is a gap the problems name, so no
        # 'as written' line is kept for it (nothing was written)
        missed_items = checker.get('missed_codes') if isinstance(checker.get('missed_codes'), list) else []
        items = list(reader.get('codes') or ()) + missed_items
        written = [item.get(ANESTHESIA_BLOCK) for item in items]
        keyed = [item.get(ANESTHESIA_BLOCK, _UNWRITTEN) is not _UNWRITTEN for item in items]
        blocks = [anesthesia_block(value) for value in written]
    waiting = _waiting(lines, missed, matched) if anesthesia else set()
    kept = set()  # S8's repair (L1-CLIN-1, L4-2): the lines the floor keeps waiting in an answered round
    if anesthesia:
        # S2's fourth repair, R4-CLIN-3 (the lead's decision; the plan's S5 floor, brought forward): in a round made
        # before any office answer a time line - its block's kind as its own block declares it, never its code - that
        # the DX reading left ready or needs_review waits too, whatever its reviews say and whether or not a review is
        # placed on it (_timed): every rule below treats it as it treats a waiting line. S2's fifth repair, R5-CLIN-1
        # (Clarification 4): the kind as the block is written, whether or not the rest of it reads. S8's repair (the
        # lead's D1176, Clarification 11), L4-1: and every line whose own modifiers carry a pricing modifier that rests
        # on the direction facts, whatever kind its block declares (_priced); L1-CLIN-1 and L4-2: in an answered round
        # each such line not waiting by its own reads waits still while a question of the previous round that concerns
        # it has no answer (_unanswered, ``prior``), and is released otherwise, as before
        floor = _timed(codes, written) | _priced(codes)
        if not answered:
            waiting |= floor
        else:
            kept = _unanswered(codes, floor - waiting, prior)
            waiting |= kept
    # S2's fourth repair, R4-CLIN-1 (the lead's decision): a waiting line is a needs_answer row, so the DX round's
    # fallback applies to it (_questions: the question a review that belongs to a needs_answer row writes on itself is
    # asked about that row when no question names it by its affects or a line's own "question" text) - each such text
    # that is none of the round's questions yet is asked below, naming that waiting line alone, after the DX round's
    # questions (_review_questions); one already among them is never folded into it (R3-CLIN-3). The never-asked hold
    # counts what this asks: a round whose second check wrote the office's question on a waiting line's review asked it
    own = _review_questions(codes, waiting, matched, questions)
    if waiting and not answered and not own and not any(question['source'] in _CODERS
                                                        for question in out['questions']):
        # R2-CLIN-1 and R2-CLIN-2 (Clarification 2): a round made before the office answered anything (round 1;
        # R3-CLIN-4, the lead's D1057) that asked the office nothing - no question of the reader's or the checker's,
        # only CPT Studio's own - holds its waiting lines for a person, with CPT Studio's reason; the questions about
        # them alone are dropped and nothing else (S2's fourth repair, R4-CLIN-2: _without_held), so none of CPT
        # Studio's own is left about a line that no longer waits, while a D or E line SECTIONS_UNREAD moved off
        # needs_answer keeps the question the DX round of the same reads asks about it. What a line or a review shows
        # as its question is unchanged: no question of theirs exists for an id to name, and CPT Studio's own is never
        # shown on a line
        for row in codes:
            if row['line'] in waiting:
                row.update(status=NEEDS_REVIEW, studio_reason=DIRECTION_UNASKED)
        out['questions'] = _without_held(out['questions'], waiting, questions.codes)
    elif waiting:
        # each waiting line needs an answer - in an answered round too, whatever it asked (R3-CLIN-4) -, carrying no
        # HELD_WHILE_AGREEING (that sentence says a person decides it); what its reviews wrote on themselves that the
        # round does not ask yet is asked about it (R4-CLIN-1), after the DX round's questions - one question a text,
        # so two waiting lines' reviews writing the same words are asked it together, and never folded into a question
        # the DX round asks, which would change what it names (R3-CLIN-3) -; and one no question names - by its
        # affects, its own question or an id - gets CPT Studio's own question, as any waiting line does. S2's sixth
        # repair, R6-CLIN-3 (the lead's D1088, Clarification 5), as its seventh narrows it, R7-CLIN-2 (the lead's
        # D1093, Clarification 6): that question merges only with CPT Studio's own questions in the same words
        # (_Questions.studio) - so every waiting line of one code that no question names is named by one question, as
        # before the sixth repair, the DX round's fallback's among them when it stands as CPT Studio's own -, never
        # folded into a question of the reader's or the checker's, a review's own among them, and none of theirs
        # folded into it
        for row in codes:
            if row['line'] in waiting:
                row['status'] = NEEDS_ANSWER
                if row.get('studio_reason') == HELD_WHILE_AGREEING:
                    del row['studio_reason']
                if row['line'] in kept:  # S8's repair (L1-CLIN-1, L4-2): the round says why it still waits
                    row['studio_reason'] = DIRECTION_UNANSWERED
                for text in own.get(row['line'], ()):
                    questions.add(text, [row['line']], 'checker')
                if not questions.names(row['line']):
                    questions.studio(UNASKED_QUESTION.format(code=row['code']), [row['line']])
        out['questions'] = questions.out()
    if anesthesia:  # ruling R1 (the anesthesia build's S2): each code line's block onto its row, read leniently - last
        for row, value, block, wrote in zip(codes, written, blocks, keyed):
            row[ANESTHESIA_BLOCK] = block
            if block is None:  # missing or unreadable: the line otherwise as it was
                if row['status'] == READY:  # S2's clinical refutation, S2-CLIN-1: a ready line alone moves, to a
                    # person; a needs_answer or not_supported line keeps its status, never promoted to a decidable one
                    row['status'] = NEEDS_REVIEW
                row.setdefault('studio_reason', ANESTHESIA_UNREAD)
                if wrote:  # S2's ninth repair (R9-4): what the line wrote under its block key, null among it; a key
                    # left out wrote nothing - it is a gap, named in the problems below in place of this line
                    out['problems'].append(ANESTHESIA_WRITTEN.format(line=row['line'], code=row['code'],
                                                                     written=json.dumps(value, ensure_ascii=False)))
        # the anesthesia build's S5, item 1 (the plan's section 6; the rulings' "Holds never change a line"): each
        # block's checks (_block_holds) - after every rule above, so the lines they read are the round's, and a ready
        # line alone moves, to needs_review with the checks' sentences as CPT Studio's reason; every other status, and
        # everything of a line but its status and reason, as it was. And item 2 (the plan's section 5): a review placed
        # on a line stating other minutes, segments, kind, provider or add_on_to holds it the same way, its sentence
        # after the block's own (_stated_holds)
        holds = _block_holds(codes, blocks, service_date, _left_not_supported(lines, matched, reached))
        stated = _stated_holds(checker, by_label, lines + missed, codes, blocks)
        for row in codes:
            reasons = holds.get(row['line'], []) + stated.get(row['line'], [])
            if row['status'] == READY and reasons:
                row['status'] = NEEDS_REVIEW
                row.setdefault('studio_reason', ' '.join(reasons))
    if gaps:  # S2's eighth repair (the lead's D1096, the rulings' Clarification 7): a final answer that lacks a key its
        # form requires fails the round closed toward a person - every ready line, code or diagnosis, to needs_review,
        # no other status moved (a waiting line stays waiting, a not_supported line not_supported: S2-CLIN-1), CPT
        # Studio's reason on each code line unless it carries one and on each diagnosis line moved, and each gap in the
        # problems - last, so no rule readies a line it held
        for row in codes:
            if row['status'] == READY:
                row['status'] = NEEDS_REVIEW
            row.setdefault('studio_reason', ANSWER_PART_UNREAD)
        for row in out.get('diagnoses') or ():
            if row['status'] == READY:
                row['status'] = NEEDS_REVIEW
                row.setdefault('studio_reason', ANSWER_PART_UNREAD)
        out['problems'].extend(gap.text for gap in gaps)
    return out, asked


class FormGap(NamedTuple):
    """A key the anesthesia form requires that a final answer leaves out, or an item of it that is no object where the
    form gives one (S2's eighth repair, the lead's D1096; form_gaps), or a value that is no list where the form gives a
    list of objects (S2's ninth repair, R9-5, the lead's D1103), or any value present in a shape the form does not give
    its key (S2's tenth repair, R10-2, the lead's D1105: GAP_TEXT, GAP_NUMBER, GAP_LIST, GAP_OBJECT), an item of a list
    of words that is not text among them (S2's eleventh repair, R11-2, the lead's D1108: GAP_TEXT), and a field a
    line's block leaves out or writes in another shape (R11-3)."""
    answer: str  # 'reader' or 'checker'
    part: str  # the answer's key it is in: its own, or the list it is an item of ('codes', 'missed_diagnoses' ..)
    text: str  # as the round's problems keep it (GAP_KEY, GAP_OBJECT, GAP_LIST)


def _form(text: str) -> dict:
    """The JSON form an anesthesia text gives its final answer: from 'Use this shape:' to the paragraph after it, read
    as JSON (as tests/test_anesthesia_prompts.py reads it). AssertionError, raised (never an assert statement, which -O
    would drop), when the text gives it other than once or it does not read as an object - so the import fails, and no
    gap is ever read against a form that is not the one the coder is sent."""
    found = text.count(_FORM_LEAD)
    if found != 1:
        raise AssertionError(f"an anesthesia text gives its final answer's form {found} times, not once")
    start = text.index(_FORM_LEAD) + len(_FORM_LEAD)
    end = text.find('\n}\n', start)
    loaded = _loads(text[start:end + 2]) if end != -1 else (False, None)
    if not loaded[0] or not isinstance(loaded[1], dict):
        raise AssertionError("an anesthesia text's final answer form does not read as a JSON object")
    return loaded[1]


ANESTHESIA_FORMS = {'reader': _form(READER_SYSTEM_ANES), 'checker': _form(CHECKER_SYSTEM_ANES)}
if not set(_DIAGNOSIS_PART) <= set(ANESTHESIA_FORMS['reader']) | set(ANESTHESIA_FORMS['checker']):
    raise AssertionError('the anesthesia forms give no diagnosis part: a gap there would be read nowhere')


def _form_leaves(form: object) -> list:
    """S2's tenth repair (R10-2): every leaf of ``form`` that the gap walk judges by its shape - each value of a key
    that is neither an object nor a list, the keys no reader reads aside (S2's eleventh repair, R11-3: each line's
    block's own values among them, walked now), and each item of a list that is not a list of objects."""
    out = []
    if isinstance(form, dict):
        for key, shape in form.items():
            if key not in _FORM_UNREAD:
                out += _form_leaves(shape)
    elif isinstance(form, list):
        out += _form_leaves(form[0]) if form and isinstance(form[0], dict) else list(form)
    else:
        out.append(form)
    return out


# S2's tenth repair (R10-2): the walk judges a leaf the forms give as text or as a whole number (_shaped), and a list
# of words as a list - raised (never an assert statement, which -O would drop) when a form gives another kind of leaf,
# so no value is ever judged against a shape the walk cannot read
if not all(isinstance(leaf, str) or type(leaf) is int for role in ANESTHESIA_FORMS
           for leaf in _form_leaves(ANESTHESIA_FORMS[role])):
    raise AssertionError('an anesthesia form gives a leaf that is neither text nor a whole number')


def _word_lists(form: object) -> list:
    """S2's eleventh repair (R11-2): every list of words ``form`` gives - a list that is not a list of objects (line
    labels, question ids, modifiers, the documentation problems, a question's affects) -, the keys no reader reads
    aside."""
    out = []
    if isinstance(form, dict):
        for key, shape in form.items():
            if key not in _FORM_UNREAD:
                out += _word_lists(shape)
    elif isinstance(form, list):
        out += _word_lists(form[0]) if form and isinstance(form[0], dict) else [form]
    return out


# S2's eleventh repair (R11-2): the walk judges each item of a list of words as text - raised (never an assert
# statement, which -O would drop) when a form gives a list of words with an item that is not text, so no item is ever
# judged against a shape the form does not give it
if not all(isinstance(item, str) for role in ANESTHESIA_FORMS for words in _word_lists(ANESTHESIA_FORMS[role])
           for item in words):
    raise AssertionError('an anesthesia form gives a list of words with an item that is not text')
# S2's tenth repair (R10-2): the shape the checker's anesthesia form gives each field a review states of its line - a
# code review's STATED, a diagnosis review's DX_STATED -, which _said reads in an anesthesia round (a field the form
# does not give raises here, at import)
_STATED_FORMS = {'reviews': {field: ANESTHESIA_FORMS['checker']['reviews'][0][field] for field in STATED},
                 'diagnosis_reviews': {field: ANESTHESIA_FORMS['checker']['diagnosis_reviews'][0][field]
                                       for field in DX_STATED}}


def _in_shape(form: object, value: object) -> bool:
    """S2's tenth repair (R10-2): whether ``value`` - present, not null - is in the shape ``form`` gives it: a list
    where the form gives a list, an object where it gives an object, else as _shaped reads a code, a word or a whole
    number."""
    if isinstance(form, list):
        return isinstance(value, list)
    if isinstance(form, dict):
        return isinstance(value, dict)
    return _shaped(form, value)


def form_gaps(reader: object, checker: object) -> list[FormGap]:
    """S2's eighth repair (the lead's D1096, the rulings' Clarification 7; module docstring), read only in an
    anesthesia round (combine with ``anesthesia``; studio.jobs): each key of ANESTHESIA_FORMS - its keys no reader reads
    aside (_FORM_UNREAD) - that the reader's or the checker's final answer (as parsed) leaves out, at every level: the
    answer's own keys, each item of a list whose form is a list of objects, and each quote; and each such item that is
    no object. Each line's anesthesia block key is one of them (S2's ninth repair, R9-4, the lead's D1103, the rulings'
    Clarification 8: present, null still no block, so a block written under another key, or left out, is a gap); what
    it holds keeps the block's own reading (anesthesia_block) and - S2's eleventh repair, R11-3, the lead's D1108, the
    rulings' Clarification 10 - is walked as any object of the form is: each field it leaves out a gap (GAP_KEY; the
    block's own reading reads such a block as no block, and named nothing until then), each value in a shape the form
    does not give it a gap where it stands (minutes written as digits among them, stored as their number all the
    same), a procedure written null nothing there. Where the form gives
    a list of objects, a list is walked item by item and null is nothing there; any other value is a gap of its own
    (R9-5: GAP_LIST), never walked as a list of one, whatever the readers make of it - and they make three things of
    it: the diagnosis lists read a single value as a list of one (_dx_items) and the top-level questions a single object
    (_asked; any other value there makes the answer Unreadable); a code line's, a review's, a missed code's, a
    diagnosis's or a diagnosis review's evidence reads a value that is no list as no quote at all (_evidence), which the
    walk read as a list of one until then, so a quote written as a single object was dropped with no gap; and the
    reader's codes or the checker's reviews in anything but a list, or its missed codes in anything but a list or null,
    make the answer Unreadable before any gap is read (read_reader, read_checker). S2's tenth repair (R10-2; the lead's
    D1105, the rulings' Clarification 9): every value present, not null, in a shape the form does not give its key is a
    gap where it stands, as a missing key is - text where the form gives a code or a word, a whole number (a JSON
    integer) where it gives one (GAP_TEXT, GAP_NUMBER: a list, an object or a number for a code or a word, text or a
    fraction for a number), a list where it gives a list of words (GAP_LIST: a single value; S2's eleventh repair,
    R11-2, the lead's D1108, the rulings' Clarification 10: and each item of such a list that is not text - an object, a
    list, a number, true or false, or null - a gap where it stands, GAP_TEXT, what reads of it read as before), an
    object for a line's block (GAP_OBJECT: what an object holds is still the block's own reading); a
    review's stated fields so written state nothing (_said with _STATED_FORMS), never another value. The reader's gaps
    first, then the checker's, each in the form's order. Any other key present is no gap whatever it holds - an empty
    list or null among them: nothing there, read as before. Plumbing only: it reads which keys Fable wrote and in what
    shape, never what they hold (D358)."""
    out: list[FormGap] = []
    for role, answer in (('reader', reader), ('checker', checker)):
        _form_gaps(ANESTHESIA_FORMS[role], answer, role, '', (), out)
    return out


def _form_gaps(form: object, value: object, role: str, part: str, where: tuple, out: list):
    """form_gaps' walk of ``value`` against ``form``: ``part`` the answer's key it is in ('' at its top), ``where``
    the place it is read at ("codes item 2", "evidence item 1" ..), each gap appended to ``out``."""
    if isinstance(form, dict):
        if not isinstance(value, dict):
            out.append(FormGap(role, part, GAP_OBJECT.format(answer=_ANSWERS[role],
                                                             where=', '.join(where) or 'its top level')))
            return
        for key, shape in form.items():
            if key in _FORM_UNREAD:
                continue
            if key not in value:
                within = f" in {', '.join(where)}" if where else ''
                out.append(FormGap(role, part or key, GAP_KEY.format(answer=_ANSWERS[role], key=key, where=within)))
            elif value[key] is None:  # null, a key's whole value, is nothing there - a line's block (no block, S2's
                # ninth repair, R9-4) and a block's procedure (S2's eleventh repair, R11-3) as every list, code and word
                continue
            else:  # S2's eleventh repair (R11-3, the lead's D1108, the rulings' Clarification 10): a line's block is
                # walked as any object of the form is - a field it leaves out a gap (GAP_KEY), a value in a shape the
                # form does not give it a gap where it stands, minutes written as digits among them -, while what it
                # holds keeps the block's own reading (anesthesia_block); written as no object it is a gap where it
                # stands (S2's tenth repair, R10-2: GAP_OBJECT), beside the unread block's rule
                _form_gaps(shape, value[key], role, part or key, where + (key,), out)
    elif isinstance(form, list):
        if value is None:  # nothing there, read as before
            return
        if not isinstance(value, list):  # S2's ninth repair (R9-5): no list where the form gives a list of objects,
            # never walked as a list of one - a reader may read it as nothing (_evidence); S2's tenth repair (R10-2):
            # and where it gives a list of words, a single value is in a shape the form does not give it alike
            out.append(FormGap(role, part, GAP_LIST.format(answer=_ANSWERS[role], where=', '.join(where))))
            return
        for number, item in enumerate(value, start=1):
            place = where[:-1] + (f'{where[-1]} item {number}',)
            if form and isinstance(form[0], dict):
                _form_gaps(form[0], item, role, part, place, out)
            elif not isinstance(item, str):  # S2's eleventh repair (R11-2): an item of a list of words that is not
                # text - an object, a list, a number, true or false, or null - is a gap where it stands; what reads of
                # it still reads as before (an integer modifier or id as its decimal string, a question object as the
                # question it writes, a pointer naming no line kept for the console)
                out.append(FormGap(role, part, GAP_TEXT.format(answer=_ANSWERS[role], where=', '.join(place))))
    elif value is not None and not _shaped(form, value):  # S2's tenth repair (R10-2): a code, a word or a whole number
        # written in another shape - a list, an object, a number for a code or a word, text for a number
        out.append(FormGap(role, part, (GAP_NUMBER if type(form) is int else GAP_TEXT).format(
            answer=_ANSWERS[role], where=', '.join(where))))


def _shaped(form: object, value: object) -> bool:
    """S2's tenth repair (R10-2): whether ``value`` - present, not null - has the shape the form gives its key where the
    form gives a code, a word (text) or a whole number (a JSON integer, never a boolean, a fraction or text of digits).
    The forms give their keys no other kind of leaf (checked at import, _form_leaves)."""
    if isinstance(form, str):
        return isinstance(value, str)
    return type(value) is int


def form_reads(reader: object, checker: object, sections_read: bool, reader_read: bool,
               gaps: Optional[list] = None) -> tuple[bool, bool]:
    """S2's eighth repair (the lead's D1096, the rulings' Clarification 7), read only in an anesthesia round: combine's
    (``sections_read``, ``reader_read``) once the round's gaps (form_gaps, or ``gaps`` when the caller has read them)
    are read - a gap in the diagnosis part (the reader's diagnoses, the checker's diagnosis reviews and missed
    diagnoses, or a key of one of their items) leaves the round's diagnoses unread exactly as unread sections do:
    sections_read False, and reader_read False when that gap is the reader's (the read that cannot be read contributes
    nothing, D-X-134); else both as given. studio.jobs reads the same for the corrections and the citations, which read
    sections_read alone: in a round with a gap in its diagnosis part none is adopted, and no quote is filed under a D or
    E line.

    S2's ninth repair (R9-1; the lead's D1103, the rulings' Clarification 8): a gap never makes a readable review
    disappear. When the diagnosis part's gaps are the checker's alone and the round's sections read exactly
    (``sections_read`` as given), the checker's diagnosis reviews are read as written - those complete and placed among
    them - so the reader's ruling of a line not_supported does not stand whatever the second check says: reader_read is
    False there too, and each D line takes the status the round's reading of what is there gives it (_unread_status's
    branch for a read that is not exact, D-X-134's own "never less review than an exact read gives it"): a reader's
    not_supported line stays so only where its reviews, at least one, all say exactly agree, none is unplaced and
    D-R32-1 holds none of them, else it goes to a person - a disputed one as in the complete answer. Until then the gap
    left reader_read True, and D-X-134 kept such a line not_supported though a complete, placed review disputed it.
    Where the sections could not be read exactly (``sections_read`` False as given), reader_read is as given and
    D-X-134 reads the round as before (nothing offers a code no read supports); a gap of the reader's reads as before.
    Given back what it gives, it gives the same.

    S2's tenth repair (R10-1; the lead's D1105, the rulings' Clarification 9): studio.jobs gives it the sections read
    past the gaps (round_reads) - a marker naming a line a named gap took away is the gap's - so a gap that is the
    checker's alone, every other marker placed, reads as above even when the reply's analysis names the line the gap
    took (as a reply written from the complete answer does)."""
    found = [gap for gap in (form_gaps(reader, checker) if gaps is None else gaps) if gap.part in _DIAGNOSIS_PART]
    if not found:
        return sections_read, reader_read
    return False, reader_read and not sections_read and not any(gap.answer == 'reader' for gap in found)


class GapLines(NamedTuple):
    """S2's tenth repair, R10-1 (the lead's D1105, the rulings' Clarification 9): the lines of a round that a named gap
    took away (gap_lines) - a section marker naming one of them, which no line of the answers can place, is the gap's,
    never an unplaced marker (_sections_read, _taken_place). S2's eleventh repair, R11-1 (the lead's D1108, the
    rulings' Clarification 10): a list a gap broke has lost its places from the first item the gap took on - that item
    may hold several lines (a list inside the list, a list of codes, one text naming several codes) or push the later
    items down a place -, so the lines it took are that item's and every later one of its list (takes)."""
    lists: frozenset  # the letters of the lists a gap took away whole: left out, renamed, or written as no list
    labels: frozenset  # the labels of the items a gap took away: no object, or their code left out or not text

    def takes(self, label: str) -> bool:
        """Whether a named gap took away the line ``label`` names: every line of a list it took whole; and (S2's
        eleventh repair, R11-1) in a list it broke, the line of the first item it took and every later one - a line
        past the list's end, or one that is there with another code, among them -, never a line before that item."""
        letter, number = label[:1], label[1:]
        if letter in self.lists:
            return True
        first = min((int(taken[1:]) for taken in self.labels if taken[:1] == letter), default=None)
        return first is not None and number.isascii() and number.isdigit() and int(number) >= first


# S2's tenth repair (R10-1): the lists whose lines a section marker names and a gap can take away - the reader's
# diagnoses, the checker's missed codes and missed diagnoses - each with its lines' letter. The reader's code lines and
# the reviews' lines are never taken: an answer whose codes or reviews cannot be read cannot be shown (Unreadable)
_TAKEN_LISTS = (('reader', 'diagnoses', DX_LINE), ('checker', 'missed_codes', MISSED_LINE),
                ('checker', 'missed_diagnoses', DX_MISSED_LINE))


def gap_lines(reader: object, checker: object) -> GapLines:
    """S2's tenth repair, R10-1 (the lead's D1105, the rulings' Clarification 9), read only in an anesthesia round
    (round_reads; studio.jobs gives it to citations): the lines a named gap took away (form_gaps names each), whose
    section markers no line can place - of the reader's diagnoses (D), the checker's missed codes (M) and its missed
    diagnoses (E): every line of a list left out or renamed (GAP_KEY) or written as something that is neither a list nor
    null (GAP_LIST: what the readers read of it - a single diagnosis read as a list of one - places its own markers as
    before), and the line of an item that is no object (GAP_OBJECT) or whose code is left out (GAP_KEY) or - S2's tenth
    repair, R10-2 - written in a shape the form does not give it, a list, an object or a number (GAP_TEXT); and (S2's
    eleventh repair, R11-1, the lead's D1108, the rulings' Clarification 10) every later line of a list such an item
    broke (GapLines.takes: the list has lost its places from that item on). A list
    present and empty or null, and a code written as null or as text that names no code, are no gap and take nothing: a
    marker naming such a line cannot be placed, as before. The reader's code lines and the reviews' lines are never
    taken (an answer whose codes or reviews cannot be read cannot be shown). ``reader`` and ``checker``: the answers as
    read (read_reader, read_checker). Plumbing only: it reads which keys Fable wrote and in what shape, never what they
    hold (D358)."""
    lists, labels = set(), set()
    answers = {'reader': reader, 'checker': checker}
    for role, key, letter in _TAKEN_LISTS:
        answer = answers[role]
        if not isinstance(answer, dict):
            continue
        value = answer.get(key, _UNWRITTEN)
        if value is _UNWRITTEN or (value is not None and not isinstance(value, list)):
            lists.add(letter)  # the whole list: left out, renamed, or written as no list
            continue
        for number, item in enumerate(value or (), start=1):
            code = item.get('code', _UNWRITTEN) if isinstance(item, dict) else _UNWRITTEN
            if code is _UNWRITTEN or (code is not None and not isinstance(code, str)):
                labels.add(f'{letter}{number}')  # an item that is no object, or whose code is left out or (R10-2)
                # written in a shape the form does not give it
    return GapLines(frozenset(lists), frozenset(labels))


def round_reads(reader_message: object, checker_message: object, reader: object, checker: object, *,
                anesthesia: bool) -> tuple[bool, bool]:
    """(sections_read, reader_read) of a round coded with ICD-10 on, as studio.jobs reads it and gives it to the
    combination, the corrections and - with gap_lines - the citations (S2's tenth repair, R10-1; the lead's D1105, the
    rulings' Clarification 9): diagnosis_sections_read and reader_sections_read of the round's two messages, and in an
    anesthesia round (``anesthesia``) each read past the gaps (gap_lines: a marker naming a line a named gap took away
    is the gap's, never an unplaced marker), then folded by form_reads - so a gap that is the checker's alone, every
    other marker placed, reads as Clarification 8 says (each D line no less review than the complete reading of what is
    there gives it), whether the reply's analysis names the line the gap took or not, while sections that cannot be
    read for any other reason read as before (D-X-83, D-X-134). S2's eleventh repair, R11-1 (the lead's D1108, the
    rulings' Clarification 10): a list a gap broke has lost its places from the first item the gap took on, so the
    lines past it a reply names - past the list's end, or there with another code - are the gap's too (GapLines.takes).
    Every other round's reading is exactly as before. ``reader`` and ``checker``: the two answers as read (read_reader,
    read_checker)."""
    taken = gap_lines(reader, checker) if anesthesia else None
    sections_read = diagnosis_sections_read(reader_message, checker_message, taken=taken)
    reader_read = reader_sections_read(reader_message, taken=taken)
    if anesthesia:
        sections_read, reader_read = form_reads(reader, checker, sections_read, reader_read)
    return sections_read, reader_read


def _placement(review: dict, by_label: dict[str, dict], every: list[dict]) -> tuple[Optional[str], set]:
    """(the reader line the review belongs to, nothing) when it names that line and the code on it; else (None, the
    lines it reaches: the reader line it names and every line carrying its code - none for a review placed nowhere)."""
    line = by_label.get(review['line'])
    if line is not None and _key(review['code']) == _key(line['code']):
        return line['line'], set()
    hits = {item['line'] for item in every if _key(item['code']) == _key(review['code'])}
    if review['line'] in by_label:
        hits.add(review['line'])
    return None, hits


def unmatched_reviews(codes: object, checker: object) -> list[dict]:
    """The reviews of a round that belong to no line - combine's own placement, over the round's stored code rows - in
    the checker's order: each {'number' (its place in the checker's reviews, from 1), 'review' (exactly as written),
    'reaches' (the lines it reaches by naming them or their code, in the round's order; [] for a review placed nowhere,
    which reaches every line), 'reason' (as the combination reads it, or None)}."""
    rows = [row for row in codes or () if isinstance(row, dict) and isinstance(row.get('line'), str)
            and isinstance(row.get('code'), str)] if isinstance(codes, list) else []
    by_label = {row['line']: row for row in rows if row.get('listed_by') != 'checker'}
    reviews = checker.get('reviews') if isinstance(checker, dict) else None
    out = []
    for number, item in enumerate(reviews if isinstance(reviews, list) else (), start=1):
        try:
            review = _review(item)
        except Unreadable:  # an answer stored before this reading of the shape: it belongs to no line it can name
            out.append({'number': number, 'review': item, 'reaches': [], 'reason': None})
            continue
        label, hits = _placement(review, by_label, rows)
        if label is None:
            out.append({'number': number, 'review': item, 'reaches': [row['line'] for row in rows if row['line'] in hits],
                        'reason': review['reason']})
    return out


def dangling_references(reader: object, checker: object, *, diagnoses: bool = False) -> list[dict]:
    """The references of a round's two answers (each as stored) that name no question - an id naming no question its
    author was shown, or an item of question_ids in a shape that names no question (module docstring) - for the
    operator console: each {'item' (the line: "L2", "M1"; or "review 3", its place in the checker's reviews), 'code'
    (as read: the CPT book's marks set aside - _written_code), 'reference' (exactly as written: an integer id stays an
    integer)}, the reader's lines first, then
    the checker's reviews, then its missed codes. A question defined only on a line or a review (a question object
    with an id) is a question its author was shown. A part that cannot be read (an answer stored before this reading
    of the shape) is left out: it named nothing and defines nothing.

    With ``diagnoses`` - a round coded with ICD-10 on (release 3, R3-7; the round's own mode, D-X-54, as the console's
    round card reads it) - the answers are read as combine reads them with diagnoses: the reader's diagnosis lines
    ("D1"..) after its code lines, and the checker's diagnosis reviews ("diagnosis review 2": its place in its list) and
    missed diagnoses ("E1"..) after its missed codes, each with its code as read (a dotless diagnosis code dotted), name
    and define ids as code lines and reviews do; a diagnosis's or a diagnosis review's "question" in a shape no line's
    question has is listed with what else names no question (refutation round 1, C-r1-dataloss-2 and C-r1-routing-4).
    Without it, release 2's reading: the combination of a round coded with ICD-10 off never read those parts, so an id
    defined only there named no question for it."""
    reader = reader if isinstance(reader, dict) else {}
    checker = checker if isinstance(checker, dict) else {}
    known = {'reader': set(_definitions(reader, 'reader', diagnoses)),
             'checker': set(_definitions(checker, 'checker', diagnoses))}
    both = known['reader'] | known['checker']
    out = []
    for where, item, author in _items(reader, checker, diagnoses):
        names = known['reader'] if author == 'reader' else both
        refs = item['refs']
        out += [{'item': where, 'code': item['code'], 'reference': written}
                for ident, written in zip(refs.ids, refs.written) if _key(ident) not in names]
        out += [{'item': where, 'code': item['code'], 'reference': value} for value in refs.unread]
    return out


def shared_ids(reader: object, checker: object, *, diagnoses: bool = False) -> list:
    """The question ids both answers of a round (each as stored) define, compared case-insensitively, for the operator
    console (F3 of the D370 round 2): each as the reader first wrote it (an integer stays an integer), in the reader's
    order. A reference of the checker's to such an id reaches every question that carries it in either answer, which
    is one question where their texts are the same (today's merge: a checker restating the reader's question, its id
    and all, adds no question); a reader line's reference reaches the reader's only (module docstring: Questions). An
    id is listed even when its two definitions merged into one question (G1 of round 3): another question carrying it
    in either answer can still give a reference more than one. A part that cannot be read defines nothing. With
    ``diagnoses`` (a round coded with ICD-10 on: dangling_references), the ids its diagnosis lines and diagnosis reviews
    define count too."""
    reader = reader if isinstance(reader, dict) else {}
    checker = checker if isinstance(checker, dict) else {}
    theirs = _definitions(checker, 'checker', diagnoses)
    return [written for key, written in _definitions(reader, 'reader', diagnoses).items() if key in theirs]


def _items(reader: dict, checker: dict, diagnoses: bool = False) -> list[tuple[str, dict, str]]:
    """[(where, the item as read, its author)] of the lines, reviews and missed codes of two stored answers that can
    be read, for the operator console: the reader's lines ("L1"..), then the checker's reviews ("review 1"..: its place
    in its list), then its missed codes ("M1"..). With ``diagnoses`` (release 3: dangling_references), also the
    reader's diagnosis lines ("D1"..) after its code lines, and the checker's diagnosis reviews ("diagnosis review 1"..:
    its place in its list) and missed diagnoses ("E1"..) after its missed codes, each as combine reads it with
    diagnoses. A part that cannot be read is left out."""
    out = []
    try:
        out += [(line['line'], line, 'reader') for line in _reader_lines(reader)]
    except Unreadable:
        pass
    if diagnoses:  # release 3 (R3-7): the reader's diagnosis lines, as combine reads them
        out += [(line['line'], line, 'reader') for line in _dx_lines(reader, 'diagnoses', DX_LINE)[0]]
    reviews = checker.get('reviews')
    for number, item in enumerate(reviews if isinstance(reviews, list) else (), start=1):
        try:
            out.append((f'review {number}', _review(item), 'checker'))
        except Unreadable:
            continue
    try:
        out += [(line['line'], line, 'checker') for line in _missed_lines(checker)]
    except Unreadable:
        pass
    if diagnoses:  # and the checker's diagnosis reviews (one that cannot be read names nothing), then its missed ones
        for number, item in enumerate(_dx_items(checker.get('diagnosis_reviews')), start=1):
            review = _dx_review(item)
            if review is not None:
                out.append((f'diagnosis review {number}', review, 'checker'))
        out += [(line['line'], line, 'checker') for line in _dx_lines(checker, 'missed_diagnoses', DX_MISSED_LINE)[0]]
    return out


def _definitions(parsed: dict, author: str, diagnoses: bool = False) -> dict[str, object]:
    """{id (as compared) -> the id as first written} of the ids an answer (as stored) defines: its top-level questions',
    then those of the question objects its lines, reviews and missed codes - with ``diagnoses``, its diagnosis lines and
    diagnosis reviews too (_items) - write on themselves. A part that cannot be read defines none."""
    found: dict[str, object] = {}
    try:
        for asked in _asked(parsed, author):
            if asked.id is not None:
                found.setdefault(_key(asked.id), asked.written)
    except Unreadable:
        pass
    for _where, item, _author in _items(parsed, {}, diagnoses) if author == 'reader' else _items({}, parsed, diagnoses):
        for own in item['asked']:
            if own.id is not None:
                found.setdefault(_key(own.id), own.written)
    return found


# --- diagnoses (release 3, R3-7) ------------------------------------------------------------------------------------

def _dotted(code: str) -> str:
    """A code of the diagnosis shape with its dot: as written when it has one or holds three characters, else with the
    dot after its third character (lossless: in ICD-10-CM the dot always follows the third character; D390's
    precedent of reading what the code itself says)."""
    return code if '.' in code or len(code) == 3 else f'{code[:3]}.{code[3:]}'


def diagnosis_code(value: object) -> Optional[str]:
    """A diagnosis code as read (module docstring: Diagnoses): one of the diagnosis shape with its dot, a dotless one
    read dotted; a string of any other form exactly as written (letter case and white space kept: it is shown as no
    ICD-10-CM code shape); None when ``value`` names no code - it is no string, or it is blank."""
    if not isinstance(value, str) or not value.strip():
        return None
    return _dotted(value) if _DX_CODE.fullmatch(value) else value


def icd_reading(code: object) -> Optional[str]:
    """``code`` read as an ICD-10-CM code - its dotted form when it has the diagnosis shape, with its dot or without -,
    else None. A code line whose code has HCPCS shape ("Z1211") reads as one ("Z12.11"): studio.jobs asks the official
    list whether it is an installed ICD-10-CM code, a fact the page shows beside the line, whose status nothing changes
    (D-F-41, D-X-74 (b))."""
    return _dotted(code) if isinstance(code, str) and _DX_CODE.fullmatch(code) else None


def _dx_items(value: object) -> list:
    """A diagnosis list as written: its items; a single value read as a list of one; nothing for null or absent."""
    if value is None:
        return []
    return list(value) if isinstance(value, list) else [value]


def _dx_text(value: object) -> str:
    """A diagnosis item that cannot be read, kept in the round's problems as its JSON text."""
    return json.dumps(value, ensure_ascii=False)


def _dx_reason(value: object, where: str) -> Optional[str]:
    """A diagnosis's or a diagnosis review's reason, read as a code line's (_reason); any other shape kept as its JSON
    text - a diagnosis never makes an answer Unreadable."""
    try:
        return _reason(value, where)
    except Unreadable:
        return json.dumps(value, ensure_ascii=False)


def _dx_questions(item: dict, where: str) -> tuple[list[_Own], _Refs]:
    """The questions a diagnosis or a diagnosis review writes on itself and the ids it names, as a code line's
    (_own_questions); a "question" in a shape no line's question has is kept for the operator console with what else
    names no question (refs.unread), never Unreadable."""
    try:
        return _own_questions(item, where)
    except Unreadable:
        asked, refs = _own_questions({**item, 'question': None}, where)
        return asked, refs._replace(unread=[item.get('question'), *refs.unread])


def _dx_line(item: object, label: str) -> Optional[dict]:
    """A diagnosis as a line (module docstring: Diagnoses) labelled ``label`` (D<n> or E<k>), or None when ``item``
    cannot be one - it is no object, or names no code (diagnosis_code) - and is kept in the round's problems instead.
    ``asked``, ``refs`` and ``named`` are the combination's and never stored."""
    if not isinstance(item, dict):
        return None
    code = diagnosis_code(item.get('code'))
    if code is None:
        return None
    where = f'diagnosis {label}'
    asked, refs = _dx_questions(item, where)
    return {'line': label, 'code': code, 'listed_status': item.get('status'),
            'reason': _dx_reason(item.get('reason'), where), 'question': _question_text([own.text for own in asked]),
            'evidence': _evidence(item.get('evidence')), 'asked': asked, 'refs': refs}


def _dx_lines(parsed: dict, key: str, letter: str) -> tuple[list[dict], list[str]]:
    """(The diagnosis lines of ``parsed``'s list ``key`` as read, each labelled ``letter`` and its place in the list -
    an item that cannot be read keeps its place, so the next keeps its label -, the JSON text of each such item)."""
    lines, problems = [], []
    for number, item in enumerate(_dx_items(parsed.get(key)), start=1):
        line = _dx_line(item, f'{letter}{number}')
        if line is None:
            problems.append(_dx_text(item))
        else:
            lines.append(line)
    return lines, problems


def _dx_review(item: object) -> Optional[dict]:
    """A diagnosis review as the combination reads it, or None when it cannot be read (it is no object, or names no
    code: it is kept in the round's problems, and placed nowhere). The line it names is read as a review's; its code and
    its correct_code as diagnosis codes (a dotless one dotted)."""
    if not isinstance(item, dict):
        return None
    code = diagnosis_code(item.get('code'))
    if code is None:
        return None
    line, verdict = item.get('line'), item.get('verdict')
    asked, refs = _dx_questions(item, 'a diagnosis review')
    return {'line': _key(line) if isinstance(line, str) else None, 'code': code,
            'verdict': verdict if isinstance(verdict, str) else None,
            'reason': _dx_reason(item.get('reason'), 'a diagnosis review'),
            'question': _question_text([own.text for own in asked]),
            'correct_code': diagnosis_code(item.get('correct_code')),
            'correct_status': _str(item.get('correct_status')), 'evidence': _evidence(item.get('evidence')),
            'asked': asked, 'refs': refs}


def _dx_place(review: dict, by_label: dict) -> Optional[str]:
    """The D line a diagnosis review belongs to - the one it names, holding its code (each read as a diagnosis code,
    then compared with white space and letter case aside, as a code review's is) - or None: the review is unplaced, and
    reaches every D and E line, never a code line (D-X-52). The one placement rule: combine and
    unplaced_diagnosis_reviews both read it. ``by_label``: {D label: its row or line}."""
    line = by_label.get(review['line'])
    return line['line'] if line is not None and _key(review['code']) == _key(line['code']) else None


def _dx_second_check(shown: Optional[dict], agrees: bool) -> dict:
    """The checker's view of a D line from the diagnosis review shown (_shown_review), as a code line's (_second_check)
    without units or modifiers: agrees True or False, or None when no diagnosis review belongs to the line."""
    if shown is None:
        return {'agrees': None, 'verdict': None, 'reason': None, 'question': None, 'correct_code': None,
                'correct_status': None, 'evidence': []}
    return {'agrees': agrees, **{key: value for key, value in shown.items() if key not in ('line', 'code', *_UNSTORED)}}


class _CombinedDiagnoses(NamedTuple):
    rows: list  # the D rows, then the E rows, as stored (their questions set by the combination)
    lines: list  # their lines as read, in the same order
    shown: list  # the diagnosis review each D row's second check shows (None for none and for an E row)
    about: list  # (each diagnosis review that can be read, the lines a question it names by id is about)
    matched: dict  # D label -> the diagnosis reviews that belong to it
    problems: list  # the JSON text of every diagnosis item that cannot be read
    held: set  # release 3.2 (D-R32-1 (a), (b)): the D lines held for what a review of them states
    unplaced: int  # release 3.2 (D-R32-6): the diagnosis reviews placed on no D line (one that cannot be read among them)


def _combined_diagnoses(reader: dict, checker: dict, shapes: Optional[dict] = None) -> _CombinedDiagnoses:
    """The diagnosis lines of a round, combined (module docstring: Diagnoses): a D line keeps the reader's status only
    when the diagnosis reviews that belong to it all say exactly agree (at least one), no diagnosis review is unplaced
    and the status is one the instructions allow; otherwise needs_review. Every E line is needs_review. The problems:
    the reader's unreadable diagnoses, then the checker's unreadable diagnosis reviews, then its missed diagnoses.
    ``shapes`` (S2's tenth repair, R10-2; an anesthesia round's): what a diagnosis review states read as _said reads it
    with them."""
    lines, problems = _dx_lines(reader, 'diagnoses', DX_LINE)
    missed, missed_problems = _dx_lines(checker, 'missed_diagnoses', DX_MISSED_LINE)
    by_label = {line['line']: line for line in lines}
    matched: dict[str, list[dict]] = {label: [] for label in by_label}
    about, unplaced, review_problems = [], 0, []
    for item in _dx_items(checker.get('diagnosis_reviews')):
        review = _dx_review(item)
        if review is None:  # it cannot be read: kept in the problems, and placed nowhere
            review_problems.append(_dx_text(item))
            unplaced += 1
            continue
        label = _dx_place(review, by_label)
        if label is None:
            unplaced += 1
        else:
            review['said'] = _said(item, by_label[label], DX_STATED, diagnosis=True,  # release 3.2 (D-R32-1)
                                   shapes=shapes)
            matched[label].append(review)
        about.append((review, [label] if label is not None else []))
    rows, shown, held = [], [], set()
    for line in lines:
        found = matched[line['line']]
        agrees = bool(found) and all(review['verdict'] == AGREE for review in found)
        keeps = agrees and not unplaced and line['listed_status'] in READER_STATUSES
        if keeps and _held(line['listed_status'], found):  # release 3.2 (D-R32-1 (a), (b))
            keeps = False
            held.add(line['line'])
        shown.append(_shown_review(found, agrees, contrary=line['line'] in held))  # D-R32-1 (d): a line it holds
        rows.append({**_stored(line), 'status': line['listed_status'] if keeps else NEEDS_REVIEW, 'listed_by': 'reader',
                     'second_check': {**_dx_second_check(shown[-1], agrees), 'reviews': len(found),
                                      'unplaced': unplaced}})
    for line in missed:
        rows.append({**_stored(line), 'status': NEEDS_REVIEW, 'listed_by': 'checker', 'second_check': None})
        shown.append(None)
    return _CombinedDiagnoses(rows, lines + missed, shown, about, matched,
                              problems + review_problems + missed_problems, held, unplaced)


def _unread_status(row: dict, reader_read: bool) -> str:
    """A D or E row's status in a round whose diagnosis sections could not be read exactly (D-X-83, as the lead's
    D-X-134 refines it; combine with sections_read=False). The read that could not be read contributes nothing - no
    partial filing - and the row's state comes from what remains. A D line the reader itself ruled not_supported, the
    status exactly as the instructions give it: when the reader's own answer read exactly (``reader_read``), that ruling
    remains and the line stays not_supported, whatever the second check says (the checker can only hold or demote a
    line, and nothing offers a code no read supports); when the reader's answer is the one that could not be read, the
    ruling is the unread read's and the line is what the round read exactly makes it (``row``'s status as
    _combined_diagnoses gives it: not_supported only where the diagnosis reviews of it - at least one - all say exactly
    agree and none is unplaced, else needs_review) - never less review than an exact read gives it (refutation
    clinical-0). Every other row - a D line the reader proposes (ready, needs_answer), one whose status is not exactly
    one the instructions allow, and every E line the checker added - stays unconfirmed and goes to a person,
    needs_review (fail-closed, as D-X-83 had it). S2's ninth repair (R9-1; the lead's D1103, the rulings'
    Clarification 8): in an anesthesia round whose sections read exactly, a gap that is the checker's alone in its
    diagnosis part erases none of its reviews that read, so form_reads gives ``reader_read`` False there too and the
    line is what the round's reading of what is there makes it, by the same branch. Plumbing only: it reads the
    statuses Fable wrote, never the note, and decides no code (D358, D461)."""
    if row.get('listed_by') == 'reader' and row.get('listed_status') == NOT_SUPPORTED:
        return NOT_SUPPORTED if reader_read or row.get('status') == NOT_SUPPORTED else NEEDS_REVIEW
    return NEEDS_REVIEW


def list_reading(fact: object) -> str:
    """What the official list's ``fact`` of a code (studio.reference.icd10cm's shape, or anything else) says of it for a
    diagnosis line (release 3.2, D-R32-5 (c)): LIST_CONFIRMS, LIST_REJECTS or LIST_UNDETERMINED, by its state
    (LIST_STATE_READINGS) - 'date_unknown' confirming only where 'releases' names at least one installed release and
    every one reads the code valid; no fact, no state, or a state no reading classifies is undetermined."""
    state = fact.get('state') if isinstance(fact, dict) else None
    reading = LIST_STATE_READINGS.get(state, LIST_UNDETERMINED) if isinstance(state, str) else LIST_UNDETERMINED
    if reading == LIST_CONFIRMS_IN_EVERY_RELEASE:
        releases = fact.get('releases')
        every = (isinstance(releases, list) and bool(releases)
                 and all(isinstance(release, dict) and release.get('state') == 'valid' for release in releases))
        return LIST_CONFIRMS if every else LIST_UNDETERMINED
    return reading


def diagnosis_corrections(diagnoses: object, checker: object, *, sections_read: bool,
                          asked_about: object) -> dict[str, str]:
    """{D line: the second check's code for it (as read, dotted)} of a round's stored D and E rows, each D row with the
    'reference' the round's first lookup gave its code (release 3.2, D-R32-5 (b)): the lines that take the second
    check's code once the official list confirms it - studio.jobs asks the list next, under CORRECTION_LABEL, and
    checked_diagnoses adopts. A line is named only when the round's diagnosis sections read exactly (``sections_read``,
    D-X-83 and D-X-134); no diagnosis review is unplaced (nor one that cannot be read: the combination's own placement,
    _dx_place); at least one diagnosis review belongs to the line and every one says exactly disagree and names one and
    the same correct_code - with letter case and white space aside - other than the line's, with correct_status exactly
    ready (never needs_answer: a correction its review says needs an answer is a code the second check did not decide -
    the merged fix's refutation round 1, F-r1-0-0) and writing no question, or reference to one, on itself - its own
    text, a question object, an id (one naming no question too), an item of question_ids naming nothing, a question in
    a shape no question has: the checker's text gives a review's question_ids as the ids of the questions its code
    depends on, so a review that asks depends on a question still open, whatever its status says (round 2, F-r2-0-1;
    the reading combine's asks() gives a review, L-r1-0-4); the list's fact of the line's code is a rejection; and that
    correction is neither the code of another D or E line nor the correction of another D line. And the line is none of
    ``asked_about``, the lines the round asks about - asked_about() of the round's two answers: a question of the round
    naming the line or naming no line, the line's own reference, a review of it asking, as combine's hold reads them
    (the final fix's refutation, the lead's D519: "a correction is never adopted on a line the round asks about");
    given anything but a list, tuple or set of them - a caller that has none - nothing is named. Plumbing only: it
    reads what Fable and the list wrote, never the note (D358, D461)."""
    asked = ({label for label in asked_about if isinstance(label, str)}
             if isinstance(asked_about, (list, tuple, set, frozenset)) else None)
    if not sections_read or not isinstance(diagnoses, list) or asked is None:
        return {}
    rows = [row for row in diagnoses if isinstance(row, dict) and isinstance(row.get('line'), str)
            and isinstance(row.get('code'), str)]
    by_label = {row['line']: row for row in rows if row.get('listed_by') == 'reader'}
    matched: dict[str, list[dict]] = {label: [] for label in by_label}
    for item in _dx_items(checker.get('diagnosis_reviews') if isinstance(checker, dict) else None):
        review = _dx_review(item)
        label = _dx_place(review, by_label) if review is not None else None
        if label is None:
            return {}  # an unplaced diagnosis review: the round adopts nothing
        matched[label].append(review)
    candidates = {}
    for label, found in matched.items():
        line = by_label[label]
        if not found or label in asked or list_reading(line.get('reference')) != LIST_REJECTS:
            continue
        if not all(review['verdict'] == DISAGREE and review['correct_status'] == READY
                   and not (review['asked'] or review['refs'].ids or review['refs'].unread)
                   and isinstance(review['correct_code'], str) for review in found):
            continue
        named = {_key(review['correct_code']) for review in found}
        if len(named) == 1 and _key(found[0]['correct_code']) != _key(line['code']):
            candidates[label] = found[0]['correct_code']
    listed = [_key(row['code']) for row in rows]
    proposed = [_key(code) for code in candidates.values()]
    return {label: code for label, code in candidates.items()
            if _key(code) not in listed and proposed.count(_key(code)) == 1}


def checked_diagnoses(diagnoses: object, checker: object, corrections: object, *, sections_read: bool,
                      asked_about: object) -> list:
    """A round's stored D and E rows, each with its 'reference' (the official list's fact of its code), with the list
    read (release 3.2, D-R32-5): (a) a D line both reads keep ready stays ready only when list_reading confirms its
    code; otherwise it is needs_review with the fact's sentence under 'studio_reason' (LIST_NO_FACT when the fact gives
    none), its code and reference unchanged; (b) a D line diagnosis_corrections names takes that correction when
    ``corrections`` - {D line: the list's fact of its correction, asked under CORRECTION_LABEL} - holds a fact of that
    very code the list confirms: code = the correction, listed_code = the code listed, reference = the correction's fact,
    status needs_review (one read supports it), LIST_CORRECTED naming the code listed under 'studio_reason' - never on a
    line the round asks about (``asked_about``, asked_about()'s, passed to diagnosis_corrections: the final fix's
    refutation). Every other row is as given. A copy: nothing given is changed. Between two codes the list accepts
    nothing changes (D358)."""
    rows = [dict(row) if isinstance(row, dict) else row for row in (diagnoses if isinstance(diagnoses, list) else ())]
    candidates = diagnosis_corrections(rows, checker, sections_read=sections_read, asked_about=asked_about)
    corrections = corrections if isinstance(corrections, dict) else {}
    for row in rows:
        if not isinstance(row, dict) or row.get('listed_by') != 'reader':
            continue
        if row.get('line') in candidates:
            code, fact = candidates[row['line']], corrections.get(row['line'])
            if list_reading(fact) == LIST_CONFIRMS and fact.get('written') == code:
                row.update(code=code, listed_code=row['code'], reference=fact, status=NEEDS_REVIEW,
                           studio_reason=LIST_CORRECTED.format(listed=row['code']))
            continue
        if row.get('status') == READY and list_reading(row.get('reference')) != LIST_CONFIRMS:
            fact = row.get('reference')
            text = fact.get('text') if isinstance(fact, dict) else None
            row.update(status=NEEDS_REVIEW, studio_reason=text if isinstance(text, str) and text.strip() else LIST_NO_FACT)
    return rows


def reason_shown_first(row: object) -> Optional[str]:
    """CPT Studio's reason a page, a report or an export shows before a diagnosis's own reason (release 3.2, D-R32-5):
    the row's 'studio_reason' - the official list's sentence on a line it held, or LIST_CORRECTED - when it is text and
    neither SECTIONS_UNREAD (stored, not shown, as D-X-83 and D-X-134 built it) nor HELD_WHILE_AGREEING (shown as the
    line's second check instead, D-R32-1 (e)); else None."""
    reason = row.get('studio_reason') if isinstance(row, dict) else None
    if not isinstance(reason, str) or not reason.strip() or reason in (SECTIONS_UNREAD, HELD_WHILE_AGREEING):
        return None
    return reason


def reader_diagnoses(reader: dict) -> list[dict]:
    """The reader's diagnosis lines as read, before the checker is asked - each {line, code, listed_status, reason,
    question, evidence} -: studio.jobs looks their codes up in the official list for the round (R3-8)."""
    return [_stored(line) for line in _dx_lines(reader, 'diagnoses', DX_LINE)[0]]


def pointer_items(value: object) -> list:
    """The items of diagnosis pointers as stored: a list's items, a single value read as a list of one, nothing for null
    or absent - each exactly as written."""
    if value is None:
        return []
    return list(value) if isinstance(value, list) else [value]


def resolve_pointers(value: object, diagnoses: object) -> list[tuple[object, Optional[str]]]:
    """[(each pointer of ``value`` exactly as written, the D or E line of ``diagnoses`` - a round's stored diagnosis
    rows - it names, or None)]: a pointer names the line whose label it is, compared as a review's line is (white space
    and letter case aside); one that is no string, or names no line, names no diagnosis - shown "names no diagnosis" and
    listed for the console (dangling_pointers). The one reading of a pointer: the page, the reports and the console all
    call it. Nothing chooses between or replaces pointers (D-F-32)."""
    labels = ({row['line'] for row in diagnoses if isinstance(row, dict) and isinstance(row.get('line'), str)}
              if isinstance(diagnoses, list) else set())
    return [(item, _key(item) if isinstance(item, str) and _key(item) in labels else None)
            for item in pointer_items(value)]


def dangling_pointers(codes: object, diagnoses: object) -> list[dict]:
    """The diagnosis pointers of a round's code rows (as stored) that name no diagnosis of the round (resolve_pointers),
    for the operator console beside dangling_references, in the rows' order: each {'item' (the line: "L1", "M1"),
    'whose' ('reader' or 'checker', who listed the line, for its own pointers; 'second check' for the pointers an L
    row's second check keeps, its review's correct_diagnosis_pointers), 'pointer' (exactly as written)}."""
    out = []
    for row in codes if isinstance(codes, list) else ():
        if not isinstance(row, dict):
            continue
        check = row.get('second_check') if isinstance(row.get('second_check'), dict) else {}
        for whose, value in ((row.get('listed_by'), row.get('diagnosis_pointers')),
                             ('second check', check.get('diagnosis_pointers'))):
            out += [{'item': row.get('line'), 'whose': whose, 'pointer': written}
                    for written, line in resolve_pointers(value, diagnoses) if line is None]
    return out


def unplaced_diagnosis_reviews(diagnoses: object, checker: object) -> list[dict]:
    """The diagnosis reviews of a round that belong to no D line - the combination's own placement (_dx_place) over the
    round's stored diagnosis rows - in the checker's order: each {'number' (its place in diagnosis_reviews, from 1),
    'review' (exactly as written), 'reason' (as read; None for one that cannot be read)}. Each sent every D and E line
    to review and no code line (D-X-52); the page reads its reason as a note on the encounter. A D row that took the
    second check's code (D-R32-5 (b), 'listed_code') is placed by the code it listed, as the combination placed its
    reviews - adoption needs every one of them placed there (refutation round 2, L-r2-1-0)."""
    by_label = ({row['line']: ({**row, 'code': row['listed_code']} if isinstance(row.get('listed_code'), str) else row)
                 for row in diagnoses if isinstance(row, dict) and row.get('listed_by') == 'reader'
                 and isinstance(row.get('line'), str) and isinstance(row.get('code'), str)}
                if isinstance(diagnoses, list) else {})
    reviews = checker.get('diagnosis_reviews') if isinstance(checker, dict) else None
    out = []
    for number, item in enumerate(_dx_items(reviews), start=1):
        review = _dx_review(item)
        if review is None:
            out.append({'number': number, 'review': item, 'reason': None})
        elif _dx_place(review, by_label) is None:
            out.append({'number': number, 'review': item, 'reason': review['reason']})
    return out


def citations(reader_message: object, checker_message: object, *, diagnoses: bool = False,
              form_read: bool = True, taken: Optional[GapLines] = None) -> dict[str, list[dict]]:
    """{line: [{'text', 'page', 'source'}]} from both messages' citations (module docstring); ``_document`` for a
    citation no line's section holds. With ``diagnoses`` (release 3), the diagnosis sections file their citations under
    the D and E lines too - only when the round's diagnosis sections can be read exactly (diagnosis_sections_read,
    D-X-83: else no citation is filed under a D or E line) - and a marker-like line ends the section it is in (module
    docstring: Diagnoses). ``form_read`` (S2's eighth repair, the lead's D1096; studio.jobs gives it only in an
    anesthesia round): False when a gap in the round's diagnosis part leaves its diagnoses unread (form_reads) - no
    citation is then filed under a D or E line either, exactly as with unread sections; True for every other round.
    ``taken`` (S2's tenth repair, R10-1; studio.jobs gives it only in an anesthesia round, gap_lines): the sections read
    past the gaps, as round_reads reads them for the combination and the corrections - a marker naming a line a named
    gap took away is the gap's, and what its section cites goes under ``_document`` (no line of the round holds that
    label), every other section's as before; without it every round's citations are as before."""
    found: dict[str, list[dict]] = {}
    reader_codes = _line_codes(reader_message, 'reader', diagnoses)
    every_code = {**reader_codes, **_line_codes(checker_message, 'checker', diagnoses)}
    read = diagnoses and form_read and _round_read(reader_message, checker_message, reader_codes, every_code, taken)
    for message, role, codes in ((reader_message, 'reader', reader_codes), (checker_message, 'checker', every_code)):
        source = role
        blocks, offset = [], 0
        for block in _blocks(message):
            if block.get('type') != 'text' or not isinstance(block.get('text'), str):
                continue
            blocks.append((offset, offset + len(block['text']), block))
            offset += len(block['text'])
        text = ''.join(block['text'] for _, _, block in blocks)
        events = _section_events(text, role, codes, diagnoses, read)
        offsets = [offset for offset, _ in events]
        for start, end, block in blocks:
            key = _section_of(events, offsets, start, end)
            for cited in block.get('citations') or ():
                if not isinstance(cited, dict) or not isinstance(cited.get('cited_text'), str):
                    continue
                page = cited.get('start_page_number') if cited.get('type') == 'page_location' else None
                found.setdefault(key, []).append({'text': cited['cited_text'],
                                                  'page': page if type(page) is int else None, 'source': source})
    return found


# --- lines ---------------------------------------------------------------------------------------------------------

def _reader_lines(reader: dict) -> list[dict]:
    """The reader's code lines L1..Ln as shown, in its list's order; Unreadable when one cannot be read."""
    return [_line(item, 'reader code', f'{READER_LINE}{number}', READER_STATUSES)
            for number, item in enumerate(reader.get('codes') or (), start=1)]


def _missed_lines(checker: dict) -> list[dict]:
    """The checker's missed codes as lines M1..Mk, in its list's order; Unreadable when one cannot be read."""
    missed = checker.get('missed_codes')
    return [_line(item, 'missed code', f'{MISSED_LINE}{number}', MISSED_STATUSES)
            for number, item in enumerate(missed if isinstance(missed, list) else (), start=1)]


def _line(item: object, role: str, label: str, statuses: tuple) -> dict:
    """One code line as shown (module docstring: shape); ``asked`` - the questions it writes on itself (_Own), in its
    "question" and then in its question_ids - ``refs`` - the ids it names - and ``named`` - the round's questions those
    ids name (set by the combination) - are the combination's and never stored."""
    if not isinstance(item, dict):
        raise Unreadable(f'{role} {label} is not an object')
    code = _written_code(item.get('code'))
    if not isinstance(code, str) or not _CODE.fullmatch(code):
        raise Unreadable(f'{role} {label} names no code of the code shape')
    where = f'{role} {label} ({item["code"]})'  # as written
    own = item.get('line')
    if own is not None and not (isinstance(own, str) and (not own.strip() or _key(own) == label)):
        raise Unreadable(f'{where} names itself as another line than its place in the list')
    if item.get('status') not in statuses:
        raise Unreadable(f'{where} has a status it was not given')
    asked, refs = _own_questions(item, where)
    return {'line': label, 'code': code, 'units': _units(item.get('units'), where),
            'modifiers': _modifiers(item.get('modifiers'), where), 'listed_status': item['status'],
            'reason': _reason(item.get('reason'), where), 'question': _question_text([own.text for own in asked]),
            'evidence': _evidence(item.get('evidence')), 'asked': asked, 'refs': refs}


# what a line or a review carries for the combination only; 'pointers' - a review's correct_diagnosis_pointers as
# written - is set only when diagnoses are read (release 3), and stored on its line's second check as its
# diagnosis_pointers (combine), never here
_UNSTORED = ('asked', 'refs', 'named', 'pointers', 'said')


def _stored(line: dict) -> dict:
    return {key: value for key, value in line.items() if key not in _UNSTORED}


def _line_codes(message: object, role: str, diagnoses: bool = False) -> dict[str, str]:
    """{line: code} of the lines a message's final JSON lists (the reader's L lines; the checker's M lines) - with
    ``diagnoses`` (release 3), its diagnosis lines too (the reader's D lines; the checker's E lines), each code as
    read - or {} when it cannot be read: its citations are then filed under no line."""
    try:
        parsed = _final_object(message, role)
        lines = _reader_lines(parsed) if role == 'reader' else _missed_lines(parsed)
    except Unreadable:
        return {}
    codes = {line['line']: line['code'] for line in lines}
    if diagnoses:
        key, letter = ('diagnoses', DX_LINE) if role == 'reader' else ('missed_diagnoses', DX_MISSED_LINE)
        codes.update({line['line']: line['code'] for line in _dx_lines(parsed, key, letter)[0]})
    return codes


# --- shapes ---------------------------------------------------------------------------------------------------------

def _blocks(message: object) -> list[dict]:
    content = message.get('content') if isinstance(message, dict) else None
    return [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []


def _final_object(message: object, role: str) -> dict:
    parsed = last_json(message_text(message))
    if not isinstance(parsed, dict):
        raise Unreadable(f'the {role} answer holds no final JSON object that can be read')
    return parsed


def _review(item: object) -> dict:
    """A review as the combination reads it: the line it names (None when it names none), its code and verdict (as
    written, when it is text); Unreadable when it names no code (a review cannot be dropped without the customer being
    told it was never written) or a field it shows has another shape (module docstring)."""
    if not isinstance(item, dict) or not isinstance(item.get('code'), str) or not item['code'].strip():
        raise Unreadable('a review names no code')
    line, verdict = item.get('line'), item.get('verdict')
    asked, refs = _own_questions(item, 'a review')
    return {'line': _key(line) if isinstance(line, str) else None, 'code': _written_code(item['code']),
            'verdict': verdict if isinstance(verdict, str) else None,
            'reason': _reason(item.get('reason'), 'a review'), 'question': _question_text([own.text for own in asked]),
            'correct_code': _written_code(_str(item.get('correct_code'))),
            'correct_units': _plain_units(item.get('correct_units')),
            'correct_modifiers': _strings(item.get('correct_modifiers')),
            'correct_status': _str(item.get('correct_status')), 'evidence': _evidence(item.get('evidence')),
            'asked': asked, 'refs': refs}


def _shown_review(found: list[dict], agrees: bool, contrary: bool = False) -> Optional[dict]:
    """The review the second check of a reader line shows: None when no review belongs to it; with more than one, the
    first that disagrees exactly, else the first whose verdict is neither agree nor disagree (no clear verdict), else -
    when all agree - the first. Release 3.2 (D-R32-1 (d) as amended by refutation round 1, L-r1-1-0): with
    ``contrary`` - a line D-R32-1 (a) or (b) holds for what a review states, in a round coded with ICD-10 on - when all
    agree, the first that states a field contrary to the line (_said), else the first, so the second check of such a
    line shows that review; every other line shows what release 3 shows, and with it the answer step's requests."""
    if not found:
        return None
    if agrees:
        return next((review for review in found if _contrary(review.get('said'))), found[0]) if contrary else found[0]
    return next((review for review in found if review['verdict'] == DISAGREE), None) or next(
        (review for review in found if review['verdict'] != AGREE), found[0])


def _said(item: dict, line: dict, fields: tuple, diagnosis: bool = False, shapes: Optional[dict] = None,
          ordered: bool = False) -> dict:
    """What the review ``item`` (as written) states of the ``line`` it belongs to (as read), for each of ``fields``
    (release 3.2, D-R32-1): True when it states the line's own value, False when it states another, None when it states
    nothing - the field is absent, null or blank (a string of white space). A value is read losslessly as the line's
    own field is read: correct_code as the code it names (a string, or an integer read as its decimal string; the CPT
    book's marks set aside, or with ``diagnosis`` read dotted; letter case and surrounding white space aside),
    correct_units as a whole number (an integer of zero or more, or a string of digits only), correct_modifiers as a
    multiset (string items with letter case and surrounding white space aside, integer items as their decimal strings,
    blank items removed; a line whose modifiers were not given has none), correct_status exactly; a value in any other
    shape states another value, so it can only hold. Pointers are not among the fields (guideline-5 carries a pointer
    dispute in the verdict). Plumbing only: it compares what Fable wrote with what Fable wrote, and reads no meaning
    (D358). ``shapes`` (S2's tenth repair, R10-2, the lead's D1105, the rulings' Clarification 9; given only in an
    anesthesia round, _STATED_FORMS): {field: the form's value of it} - a field written in a shape the form does not
    give it (a code as a list, an object or a number, a status as a list, modifiers as one text, units as text) states
    nothing, as the field left out does, and never another value: it is a gap (form_gaps), which holds the round. It
    read as another value until then, so a not_supported line whose review agreed and stated correct_status ready of
    that very code stayed not_supported (D-R32-1 (b)) where the same review with its correct_code left out sent it to
    a person. Without it every round reads as before. ``ordered`` (the anesthesia build's S5, item 3 - the plan's
    section 5; given only in an anesthesia round): correct_modifiers compared with the line's in order - the claim's
    order, the pricing modifier first and physical status last (A8) - not as a multiset, each item read as above, so the
    same modifiers in another order state other modifiers; without it they are a multiset, as before."""
    out = {}
    for field in fields:
        value = item.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            out[field] = None
        elif shapes is not None and not _in_shape(shapes[field], value):  # S2's tenth repair (R10-2): a gap
            out[field] = None
        elif field == 'correct_code':
            out[field] = _said_code(value, diagnosis) == _key(line['code'])
        elif field == 'correct_units':
            units = _said_units(value)
            out[field] = units is not None and units == line.get('units')
        elif field == 'correct_modifiers':
            modifiers = _said_modifiers(value, ordered)
            out[field] = modifiers is not None and modifiers == _said_modifiers(line.get('modifiers') or [], ordered)
        else:
            out[field] = value == line.get('listed_status')
    return out


def _said_code(value: object, diagnosis: bool) -> Optional[str]:
    """A correct_code as _said compares it with a line's code (as compared, _key), or None when it names no code."""
    if type(value) is int:
        value = str(value)
    if not isinstance(value, str):
        return None
    code = diagnosis_code(value.strip()) if diagnosis else _written_code(value.strip())
    return _key(code) if isinstance(code, str) else None


def _said_units(value: object) -> Optional[int]:
    """A correct_units as a whole number - an integer of zero or more, or a string of digits only - else None."""
    if type(value) is int:
        return value if value >= 0 else None
    if isinstance(value, str) and _DIGITS.fullmatch(value):
        try:
            return int(value)
        except ValueError:  # more digits than an integer may be read from
            return None
    return None


def _said_modifiers(value: object, ordered: bool = False) -> Optional[list]:
    """Modifiers as a multiset (a sorted list) - or, ``ordered`` (the anesthesia build's S5, an anesthesia round's), as
    written, in order -, each item with letter case and surrounding white space aside, an integer item as its decimal
    string, blank items removed; None when ``value`` is no list or holds an item of another shape. S8's repair (L4-4,
    the lead's D1176 (4), the rulings' Clarification 11): ``ordered`` reads the first and the last item in place and
    those between as a multiset (sorted) - the texts order the pricing modifier first and the physical status last
    (A8), and nothing between them, so the informational modifiers' order among themselves states nothing."""
    if not isinstance(value, list):
        return None
    out = []
    for item in value:
        if type(item) is int:
            item = str(item)
        if not isinstance(item, str):
            return None
        if item.strip():
            out.append(item.strip().casefold())
    if not ordered:
        return sorted(out)
    return out if len(out) < 3 else [out[0], *sorted(out[1:-1]), out[-1]]


def _contrary(said: Optional[dict]) -> bool:
    """Whether a review states a field contrary to its line (_said; nothing read, nothing stated)."""
    return any(value is False for value in (said or {}).values())


def _exact(review: dict) -> bool:
    """Whether a review is an exact agreement (release 3.2, D-R32-1): it says exactly agree and states no field
    contrary to its line."""
    return review['verdict'] == AGREE and not _contrary(review.get('said'))


def _disputed(found: _CombinedDiagnoses) -> set:
    """The diagnosis lines a round's second check disputes and a person must still decide (release 3.2, D-R32-6 as
    amended by refutation round 1, L-r1-0-0): a D line at least one of whose diagnosis reviews is not an exact
    agreement - a D line with no review is held for that, never disputed - and every E line, which only the checker
    listed; each only while the round holds it for a person - its status needs_review, and a decision can be recorded
    on it (studio.state.decidable_code, the state's one rule). A line a review disputes that the combination leaves
    not_supported or needs_answer, or one whose code no decision can hold (the state counts it as not_supported),
    carries no hold, so it explains no pointer. The statuses read here are final: combine reads them after D-R32-1's
    question rule, and studio.jobs' reading of the official list only ever holds a line."""
    from ..state import decidable_code  # imported here: studio.state reads the models, and this module never does
    out = {row['line'] for row in found.rows if row.get('listed_by') == 'checker'}
    out |= {label for label, reviews in found.matched.items() if not all(_exact(review) for review in reviews)}
    return {row['line'] for row in found.rows
            if row['line'] in out and row['status'] == NEEDS_REVIEW and decidable_code(row)}


def _carried(review: dict, item: object, rows: list, disputed: set) -> bool:
    """Whether a code line's review is a carried disagreement (release 3.2, D-R32-6 as amended by refutation rounds 1 and
    2): its verdict is exactly disagree; it writes all four correct_* fields and none is contrary to the line (_said);
    both pointer lists - the reader's diagnosis_pointers on the line (``item``, as written) and the review's
    correct_diagnosis_pointers - are written, every pointer of the reader's names one of its own D lines of ``rows`` (it
    is given D labels alone and answers before the check lists any E line, so an E label it writes named no diagnosis
    when it was written: refutation round 2, L-r2-0-1) and every pointer of the check's a D or E line of ``rows``
    (resolve_pointers), and the two lists differ; with the ``disputed`` lines that only one of the two names removed
    from both, what remains of the two is equal, in order - a disputed line both name, in whatever places, explains no
    difference between them: its own dispute carries its code, not the line's primary or sequence (L-r1-0-1); the
    check's list names at least one line - an empty one says no listed diagnosis supports the code, a signal against the
    line itself (L-r1-0-3); and the primaries (each list's first) are equal, or the reader's primary is a disputed line
    the check's list leaves out. Plumbing only: it compares what Fable wrote with what Fable wrote (D358)."""
    said = review.get('said') or {}
    if review['verdict'] != DISAGREE or any(said.get(field) is not True for field in STATED):
        return False
    written = item.get('diagnosis_pointers') if isinstance(item, dict) else None
    if written is None or review.get('pointers') is None:
        return False
    # the reader's pointers name only its own D lines: it is given D labels alone and answers before the check lists
    # any E line, so an E label it writes named no diagnosis when it was written (refutation round 2, L-r2-0-1)
    mine = resolve_pointers(written, [row for row in rows if row.get('listed_by') == 'reader'])
    theirs = resolve_pointers(review['pointers'], rows)
    if any(label is None for _pointer, label in mine + theirs):
        return False
    mine, theirs = [label for _pointer, label in mine], [label for _pointer, label in theirs]
    disputed = disputed & (set(mine) ^ set(theirs))  # a dispute explains a pointer only where one list leaves it out
    if mine == theirs or [label for label in mine if label not in disputed] != [
            label for label in theirs if label not in disputed]:
        return False
    return bool(mine) and bool(theirs) and (mine[0] == theirs[0] or mine[0] in disputed)


def _held(listed: object, found: list[dict]) -> bool:
    """Release 3.2 (D-R32-1 (a), (b)), for a line release 2's rule keeps - every review that belongs to it says exactly
    agree: whether it goes to a person for what a review of it states. A ready line does when a review states a field
    contrary to it (a); a not_supported line when a review gives correct_status ready or needs_answer and no correct_code
    contrary to it - one read then supports that very code (b); a needs_answer line never (c)."""
    if listed == READY:
        return any(_contrary(review.get('said')) for review in found)
    if listed == NOT_SUPPORTED:
        return any(review.get('correct_status') in (READY, NEEDS_ANSWER) and (review.get('said') or {}).get(
            'correct_code') is not False for review in found)
    return False


def _waiting(lines: list[dict], missed: list[dict], matched: dict[str, list[dict]]) -> set:
    """The anesthesia build's S2, its second clinical refutation (R2-CLIN-1, R2-CLIN-2; the lead's Clarification 2,
    "waiting stays waiting"), read only in an anesthesia round (combine with ``anesthesia``): the labels of the code
    lines that wait for the office's answer whatever the second check says - a reader line the reader listed
    needs_answer, whatever the reviews that belong to it or reach it say; a reader line a review that belongs to it
    marks correct_status needs_answer, exactly as written (as _held reads it); and a missed code the checker listed
    needs_answer. Release 2's rule sends a line a review disputes to a person, and every missed code: in an anesthesia
    round such a line could then be approved before the office answered who directed the anesthesia (the owner's D960:
    direction is never guessed). A hold toward the office's answer only: the line's code, units, modifiers, reason,
    quotes and second check are as without it. Read after every rule a DX round applies (S2's third clinical re-attack,
    R3-CLIN-3), from the reviews as placed (``matched``), so it changes no other line and no question's lines."""
    out = {line['line'] for line in lines if line['listed_status'] == NEEDS_ANSWER
           or any(review['correct_status'] == NEEDS_ANSWER for review in matched[line['line']])}
    return out | {line['line'] for line in missed if line['listed_status'] == NEEDS_ANSWER}


def _timed(codes: list[dict], written: list) -> set:
    """S2's fourth repair, R4-CLIN-3 (the lead's decision after the third repair's re-attack; the plan's S5 floor under
    D960's always-ask rule, brought forward), read only in an anesthesia round made before any office answer (combine's
    ``answered`` False): the labels of the code lines - the reader's lines and the checker's missed codes, ``codes`` as
    the DX reading left them, ``written`` their blocks as written, in the same order - whose block declares a line paid
    by anesthesia time (_TIME_KIND) and whose status is ready or needs_review. S2's fifth repair, R5-CLIN-1 (the lead's
    D1072, the rulings' Clarification 4): the kind is read from the block as written (_declared_kind), whether or not
    the rest of the block reads - it was read from the block as anesthesia_block reads it, so a near miss (one field
    outside its values) that still declared a time line left its line decidable before the office answered. Each waits
    for the office's answer as any waiting line does (_waiting), whatever its reviews say and whether or not a review is
    placed on it: on a question of the round that names it, else on CPT Studio's own question, and in a round that asked
    the office nothing it goes to a person with DIRECTION_UNASKED (the lead's Clarification 2) - so a time line with a
    pricing modifier written before the office answered the direction facts is never decidable in round 1. Keyed on the
    kind the line's own block declares - Fable's answer -, never on its code: no code family, code list or code rule is
    read (D956, D358, D568). A line whose block cannot be read at all - none, no object, an object whose "kind" is not
    exactly that word - declares no kind, so it keeps the unread block's own rule alone (a ready one to a person,
    ANESTHESIA_UNREAD); a not_supported or needs_answer line is not moved by it. A hold only moves a line toward the
    office's answer or a person: its code, units, modifiers, reason, quotes and second check are as without it (D390
    (c))."""
    return {row['line'] for row, value in zip(codes, written)
            if _declared_kind(value) == _TIME_KIND and row['status'] in (READY, NEEDS_REVIEW)}


def _declared_kind(value: object) -> Optional[str]:
    """S2's fifth repair, R5-CLIN-1 (the lead's D1072, the rulings' Clarification 4), read only by the floor (_timed):
    the kind a line's anesthesia block declares as written - ``value``, the reader's line's or the missed code's own
    "anesthesia" value, never the block as anesthesia_block reads it - its "kind" when it is an object and that field is
    text, compared by the floor exactly (no letter case or white space set aside); None for anything else, a block that
    cannot be read at all. Nothing else of the block is read here, and nothing is converted."""
    kind = value.get('kind') if isinstance(value, dict) else None
    return kind if isinstance(kind, str) else None


def _priced(codes: list[dict]) -> set:
    """S8's repair, L4-1 (the lead's D1176 (2), the rulings' Clarification 11), read only in an anesthesia round, beside
    _timed: the labels of the code lines - the reader's lines and the checker's missed codes, ``codes`` as the DX
    reading left them - whose own modifiers carry a pricing modifier that rests on the direction facts
    (_direction_priced) and whose status is ready or needs_review, whatever kind their block declares and whether or
    not it reads. Each waits for the office's answer as a time line does: a no_time line, a supervision line or an
    add-on of no time on a guessed pricing modifier was decidable before the office answered until then. Read from the
    line's own modifiers, as Fable wrote them, never its code (D956, D358, D568). A hold only moves a line toward the
    office's answer or a person (D390 (c))."""
    return {row['line'] for row in codes
            if row['status'] in (READY, NEEDS_REVIEW) and _direction_priced(row.get('modifiers'))}


def _direction_priced(modifiers: object) -> bool:
    """Whether a line's ``modifiers`` as stored (_modifiers: text items as written) carry one of PRICING_MODIFIERS: an
    item read with its compatibility forms folded (NFKC), letter case and white space aside, and parted at any mark
    between letters and digits - so one text holding two modifiers ("QZ-P2") is read as both."""
    if not isinstance(modifiers, list):
        return False
    return any(part.upper() in PRICING_MODIFIERS for item in modifiers if isinstance(item, str)
               for part in _MODIFIER_PARTS.split(unicodedata.normalize('NFKC', item)))


class PriorQuestion(NamedTuple):
    """S8's repair, L1-CLIN-1 and L4-2 (the lead's D1176 (1), the rulings' Clarification 11): one question of the
    previous round the office could answer (prior_round): its id there (q1, q2, ..), the labels of the lines it named
    there - None when they cannot be read, so it may concern any line - and their codes (as compared, _key), and whether
    the office answered it."""
    id: object
    lines: Optional[tuple]
    codes: tuple
    answered: bool


class PriorRound(NamedTuple):
    """The previous round of an answered anesthesia round as combine reads it (``prior``; prior_round): ``questions`` -
    each of its questions the office could answer (PriorQuestion), in its order, or None when that round or its
    questions cannot be read, so every line the floor holds waits - and ``direction_lines`` - the labels of its code
    lines whose own fields rest on the direction facts (_direction_line)."""
    questions: Optional[tuple]
    direction_lines: frozenset


def prior_round(questions: object, codes: object, answers) -> PriorRound:
    """S8's repair, L1-CLIN-1 and L4-2 (the lead's D1176 (1), the rulings' Clarification 11): the previous round of an
    answered anesthesia round - the last one coded before it, as studio.jobs reads it - from its stored ``questions``
    and code rows (``codes``), and ``answers``: for each answer the office gave on that round, the question it was given
    for, as recorded with it (studio.models.CodingAnswer.question - the question as asked, the round's stored text
    copied whole by studio.decisions.record_answers and record_changes). The questions the office could answer are those
    studio.decisions.round_questions offers - an object whose text is not blank (blank_question) -, each with its id and
    lines: matched by ids and lines, never by reading a question's words. An answer belongs to the question of its round
    it was given for; two questions of the round that hold the same text cannot be told apart, so they count as answered
    only when there are as many answers given for that text as questions holding it (fail closed). Questions that are
    no list, or code rows that are no list, read as a round that cannot be read (questions None)."""
    if not isinstance(questions, list) or not isinstance(codes, list):
        return PriorRound(None, frozenset())
    asked = [item for item in questions
             if isinstance(item, dict) and isinstance(item.get('text'), str) and not blank_question(item['text'])]
    given = Counter(text for text in answers or () if isinstance(text, str))
    holding = Counter(item['text'] for item in asked)
    out = []
    for item in asked:
        lines, written = item.get('lines'), item.get('codes')
        lines = (tuple(label for label in lines if isinstance(label, str))
                 if isinstance(lines, list) and all(isinstance(label, str) for label in lines) else None)
        out.append(PriorQuestion(item.get('id'), lines, tuple(_key(code) for code in written if isinstance(code, str))
                                 if isinstance(written, list) else (), given[item['text']] >= holding[item['text']]))
    return PriorRound(tuple(out), frozenset(row['line'] for row in codes if isinstance(row, dict)
                                            and isinstance(row.get('line'), str) and _direction_line(row)))


def _direction_line(row: dict) -> bool:
    """S8's repair, L1-CLIN-1 and L4-2: whether a code row of the previous round is one the direction facts rest on, by
    its own fields - its block (as stored, as anesthesia_block read it) declares a time line or one of no time, or did
    not read (or the round wrote none: fail closed), or its modifiers carry a pricing modifier (_direction_priced). A
    qualifying circumstance or a line reported apart (_APART_KINDS) carrying none is not, so a question about it alone -
    a block's purpose, the payer of a qualifying circumstance - never keeps the anesthesia lines waiting."""
    block = row.get(ANESTHESIA_BLOCK)
    kind = block.get('kind') if isinstance(block, dict) else None
    return kind not in _APART_KINDS or _direction_priced(row.get('modifiers'))


def _unanswered(codes: list[dict], floor: set, prior: Optional[PriorRound]) -> set:
    """S8's repair, L1-CLIN-1 and L4-2 (the lead's D1176 (1), the rulings' Clarification 11), read only in an answered
    anesthesia round: the labels of the lines in ``floor`` - the floor's lines not waiting by their own reads - that a
    question of the previous round (``prior``) concerns and the office left unanswered, each of which waits, with
    DIRECTION_UNANSWERED. A question concerns a line when it named no line, or that line there (its label, or its code),
    or a code line there the direction facts rest on (_direction_line): any of those may have asked them, and a
    question's words are never read. ``prior`` None (a caller that read no previous round): none, as before; a previous
    round that cannot be read (questions None): every one."""
    if prior is None:
        return set()
    if prior.questions is None:
        return set(floor)
    out = set()
    for row in codes:
        if row['line'] in floor and any(not question.answered and _concerns(question, row, prior.direction_lines)
                                        for question in prior.questions):
            out.add(row['line'])
    return out


def _concerns(question: PriorQuestion, row: dict, direction_lines: frozenset) -> bool:
    """Whether a question of the previous round concerns a line of this one (_unanswered): it named no line, or lines
    that cannot be read; it named the line's label or code; or it named a line the direction facts rest on there."""
    if not question.lines:
        return True
    return (row['line'] in question.lines or _key(row['code']) in question.codes
            or any(label in direction_lines for label in question.lines))


def _left_not_supported(lines: list[dict], matched: dict[str, list[dict]], reached: dict[str, int]) -> frozenset:
    """S8's repair, L4-5 (the lead's D1176 (5), the rulings' Clarification 11), read only in an anesthesia round: the
    labels of the reader's lines both reads leave not supported, which the one-primary check never counts
    (_block_holds' ``left``) - a line the reader listed not_supported that no review placed elsewhere reaches (by its
    label or its code: ``reached``) and whose reviews (``matched``) each rule it not_supported too - stating
    correct_status not_supported, whatever the verdict, or agreeing and stating no status - or that no review is placed
    on (left unreviewed). Whatever status the combination gave such a line stands; a line a review says is supported, or
    disputes stating no status, still counts."""
    def rules_it_out(review):
        status = review['correct_status']
        return status == NOT_SUPPORTED or (review['verdict'] == AGREE and not (status or '').strip())
    return frozenset(line['line'] for line in lines if line['listed_status'] == NOT_SUPPORTED
                     and not reached[line['line']] and all(rules_it_out(review) for review in matched[line['line']]))


def _block_holds(codes: list[dict], blocks: list, service_date: Optional[date],
                 left: frozenset = frozenset()) -> dict[str, list[str]]:
    """The anesthesia build's S5, item 1 (the plan's section 6; the rulings' "Holds never change a line"), read only in
    an anesthesia round, last but the gaps (combine with ``anesthesia``): {the label of a code line - a reader's line or
    a missed code, ``codes`` as the round's rules left them, ``blocks`` their blocks as anesthesia_block reads them, in
    the same order -: the sentences of the checks its block fails, in order}. A line whose block cannot be read is
    checked by none of them: the unread block's rule holds it already (ANESTHESIA_UNREAD). Each check compares what the
    reply wrote with what the reply wrote, or with the round's date of service, and reads no code, code family, code
    list or payer rule (D358, D568; the plan's section 6 exclusions):
    - the times (_times): each segment stops after it starts, and the segments run forward within a day - in order, not
      overlapping, passing midnight once at most;
    - minutes are the sum of the segments: a block that gives minutes and no segment, or minutes that are not the sum of
      segments that run forward, is held (TIMES_NO_SEGMENTS, TIMES_NOT_THE_SUM);
    - a line paid by anesthesia time - the kind its block declares, never its code - gives no units (the plan's
      settlement a: its units null) and, when ready, minutes; a line of any other kind gives no minutes (A8: "on any
      other line, minutes are null");
    - the block's date, when it gives one, is the round's date of service, when the round has one (``service_date``,
      studio.jobs' _lists_date: the date a member corrected, else the one typed at upload) - with either unknown there
      is nothing to compare, and nothing is held for it;
    and across the round's lines, among those the round has not ruled not_supported - each a code considered and not
    chosen (A2), never billed - whose blocks read (S5, item 1, the same section's last three):
    - one primary time line per provider: two or more lines paid by anesthesia time that are no add-on (add_on_to null)
      naming one provider, as the record names them, are each held, naming the others (TWO_PRIMARIES) - S8's repair
      (L4-5, the lead's D1176 (5)): never counting a line in ``left``, one both reads leave not supported
      (_left_not_supported), whatever status the combination gave it;
    - an add-on names a listed primary: a line whose add_on_to names no line of the round, a line that is an add-on
      itself (itself among them), a line whose block cannot be read, or a line the round rules not_supported, is held
      (ADD_ON_NO_LINE, ADD_ON_TO_AN_ADD_ON, ADD_ON_TO_UNREAD, ADD_ON_TO_NOT_SUPPORTED);
    - one code on two providers' time lines has equal minutes: the time lines of one code (case and white space aside)
      naming more than one provider and giving more than one number of minutes (none among them) are each held
      (MINUTES_APART).
    combine moves only a ready line it lists here - to needs_review, with these sentences as CPT Studio's reason -, so
    "when ready" is the moving rule's; a line of any other status, and everything of a line but its status and reason,
    are as without them (D390 (c): nothing may narrow or drop a code Fable writes)."""
    out = {}

    def hold(label, text):
        out.setdefault(label, []).append(text)

    for row, block in zip(codes, blocks):
        if block is None:
            continue
        found, total = _times(block['segments'])
        minutes = block['minutes']
        if minutes is not None and not block['segments']:
            found.append(TIMES_NO_SEGMENTS.format(minutes=minutes))
        elif minutes is not None and total is not None and minutes != total:
            found.append(TIMES_NOT_THE_SUM.format(minutes=minutes, total=total))
        if block['kind'] == _TIME_KIND:
            if row['units'] is not None:
                found.append(TIME_LINE_UNITS.format(units=row['units']))
            if minutes is None:
                found.append(TIME_LINE_NO_MINUTES)
        elif minutes is not None:
            found.append(OTHER_LINE_MINUTES.format(minutes=minutes))
        if block['date'] is not None and service_date is not None and block['date'] != service_date.isoformat():
            found.append(DATE_NOT_THE_SERVICE_DATE.format(date=block['date'], service=service_date.isoformat()))
        for text in found:
            hold(row['line'], text)
    lines = {row['line']: (row, block) for row, block in zip(codes, blocks)}
    listed = [(row, block) for row, block in zip(codes, blocks) if block is not None and row['status'] != NOT_SUPPORTED]
    primaries = {}
    for row, block in listed:
        if block['kind'] == _TIME_KIND and block['add_on_to'] is None and row['line'] not in left:
            primaries.setdefault(block['provider'], []).append(row['line'])
    for provider, labels in primaries.items():
        for label in labels if len(labels) > 1 else ():
            hold(label, TWO_PRIMARIES.format(others=_and([other for other in labels if other != label]),
                                             provider=provider))
    for row, block in listed:
        primary = block['add_on_to']
        if primary is None:
            continue
        named, named_block = lines.get(primary, (None, None))
        text = (ADD_ON_NO_LINE if named is None else ADD_ON_TO_UNREAD if named_block is None
                else ADD_ON_TO_AN_ADD_ON if named_block['add_on_to'] is not None
                else ADD_ON_TO_NOT_SUPPORTED if named['status'] == NOT_SUPPORTED else None)
        if text is not None:
            hold(row['line'], text.format(primary=primary))
    by_code = {}
    for row, block in listed:
        if block['kind'] == _TIME_KIND:
            by_code.setdefault(_key(row['code']), []).append((row, block))
    for group in by_code.values():
        providers, given = {block['provider'] for _row, block in group}, {block['minutes'] for _row, block in group}
        if len(providers) > 1 and len(given) > 1:
            text = MINUTES_APART.format(code=group[0][0]['code'], lines=', '.join(row['line'] for row, _block in group),
                                        minutes=', '.join('none' if block['minutes'] is None else str(block['minutes'])
                                                          for _row, block in group))
            for row, _block in group:
                hold(row['line'], text)
    return out


def _and(items: list[str]) -> str:
    """Line labels as a sentence names them: 'L2', 'L2 and L3', 'L2, L3 and L4' (and so any names)."""
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def _stated_holds(checker: dict, by_label: dict[str, dict], every: list[dict], codes: list[dict],
                  blocks: list) -> dict[str, list[str]]:
    """The anesthesia build's S5, item 2 (the plan's section 5: "a review that states different minutes, segments, kind,
    provider or add_on_to holds a ready line"), read only in an anesthesia round, beside _block_holds: {the label of a
    reader line whose block reads: CPT Studio's sentence} for each line a review placed on it (combine's own placement:
    _review, _placement - its line and its code; ``by_label`` and ``every`` as combine reads them) states other
    anesthesia details of - its correct_anesthesia read field by field against the line's block as read (_states_other),
    the fields it states otherwise named in the form's order (STATED_ANESTHESIA) -, or states them in a value that is no
    object at all (STATED_ANESTHESIA_UNREAD: what it states cannot be read, so it can only hold, as D-R32-1 reads a
    stated field of another shape in every other round). A correct_anesthesia left out, null or blank states nothing, as
    a correct_* field left out does (_said): it is no key the form walk requires (_FORM_UNREAD), so a review that leaves
    it out says nothing of the block, never that it agrees. Whatever its verdict - a disagreement leaves a line ready
    only where D-R32-6 carries it -, combine moves only a ready line, to needs_review, its block's own sentences first;
    nothing of the line changes (the anesthesia build's S6: the shown review's details, read whole as a line's block
    is, are kept on the line's second check for the page alone - never read by a hold or a decision). The date,
    physical status, mode and procedure a review states are not read here (the plan names five fields)."""
    block_of = {row['line']: block for row, block in zip(codes, blocks)}
    out = {}
    for item in checker.get('reviews') or ():
        label, _hits = _placement(_review(item), by_label, every)
        block = block_of.get(label) if label is not None else None
        stated = item.get(CORRECT_ANESTHESIA) if isinstance(item, dict) else None
        if block is None or stated is None or (isinstance(stated, str) and not stated.strip()):
            continue
        if not isinstance(stated, dict):
            text = STATED_ANESTHESIA_UNREAD
        else:
            fields = [name for field, name in _STATED_ANESTHESIA if _states_other(field, stated, block)]
            if not fields:
                continue
            text = STATED_ANESTHESIA.format(fields=_and(fields))
        if text not in out.get(label, ()):
            out.setdefault(label, []).append(text)
    return out


def _states_other(field: str, stated: dict, block: dict) -> bool:
    """S5, item 2: whether a review's correct_anesthesia (``stated``, an object) states ``field`` otherwise than the
    line's ``block`` (as anesthesia_block reads it). A field it leaves out, or writes as blank text, states nothing;
    null states nothing where the form gives the field no null (kind, provider, segments) and states that null where it
    does (minutes and add_on_to: no minutes, no primary - _STATED_NULLABLE); any other value is read as the block's own
    reading reads it - minutes a whole number, a JSON integer or ASCII digits (_minutes); segments a list of {start,
    stop}, each HH:MM, compared in order; kind, provider and add_on_to text, exactly - and one that cannot be so read
    states another value, so it can only hold. Plumbing only: what Fable wrote compared with what Fable wrote (D358)."""
    if field not in stated:
        return False
    value = stated[field]
    if isinstance(value, str) and not value.strip():
        return False
    if value is None:
        return field in _STATED_NULLABLE and block[field] is not None
    if field == 'minutes':
        read, minutes = _minutes(value)
        return not read or minutes != block['minutes']
    if field == 'segments':
        if not isinstance(value, list) or not all(_segment(item) for item in value):
            return True
        return [(item['start'], item['stop']) for item in value] != [
            (item['start'], item['stop']) for item in block['segments']]
    return value != block[field]


def _times(segments: list) -> tuple[list[str], Optional[int]]:
    """S5, item 1: the times of a block that reads (anesthesia_block: each segment {start, stop}, HH:MM) - (the
    sentences that hold it, their total minutes when they run forward, else None). Each time is read as the first moment
    at or after the time before it - a stop after its own start, a start at or after the stop before it - so a time
    earlier than the one before it passes midnight. The segments run forward when the last stop comes less than a day
    after the first start: that allows one midnight crossing and no more (two need more than a day), and it tells
    segments that overlap or run out of order - which need a day or more read so - from a crossing; else
    TIMES_OUT_OF_ORDER. A segment that stops at its start (0 minutes read so) is TIMES_STOP_AT_START, its first such one
    named. The clock carries no day, so an anesthetic of a day or more reads as out of order and goes to a person."""
    found, first, now, total = [], None, None, 0
    for segment in segments:
        start, stop = _clock_minutes(segment['start']), _clock_minutes(segment['stop'])
        if start == stop and not found:
            found.append(TIMES_STOP_AT_START.format(start=segment['start'], stop=segment['stop']))
        begin = start if now is None else now + (start - now) % _DAY_MINUTES
        first = begin if first is None else first
        now = begin + (stop - start) % _DAY_MINUTES
        total += now - begin
    if now is not None and now - first >= _DAY_MINUTES:
        return found + [TIMES_OUT_OF_ORDER], None
    return found, total


def _clock_minutes(text: str) -> int:
    """A time written HH:MM (_CLOCK, as anesthesia_block reads it) as minutes after midnight."""
    return int(text[:2]) * 60 + int(text[3:])


def _review_questions(codes: list[dict], waiting: set, matched: dict[str, list[dict]],
                      questions: _Questions) -> dict[str, list[str]]:
    """S2's fourth repair, R4-CLIN-1 (the lead's decision), read only in an anesthesia round: {the label of a waiting
    line: the texts to ask about it, in order} - what the DX round's fallback asks about a needs_answer row (_questions),
    since a waiting line is one. ``questions``: the round's questions as the DX reading left them. For each waiting line
    (_waiting) that no question names by today's naming (its affects, or a line's own "question" text), the question
    texts the reviews that belong to it (``matched``) write on themselves - in "question", or as a question object in
    their question_ids - each that is none of the round's questions yet, folded as two questions are one; a text written
    with an id is one of the checker's questions already (_questions), so only those written without one are ever new.
    A text the round asks already is left to that question and never folded into it, so every question of the DX round
    names what it names there (S2's third clinical re-attack, R3-CLIN-3); the line then waits on CPT Studio's own
    question when no question names it. A missed code has no review that belongs to it. Without this, the second check's
    question written on a waiting line's own review was never asked - the round counting as one that asked the office
    nothing, so the never-asked hold sent the line to a person with no question for the office to answer."""
    asked = set(questions.by_text)
    out = {}
    for row in codes:
        if row['line'] not in waiting or questions.names(row['line'], plain=True):
            continue
        texts = [own.text for review in matched.get(row['line'], ()) for own in review['asked']
                 if _folded(own.text) not in asked]
        if texts:
            out[row['line']] = texts
    return out


def _without_held(stored: list[dict], held: set, codes: dict[str, str]) -> list[dict]:
    """S2's fourth repair, R4-CLIN-2 (the lead's decision), read only in an anesthesia round the never-asked hold holds:
    the round's questions as stored (``stored``: the DX reading's, built before any line of it moved) without the lines
    the hold holds for a person (``held``) - a question that named those lines alone is dropped, and one that names
    another line too keeps that line, its codes those of the lines it keeps - and nothing else: every other question,
    CPT Studio's own about a D or E line that SECTIONS_UNREAD moved off needs_answer among them, is the DX round's,
    only its id given again by its place (q1, q2.. in order, as every round's stored ids are). ``codes``: each line's
    code (_Questions.codes). Reading the questions again from the final statuses, as the hold did before, dropped those
    too."""
    out = []
    for question in stored:
        lines = [label for label in question['lines'] if label not in held]
        if question['lines'] and not lines:
            continue
        out.append({**question, 'id': f'q{len(out) + 1}', 'lines': lines,
                    'codes': list(dict.fromkeys(codes[label] for label in lines))})
    return out


def _second_check(shown: Optional[dict], agrees: bool) -> dict:
    """The checker's view of a reader line from the review shown (_shown_review): agrees True or False, or None when no
    review belongs to it."""
    if shown is None:
        return {'agrees': None, 'verdict': None, 'reason': None, 'question': None, 'correct_code': None,
                'correct_units': None, 'correct_modifiers': None, 'correct_status': None, 'evidence': []}
    return {'agrees': agrees,
            **{key: value for key, value in shown.items() if key not in ('line', 'code', *_UNSTORED)}}


class _Asked(NamedTuple):
    """One top-level question as read (module docstring: shape)."""
    text: str
    affects: list[str]  # the codes or line labels it names
    id: Optional[str]  # its id as read (an integer as its decimal string), or None when it has none
    written: object = None  # its id exactly as written (an integer stays an integer), when it has one


class _Own(NamedTuple):
    """A question an item (a line, a missed code or a review) writes on itself (module docstring: shape)."""
    text: str
    id: Optional[str]  # the id of the object it is written as, read as an id is; None for text or an object without one
    written: object  # that id exactly as written, or None
    inline: bool  # written inside question_ids (True) or in "question" (False: today's shape)


class _Refs(NamedTuple):
    """The ids an item names (module docstring: shape) and what it wrote in question_ids that names no question."""
    ids: list[str]  # the ids, each as read (an integer as its decimal string), in order: the id of a question object
    #                 written in its "question" first, then those of its question_ids (its question objects' among them)
    written: list  # each of those ids exactly as written (an integer stays an integer), for the operator console
    unread: list  # the items of question_ids in a shape that names no question, as written


def _asked(parsed: dict, role: str) -> list[_Asked]:
    """An answer's top-level questions (module docstring: shape), blank ones left out; Unreadable for any other shape
    (an id never makes one Unreadable: it is read where it can be, else the question has none)."""
    value = parsed.get('questions')
    if value is None:
        return []
    items = [value] if isinstance(value, dict) else value
    if not isinstance(items, list):
        raise Unreadable(f'the {role} lists its questions in something other than a list')
    out = []
    for item in items:
        if isinstance(item, str):
            text, affects, ident, written = item, [], None, None
        elif isinstance(item, dict) and isinstance(item.get('question'), str):
            text, affects, ident = item['question'], _affects(item.get('affects'), role), _question_id(item.get('id'))
            written = item['id'] if ident is not None else None
        else:
            raise Unreadable(f'the {role} lists a question that is neither text nor an object with a question')
        if not blank_question(text):
            out.append(_Asked(text, affects, ident, written))
    return out


def _question_id(value: object) -> Optional[str]:
    """An id as read: a string that is not blank, or an integer as its decimal string; None for anything else."""
    if isinstance(value, str):
        return None if blank_question(value) else value
    return str(value) if type(value) is int else None


def _own_questions(item: dict, where: str) -> tuple[list[_Own], _Refs]:
    """(The questions an item writes on itself - in its "question", then the question objects of its question_ids -
    and the ids it names: module docstring, shape). Unreadable only for a "question" in no shape it may have; what
    question_ids holds never makes it Unreadable."""
    field = _question_list(item.get('question'), where)
    inline, ids, written, unread = [], [], [], []
    for own in field:  # the id of a question object written in "question" is one the item names
        if own.id is not None:
            ids.append(own.id)
            written.append(own.written)
    value = item.get('question_ids')
    for entry in value if isinstance(value, list) else [value]:
        if isinstance(entry, dict) and isinstance(entry.get('question'), str) and not blank_question(entry['question']):
            ident = _question_id(entry.get('id'))  # question text written on the item, with its id when it has one
            inline.append(_Own(entry['question'], ident, entry['id'] if ident is not None else None, True))
            if ident is not None:
                ids.append(ident)
                written.append(entry['id'])
            continue
        ident = _question_id(entry)
        if ident is not None:
            ids.append(ident)
            written.append(entry)
        elif entry is not None and not isinstance(entry, str):
            unread.append(entry)
    return field + inline, _Refs(ids, written, unread)


def _affects(value: object, role: str) -> list[str]:
    """What a question names as affected: codes or line labels, an integer as its decimal string; absent, null or a
    null item names nothing; Unreadable for any other shape."""
    if value is None:
        return []
    out = []
    for entry in value if isinstance(value, list) else [value]:
        if entry is None:
            continue
        if isinstance(entry, str):
            out.append(_written_code(entry))
        elif type(entry) is int:
            out.append(str(entry))
        else:
            raise Unreadable(f'the {role} names what a question affects in a shape that is neither a code nor a line')
    return out


def blank_question(text: str) -> bool:
    """Whether a question's text is blank: nothing is left of it once U+FEFF and white space are removed - the one test
    of a blank question (the shape, the round's questions, studio.decisions and studio.customer use it). The customer
    page drops a question whose text JavaScript's trim() empties. Every code point trim() removes is white space to
    Python's str.strip() too, except U+FEFF (tests.test_question_ids enumerates them), so a text blank to the page is
    blank here, and a question the server keeps is one the page shows. The converse does not hold: str.strip() also
    removes U+001C to U+001F and U+0085, which trim() keeps (tests.test_question_ids pins those five)."""
    return not text.replace('\ufeff', '').strip()


def _folded(text: str) -> str:
    """A question's text with case and whitespace folded: two questions whose folded texts are equal are one."""
    return ' '.join(text.split()).casefold()


class _Entry:
    """One question of the round as it is built: ``number`` - its place in the round, from 0, given when it is made:
    the key every set of questions uses (never id(), which a freed object can reuse) - its text and folded text, its
    source and the lines it names (a set; ordered by the round only when stored)."""
    __slots__ = ('number', 'text', 'folded', 'source', 'lines')

    def __init__(self, number: int, text: str, folded: str, source: str):
        self.number, self.text, self.folded, self.source, self.lines = number, text, folded, source, set()


class _Questions:
    """The round's questions as they are built (module docstring: Questions); out() gives them as stored, each {'id',
    'text', 'lines', 'codes', 'source'}, in the order asked. Each step costs in proportion to what it reads: a set of
    questions is a dict of entry numbers, and an item's ids are resolved once (resolve)."""

    def __init__(self, rows: list[dict]):
        self.order = [row['line'] for row in rows]
        self.codes = {row['line']: row['code'] for row in rows}
        self.by_code: dict[str, list[str]] = {}  # a code (as compared) -> the lines carrying it, in order
        for label in self.order:
            self.by_code.setdefault(_key(self.codes[label]), []).append(label)
        self.entries: list[_Entry] = []
        self.by_text: dict[str, _Entry] = {}
        self.by_studio: dict[str, _Entry] = {}  # CPT Studio's own questions studio() asked: folded text -> entry
        # whose list -> id (as compared) -> the numbers of the questions carrying it, in the order they were defined
        self.ids: dict[str, dict[str, dict[int, None]]] = {'reader': {}, 'checker': {}}
        self.named_lines: set = set()  # the lines a question names
        self.plain_lines: set = set()  # the lines a question names by its affects or a line's "question" text

    def named(self, affects: list[str]) -> list[str]:
        """The lines a question's ``affects`` names: a line label, or every line carrying a code it names - and, for a
        code of the diagnosis shape written without its dot, every line carrying it read dotted (release 3, R3-7: only a
        diagnosis line's code holds a dot, so this adds nothing to a round without diagnoses)."""
        found = []
        for entry in affects:
            key = _key(entry)
            if key in self.codes:
                found.append(key)
                continue
            found += self.by_code.get(key, [])
            dotted = icd_reading(key)
            if dotted is not None and dotted != key:
                found += self.by_code.get(dotted, [])
        return found

    def add(self, text: str, lines: list[str], source: str, *, plain: bool = True) -> _Entry:
        """The question with this text (folded), asked now unless it is already, naming ``lines`` too - by today's
        naming (its affects or a line's "question" text) when ``plain``."""
        folded = _folded(text)
        entry = self.by_text.get(folded)
        if entry is None:
            entry = self.by_text[folded] = _Entry(len(self.entries), text, folded, source)
            self.entries.append(entry)
        self._name(entry, lines, plain)
        return entry

    def studio(self, text: str, lines: list[str]) -> _Entry:
        """S2's seventh repair, R7-CLIN-2 with R6-CLIN-3 (the lead's D1093, the rulings' Clarification 6; it replaces
        the sixth repair's apart()), called only by an anesthesia round's waiting rule, for CPT Studio's own question
        about a waiting line: CPT Studio's own question with this text (folded) - one this rule asked already, or the
        one the DX round's fallback asked when it stands as CPT Studio's own (its source 'studio') - naming ``lines``
        too by today's naming, else that question asked now, as CPT Studio's own. CPT Studio's own questions merge
        only with each other: two waiting lines of one code are named by one question, as before the sixth repair
        (R7-CLIN-2: the page and the next round show a question's words and codes, never its lines, so two in the
        same words could not be told apart); it never merges into a question of the reader's or the checker's, a
        review's own among them, and none of theirs merges into it - one asked here is kept out of ``by_text``, the
        folded-text index every other question's merge reads, in ``by_studio`` (R6-CLIN-3). Every other question is
        asked through add() and merges as before, the DX round's fallback among them (Clarification 3)."""
        folded = _folded(text)
        entry = self.by_studio.get(folded)
        if entry is None:
            entry = self.by_text.get(folded)
            if entry is None or entry.source != 'studio':
                entry = self.by_studio[folded] = _Entry(len(self.entries), text, folded, 'studio')
                self.entries.append(entry)
        self._name(entry, lines, True)
        return entry

    def _name(self, entry: _Entry, lines: list[str], plain: bool):
        entry.lines.update(lines)
        self.named_lines.update(lines)
        if plain:
            self.plain_lines.update(lines)

    def define(self, text: str, lines: list[str], source: str, ident: Optional[str], *, plain: bool):
        """A question of ``source``'s (add), defined under its id when it has one."""
        entry = self.add(text, lines, source, plain=plain)
        if ident is not None:
            self.ids[source].setdefault(_key(ident), {})[entry.number] = None

    def resolve(self, refs: _Refs, source: str) -> list[int]:
        """The numbers of the questions ``refs`` names, among those its author was shown (the reader's for the reader;
        the reader's and the checker's for the checker), each once, in the order of the ids."""
        found: dict[int, None] = {}
        for key in dict.fromkeys(_key(ident) for ident in refs.ids):
            for author in ('reader',) if source == 'reader' else ('reader', 'checker'):
                for number in self.ids[author].get(key, ()):
                    found[number] = None
        return list(found)

    def refer(self, numbers: list[int], lines: list[str]):
        """Every question in ``numbers`` names ``lines`` too."""
        for number in numbers:
            self._name(self.entries[number], lines, False)

    def names(self, label: str, *, plain: bool = False) -> bool:
        """Whether a question names line ``label`` - by today's naming only, when ``plain``."""
        return label in (self.plain_lines if plain else self.named_lines)

    def texts(self, own: list[_Own], numbers: list[int]) -> list[str]:
        """What a line or a review shows as its questions: its "question" texts as written, then the text of each
        question object it writes in its question_ids and of every question in ``numbers`` (what its ids name) that
        it does not show already."""
        out = [item.text for item in own if not item.inline]
        seen = {_folded(text) for text in out}
        for text, folded in [(item.text, _folded(item.text)) for item in own if item.inline] + [
                (self.entries[number].text, self.entries[number].folded) for number in numbers]:
            if folded not in seen:
                seen.add(folded)
                out.append(text)
        return out

    def out(self) -> list[dict]:
        """The round's questions as stored, in the order asked: {id (q1, q2..), text, lines (in the round's order),
        codes (those lines' codes, each once), source}."""
        stored = []
        for entry in self.entries:
            lines = [label for label in self.order if label in entry.lines]
            stored.append({'id': f'q{entry.number + 1}', 'text': entry.text, 'lines': lines,
                           'codes': list(dict.fromkeys(self.codes[label] for label in lines)), 'source': entry.source})
        return stored


def _questions(reader: dict, checker: dict, rows: list[dict], every: list[dict], about: list[tuple[dict, list[str]]],
               matched: dict[str, list[dict]]) -> _Questions:
    """The round's questions (module docstring). ``rows`` and ``every``: the stored rows and their lines, in order;
    ``about``: each review and the lines its ids are about; ``matched``: the reviews belonging to each reader line.
    Sets ``named`` on every line and review: the numbers of the questions its ids name."""
    questions = _Questions(rows)
    for parsed, source in ((reader, 'reader'), (checker, 'checker')):
        for asked in _asked(parsed, source):
            questions.define(asked.text, questions.named(asked.affects), source, asked.id, plain=True)
    for row, line in zip(rows, every):  # each line's own questions: its "question" text, then its question objects
        for own in line['asked']:
            questions.define(own.text, [row['line']], row['listed_by'], own.id, plain=not own.inline)
    for review, lines in about:  # a question a review defines on itself, with an id: one of the checker's
        for own in review['asked']:
            if own.id is not None:
                questions.define(own.text, lines, 'checker', own.id, plain=False)
    for row, line in zip(rows, every):  # the lines and missed codes naming questions by their ids
        line['named'] = questions.resolve(line['refs'], row['listed_by'])
        questions.refer(line['named'], [row['line']])
    for review, lines in about:  # and the reviews
        review['named'] = questions.resolve(review['refs'], 'checker')
        questions.refer(review['named'], lines)
    for row in rows:
        if row['status'] != NEEDS_ANSWER or questions.names(row['line'], plain=True):
            continue
        texts = [own.text for review in matched.get(row['line'], ()) for own in review['asked']]
        for text in texts:  # what the agreeing reviews wrote on themselves is asked as today, whatever an id names
            questions.add(text, [row['line']], 'checker')
        if not texts and not questions.names(row['line']):
            questions.add(UNASKED_QUESTION.format(code=row['code']), [row['line']], 'studio')
    return questions


def _problems(value: object) -> list[str]:
    """The documentation problems as shown: each string as written, any other item as its JSON text (module
    docstring)."""
    if value is None:
        return []
    return [item if isinstance(item, str) else json.dumps(item, ensure_ascii=False)
            for item in (value if isinstance(value, list) else [value])]


# --- citations: the sections of an answer --------------------------------------------------------------------------

def diagnosis_sections_read(reader_message: object, checker_message: object, *,
                            taken: Optional[GapLines] = None) -> bool:
    """Whether a round's diagnosis sections can be read exactly (D-X-83; module docstring: Diagnoses): the reader's
    answer and the checker's each read exactly (_sections_read). When either does not, the whole round is unusable for
    its diagnoses - citations files nothing under a D or E line (no partial filing, ever), and combine, given
    ``sections_read=False``, keeps a D line the reader ruled not_supported not_supported where the reader's answer read
    exactly (``reader_read``, reader_sections_read), makes it what the round read exactly makes it where that answer
    did not, and sends every other D and E line to needs_review, each with SECTIONS_UNREAD (_unread_status, the lead's
    D-X-134). Read only for a round coded with ICD-10 on (studio.jobs: the round's own mode); release 2's reading never
    asks it. ``taken`` (S2's tenth repair, R10-1; given only in an anesthesia round, round_reads): read past the gaps -
    a marker naming a line a named gap took away is the gap's (_taken_place); without it every round reads as before."""
    reader_codes = _line_codes(reader_message, 'reader', True)
    return _round_read(reader_message, checker_message, reader_codes,
                       {**reader_codes, **_line_codes(checker_message, 'checker', True)}, taken)


def reader_sections_read(reader_message: object, *, taken: Optional[GapLines] = None) -> bool:
    """Whether the reader's answer alone reads exactly: _sections_read with the line codes diagnosis_sections_read
    gives it - the reader's half of the round's one answer, read the same way. studio.jobs asks it beside
    diagnosis_sections_read, so that in a round whose diagnosis sections are unread combine can tell a reader's ruling
    read exactly from one that was not (``reader_read``; the lead's D-X-134, refutation clinical-0: _unread_status).
    Read only for a round coded with ICD-10 on; the marker-like reading is unchanged. ``taken``: read past the gaps, as
    diagnosis_sections_read reads it (S2's tenth repair, R10-1)."""
    return _sections_read(message_text(reader_message), 'reader', _line_codes(reader_message, 'reader', True), taken)


def _round_read(reader_message: object, checker_message: object, reader_codes: dict[str, str],
                every_code: dict[str, str], taken: Optional[GapLines] = None) -> bool:
    """diagnosis_sections_read, given each answer's line codes as citations reads them (_line_codes with diagnoses):
    the one reading both diagnosis_sections_read and citations take - with ``taken`` (an anesthesia round, S2's tenth
    repair, R10-1), past the gaps, alike."""
    return (_sections_read(message_text(reader_message), 'reader', reader_codes, taken)
            and _sections_read(message_text(checker_message), 'checker', every_code, taken))


def _sections_read(text: str, role: str, codes: dict[str, str], taken: Optional[GapLines] = None) -> bool:
    """Whether one answer's sections read exactly (D-X-83): every marker-like line (_section_like_at) before its final
    answer is one of the answer's own markers for a line it may name, with that line's code, or END, exactly (_place);
    none repeats; their places rise (_SECTION_ORDER: the instructions' order of kinds, each kind's labels rising but
    for the checker's reviews, _SECTIONS_IN_ANY_ORDER; END once and last); and an answer whose last section is a
    diagnosis section ends it with END (_SECTIONS_NEEDING_END). ``codes``: {line: code} of the lines its markers may
    name (citations'). ``taken`` (S2's tenth repair, R10-1, the lead's D1105, the rulings' Clarification 9; given only
    in an anesthesia round): the lines a named gap took away (gap_lines) - a marker that is exactly one of the answer's
    own, naming such a line, is the gap's, never an unplaced marker, and stands where that line's marker would, so it
    still repeats nothing and rises (_taken_place); every other line reads as before. S2's eleventh repair, R11-1 (the
    lead's D1108, the rulings' Clarification 10): in a list a gap broke, such a line is the first item the gap took and
    every later one (GapLines.takes), a marker no line places naming it the gap's. Without it every answer reads as
    before."""
    final = final_answer(text)
    limit = final[1] if final is not None else len(text)
    order = _SECTION_ORDER[role]
    last, seen, offset = (-1, 0), set(), 0
    for line in text.split('\n'):
        if offset >= limit:  # the final answer: nothing at or after its start is a section
            break
        offset += len(line) + 1
        place = _place(line, role, codes)
        if place is None and taken is not None:  # S2's tenth repair (R10-1): a marker of a line a named gap took away
            place = _taken_place(line, role, codes, taken)
        if place is None:
            if _section_like_at(line) is not None:
                return False  # a marker-like line that is no marker: the sections cannot be read exactly
        elif place in seen or place[0] < last[0] or (place[0] == last[0] and place[1] < last[1]
                                                      and order[place[0]] not in _SECTIONS_IN_ANY_ORDER):
            return False  # a marker repeated, or out of the instructions' order
        else:
            seen.add(place)
            last = place
    return last[0] < 0 or order[last[0]] not in _SECTIONS_NEEDING_END  # no END after a diagnosis section: unread


def _section_folded(line: str) -> str:
    """``line`` as D-X-83's normalizations leave it, read beside the line as written (_section_like_at; the comment at
    _SECTION_LIKE): compatibility forms folded to their letters and digits (NFKD: a fullwidth or mathematical letter,
    a circled or superscript number, a Roman numeral's sign), invisible format characters and combining marks removed,
    a dash of any script (Unicode's Pd: U+2010, U+2013 ...) read as a hyphen, markup removed (a tag, a command and
    its braces, a character reference), markdown's emphasis and code marks removed inside a word too, and a hyphen
    between two letters or digits removed - a hyphen joins words. A plain ASCII line with none of those marks is
    returned as it is."""
    if line.isascii() and not _FOLD_NEEDED.search(line):
        return line
    text = ''.join('-' if category == 'Pd' else char
                   for char, category in ((char, unicodedata.category(char))
                                          for char in unicodedata.normalize('NFKD', line))
                   if category not in ('Cf', 'Mn', 'Me'))
    return _FOLD_HYPHEN.sub('', _FOLD_MARKS.sub('', _FOLD_TAG.sub('', text)))


def _section_like(text: str) -> bool:
    """Whether ``text`` is marker-like (D-X-83; the comment at _SECTION_LIKE), as written or as _section_folded reads
    it."""
    folded = _section_folded(text)
    return bool(_SECTION_LIKE.match(text) or (folded != text and _SECTION_LIKE.match(folded)))


def _section_like_at(line: str) -> Optional[int]:
    """Where a marker-like part of one of an answer's lines (split at '\\n') starts, after its white space (D-X-83;
    _section_like): the line's own start when the line is marker-like, else the start of its first part after another
    line break (_SECTION_BREAK) that is - or None. Where such a part starts, a section ends (_section_events); an
    answer holding one cannot be read exactly (_sections_read)."""
    if _section_like(line):
        return len(line) - len(line.lstrip())
    for brk in _SECTION_BREAK.finditer(line):
        following = _SECTION_BREAK.search(line, brk.end())
        part = line[brk.end():following.start() if following else len(line)]
        if _section_like(part):
            return brk.end() + len(part) - len(part.lstrip())
    return None


def _place(line: str, role: str, codes: dict[str, str]) -> Optional[tuple[int, int]]:
    """(its kind's place in _SECTION_ORDER[role], its label's number; 0 for END) when ``line`` is exactly one of the
    answer's own markers naming a line of ``codes`` with that line's code - the marker _section_events files a quote
    under - or END (as it ends a section); else None: a marker of another form, another answer's, or naming another
    line or code is no exact marker (D-X-83: the instructions give each marker the line and its code as listed)."""
    order = _SECTION_ORDER[role]
    if line.strip() == END_MARK:
        return order.index(END_MARK), 0
    for pattern, marks, read in ((_MARKER, _ROLE_MARKS[role], str), (_DX_MARKER, _DX_ROLE_MARKS[role], _dotted)):
        found = pattern.fullmatch(line)
        if found and marks.get(found.group(1)) == found.group(2)[0]:
            label = found.group(2)
            if label in codes and _key(codes[label]) == read(found.group(3)):
                return order.index(found.group(1)), int(label[1:])
            return None
    return None


def _taken_place(line: str, role: str, codes: dict[str, str], taken: GapLines) -> Optional[tuple[int, int]]:
    """S2's tenth repair, R10-1 (the lead's D1105, the rulings' Clarification 9), read only in an anesthesia round
    (_sections_read with ``taken``, for a line _place placed nowhere): _place's (kind's place, label's number) for a
    line that is exactly one of the answer's own markers - its kind's word, a label of that kind's letter and a code,
    as _place reads them - that no line of ``codes`` places only because a named gap took its line away (``taken``,
    gap_lines): the marker is the gap's, already named in the problems, and stands where that line's marker would. Its
    code is not compared: the gap took the line, or the line's code. S2's eleventh repair, R11-1 (the lead's D1108, the
    rulings' Clarification 10): in a list a gap broke, a marker naming the line of the first item it took or any later
    one (GapLines.takes) - a line past the list's end, or one that is there with another code, the item having held
    several lines or pushed the later ones down a place - is the gap's; until then only a label none of ``codes`` held,
    the taken item's own, was, so the markers of a reply written for the complete answer left its sections unread.
    Else None - a marker naming a line no gap took, a line before that item among them, cannot be placed, as before (a
    marker a line places - its label and its code - is _place's, read as before)."""
    for pattern, marks in ((_MARKER, _ROLE_MARKS[role]), (_DX_MARKER, _DX_ROLE_MARKS[role])):
        found = pattern.fullmatch(line)
        if found and marks.get(found.group(1)) == found.group(2)[0]:
            label = found.group(2)
            if taken.takes(label):  # S2's eleventh repair (R11-1): whether or not a line holds that label
                return _SECTION_ORDER[role].index(found.group(1)), int(label[1:])
            return None
    return None


def _section_events(text: str, role: str, codes: dict[str, str], diagnoses: bool = False,
                    read: bool = False) -> list[tuple[int, str]]:
    """[(offset, key)] where a section starts (a marker: its line's key, or ``_document`` when its line or code is
    not that line's) or ends (an END line, a marker-like line, a heading, a thematic break, a code fence, the final
    answer: ``_document``), in order; nothing after the start of the final answer starts a section. With ``diagnoses``
    (release 3), the answer's own diagnosis markers start sections too - a quote filed under a D or E line only when
    ``read`` (the round's diagnosis sections read exactly, D-X-83) and the marker's code, read dotted, is that line's -
    and a marker-like line (_section_like_at) that is no marker of the answer's own ends one where its marker-like part
    starts, as END does."""
    marks = _ROLE_MARKS[role]
    dx_marks = _DX_ROLE_MARKS[role] if diagnoses else {}
    events, offset = [], 0
    for line in text.split('\n'):
        marker = _MARKER.fullmatch(line)
        dx_marker = _DX_MARKER.fullmatch(line) if diagnoses else None
        if marker and marks.get(marker.group(1)) == marker.group(2)[0]:
            label, code = marker.group(2), marker.group(3)
            events.append((offset, label if label in codes and _key(codes[label]) == code else DOCUMENT_KEY))
        elif dx_marker and dx_marks.get(dx_marker.group(1)) == dx_marker.group(2)[0]:
            label, code = dx_marker.group(2), _dotted(dx_marker.group(3))
            events.append((offset, label if read and label in codes and _key(codes[label]) == code else DOCUMENT_KEY))
        else:  # a section ends where what ends it starts on its line (a marker-like line, D-X-83: where END would)
            ends = [match.start() for match in (_MARKER_LIKE.search(line), _HEADING.match(line)) if match]
            if line.strip() == END_MARK or _RULE.fullmatch(line) or _FENCE.fullmatch(line):
                ends.append(len(line) - len(line.lstrip()))
            like = _section_like_at(line) if diagnoses else None
            if like is not None:
                ends.append(like)
            if ends:
                events.append((offset + min(ends), DOCUMENT_KEY))
        offset += len(line) + 1
    final = final_answer(text)
    if final is not None:  # the final answer, wherever it starts: nothing at or after its start is a section
        events = [event for event in events if event[0] < final[1]] + [(final[1], DOCUMENT_KEY)]
    return events


def _section_of(events: list[tuple[int, str]], offsets: list[int], start: int, end: int) -> str:
    """The key a text block [start, end) of the joined text is filed under: the section it is in; ``_document`` when
    it is in no section, or when a section starts or ends inside it (its citations cannot be told apart).
    ``offsets``: the events' offsets, in order."""
    first, past = bisect.bisect_left(offsets, start), bisect.bisect_left(offsets, end)
    if first != past:
        return DOCUMENT_KEY
    return events[first - 1][1] if first else DOCUMENT_KEY


# --- values ---------------------------------------------------------------------------------------------------------

def _key(code: str) -> str:
    return code.strip().upper()


def _str(value: object) -> Optional[str]:
    return value if isinstance(value, str) else None


def _int(value: object) -> Optional[int]:
    return value if type(value) is int else None


def _units(value: object, where: str) -> Optional[int]:
    """A line's units (module docstring: shape): a whole number of zero or more, or the number a string of digits only
    writes; None when absent or null (not given); Unreadable for any other shape."""
    if value is None:
        return None
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and _DIGITS.fullmatch(value):
        try:
            return int(value)
        except ValueError:  # more digits than an integer may be read from
            pass
    raise Unreadable(f'{where} gives its units in a shape that is not a whole number')


def _plain_units(value: object) -> Optional[int]:
    """A review's correct_units as stored: a whole number of zero or more, else None."""
    return value if type(value) is int and value >= 0 else None


def _modifiers(value: object, where: str) -> Optional[list[str]]:
    """A line's modifiers (module docstring: shape): its string items as written, an integer item as its decimal
    string, a blank item removed; None when absent or null (not given); Unreadable for any other shape."""
    if value is None:
        return None
    if not isinstance(value, list):
        raise Unreadable(f'{where} lists its modifiers in something other than a list')
    out = []
    for item in value:
        if isinstance(item, str):
            if item.strip():
                out.append(item)
        elif type(item) is int:
            out.append(str(item))
        else:
            raise Unreadable(f'{where} has a modifier that is neither text nor a whole number')
    return out


def _reason(value: object, where: str) -> Optional[str]:
    """A reason (module docstring: shape): text as written, a list of strings joined with one space; None when absent
    or null; Unreadable for any other shape."""
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return ' '.join(value)
    raise Unreadable(f'{where} gives its reason in a shape that is not text')


def _question_list(value: object, where: str) -> list[_Own]:
    """A line's or a review's "question" (module docstring: shape): its questions, blank ones left out, each with the
    id its object carries (or none); Unreadable for any other shape."""
    if value is None:
        return []
    if isinstance(value, str):
        items = [_Own(value, None, None, False)]
    elif isinstance(value, list) and all(isinstance(item, str) for item in value):
        items = [_Own(item, None, None, False) for item in value]
    elif isinstance(value, dict) and isinstance(value.get('question'), str):
        ident = _question_id(value.get('id'))
        items = [_Own(value['question'], ident, value['id'] if ident is not None else None, False)]
    else:
        raise Unreadable(f'{where} asks its question in a shape that is not text')
    return [item for item in items if not blank_question(item.text)]


def _question_text(asked: list[str]) -> Optional[str]:
    """Questions as a line shows them: one per line of text, blank ones left out; None when none is left."""
    shown = [text for text in asked if not blank_question(text)]
    return '\n'.join(shown) if shown else None


def _strings(value: object) -> Optional[list[str]]:
    """A list of strings as written; None when it is not one."""
    if not isinstance(value, list):
        return None
    return list(value) if all(isinstance(item, str) for item in value) else None


def _evidence(value: object) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [{'quote': item['quote'], 'page': _int(item.get('page'))} for item in value
            if isinstance(item, dict) and isinstance(item.get('quote'), str)]


def anesthesia_block(value: object) -> Optional[dict]:
    """A line's anesthesia block (the anesthesia build plan, section 5; ruling R1) as read - read only in an anesthesia
    round (combine and listing with ``anesthesia``) - or None when ``value`` is not one: an object holding no key but
    ANESTHESIA_FIELDS, kind, provider and mode each one of its values (ANESTHESIA_KINDS, ANESTHESIA_PROVIDERS,
    ANESTHETIC_MODES), segments a list of {start, stop} objects, each HH:MM, add_on_to a reader line's label (L<n>) or
    null, date YYYY-MM-DD and a day of the calendar or null, minutes a whole number of zero or more or null (_minutes:
    a JSON integer, or a string of ASCII digits alone - S2's clinical refutation, S2-CLIN-4), physical_status text that
    is not blank (as written) or null, and procedure {quote: text that is not blank, page: a whole number of one or more,
    or null} or null. S2's eighth repair (the lead's D1096, the rulings' Clarification 7): every field is present - a
    block that lacks one, or a procedure that lacks its page, is no block, never read as null there (it was read as null
    until then). Lenient as the diagnoses are (D-F-6): it never makes an answer Unreadable, and it converts nothing but
    minutes written as digits, stored as their whole number - a block that reads is the block as written, every field
    present; minutes stay minutes and never become units (the plan's settlement a). S2's eleventh repair (R11-3, the
    lead's D1108, the rulings' Clarification 10): this reading is unchanged, and beside it the gap walk names each field
    a block leaves out and each value in a shape the form does not give it (form_gaps) - minutes written as digits
    among them, read here as their number all the same."""
    if not isinstance(value, dict) or not set(value) <= set(ANESTHESIA_FIELDS):
        return None
    if any(field not in value for field in ANESTHESIA_FIELDS):  # S2's eighth repair (D1096): every field the form
        # gives, null where it may be - an absent field is never read as null
        return None
    block = {field: value[field] for field in ANESTHESIA_FIELDS}
    segments, (minutes_read, minutes) = block['segments'], _minutes(block['minutes'])
    if not (block['kind'] in ANESTHESIA_KINDS and block['provider'] in ANESTHESIA_PROVIDERS
            and block['mode'] in ANESTHETIC_MODES
            and (block['add_on_to'] is None
                 or isinstance(block['add_on_to'], str) and _LINE_LABEL.fullmatch(block['add_on_to']))
            and (block['date'] is None or _iso_day(block['date']))
            and isinstance(segments, list) and all(_segment(item) for item in segments)
            and minutes_read
            and (block['physical_status'] is None
                 or isinstance(block['physical_status'], str) and block['physical_status'].strip())
            and (block['procedure'] is None or _procedure(block['procedure']))):
        return None
    procedure = block['procedure']
    return {**block, 'segments': [{'start': item['start'], 'stop': item['stop']} for item in segments],
            'minutes': minutes,
            'procedure': None if procedure is None else {'quote': procedure['quote'], 'page': procedure.get('page')}}


def _minutes(value: object) -> tuple[bool, Optional[int]]:
    """(whether ``value`` reads as a block's minutes, the minutes as stored): null or absent, read as None; a whole
    number of zero or more, written as a JSON integer; or the same written as a string of ASCII digits alone - no sign,
    decimal point, space, separator or unit (S2's clinical refutation, S2-CLIN-4: the texts' shape had shown minutes as
    text) - stored as its integer, as _units reads a line's units (the module's one _DIGITS). Anything else does not
    read, as before; nor does a string of more digits than this interpreter converts (int_max_str_digits), which is
    never raised from here."""
    if value is None:
        return True, None
    if type(value) is int:
        return value >= 0, value
    if isinstance(value, str) and _DIGITS.fullmatch(value):
        try:
            return True, int(value)
        except ValueError:
            return False, None
    return False, None


def _iso_day(value: object) -> bool:
    """A date written YYYY-MM-DD that is a day of the calendar."""
    if not isinstance(value, str) or not _ISO_DAY.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _segment(value: object) -> bool:
    """A segment of anesthesia time: exactly {start, stop}, each HH:MM (whether stop comes after start, and the
    segments' order, are the holds' - the plan's section 6, built in S5: _times, _block_holds)."""
    return (isinstance(value, dict) and set(value) == {'start', 'stop'}
            and all(isinstance(value[key], str) and _CLOCK.fullmatch(value[key]) for key in ('start', 'stop')))


def _procedure(value: object) -> bool:
    """The procedure a code was chosen from: {quote, page}, the quote text that is not blank, the page a whole number
    of one or more, or null - both present (S2's eighth repair, the lead's D1096: a page that is absent is never read as
    null)."""
    if not isinstance(value, dict) or set(value) != {'quote', 'page'}:
        return False
    page = value['page']
    return (isinstance(value.get('quote'), str) and bool(value['quote'].strip())
            and (page is None or type(page) is int and page >= 1))
