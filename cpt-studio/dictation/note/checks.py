"""The checks of a note draft (lane N; SPEC 3.6 "The checks: plumbing only" as revision 5 keeps them; V1-D-2, -3, -8,
-19, -20, -21, -26, -27). Characters, positions, hashes and ids only: no word list, no rule engine, no clinical judgement
(D441, D358, SPEC 2.4). Everything here is pure - no database, no clock - so the census and the partition property drive
it directly; dictation.note.compose loads the rows and calls evaluate().

**Words, keys, positions.** A *word* is a run of non-space characters in a segment - every one, a lone "%" or "?"
included, so no dictated mark can sit between two printed words unseen. Its *key* is the word in NFC with leading and
trailing punctuation (Unicode category P) removed, case-folded, in NFC again. Its *position* is its index in transcript
order: the segments in their stored order (S1..Sn), each segment's words in order.

**Located and claimed** (SPEC 3.6). A source is located when its label names a segment (trimmed, case-folded) and its
keys occur there as one unbroken run (empty `words`: the whole segment). Claims follow one fixed order: first every
source that occurs exactly once claims that occurrence; then the rest - sentences (sections in template order, items,
sentences, sources), then the set-aside entries in order - each claims its first occurrence none of whose words is
claimed yet, else its first occurrence (a word claimed twice). That is release 4.2's claim. A note without a table claims
so but for the writer's set-aside entries said more than once, which - since the lead's D859 (N1), lane B's B6g, after
round 9's R9-IDEN-1 and R9-VIEW-2 (live since release 4.2) - choose their copy BEFORE the sentences, as a table note's do
(the exact cited surface, then read loosely, then release 4.2's first free copy, else its first occurrence), so a
set-aside never takes a copy a sentence prints while another is free; a draft whose claim that changes is read under the
rule its acts were made under: with an act of his recorded under release 4.2's claim standing (which records none) under
release 4.2's claim, exactly as decided, every later act of his recording none either; else under NOTE_CLAIM, every act
of his but a typed field's [Edit] recording it - stored, since the lead's D862 (R), under a kind release 4.2's and 4.3's
replay refuses (CLAIMED), so their code reads such a draft unreadable after a switch-back and never signs it on other
copies of the words. A table note's claim, as it ships, chooses among no copies ("Rows checked by eye",
below); with the parked check on, a table's cells are no part of that order (the lead's D805,
below): they claim after it, by the anchored row rule.

**What prints** (N3, V1-D-2: every v1 section is exact). A dictated sentence prints its words - located and "kept by
you" - in transcript order, joined by one space, after THE TRIM (the lead's D957 and D958, release 4.5, Fable's rule:
trim_end - the marks , ; : . at the very END of the whole item, repeated until none is left, a word that is nothing but
them dropped with its joining space; never a mark at its start or inside, never any other character, so ".5" keeps its
point and "2.1 seconds,." prints "2.1 seconds"); the first character upper-cased when it is a lower-case letter whose
capital is one character; one period added when the last character is not ".", "?" or "!" - and none to an item the
trim leaves empty, which prints nothing. Nothing else changes, so a dictated "?", "!", "%" or "#" prints. What he typed
(an Edit, Type it, keep as my own, a typed answer) prints as stored, never trimmed (typed_text). The writer's own `text`
never prints, except through the doctor's "keep as my own" (N2), which makes the sentence his typed sentence, as an
edit does.

**Tables** (the lead's D777; BUILD-PLAN 3.5). A table template's answer is stored as note-answer@2
(dictation.note.schema; since lane B's B6j, the lead's D885 (1), as note-answer@3, its every source and set-aside entry
carrying the writer's `tags` - the labels of the words it quotes - which the claim reads; an @2 draft stored before is
read as it always was, with no tags): each row an item of its section (`row`), each cell a sentence of its row with its `column` - so
every rule here holds a cell exactly as it holds a sentence: located (N2), claimed in the one order (a table's rows are
its section's first items, as stored), one run (N15), printed or on the list in exactly one entry (N17), used twice when
two print one word (N6), printable (N11), edited, deleted, put back and kept as his own by its id. Only what prints
differs: a cell prints its located words, after the same trim (trim_end, D957/D958), joined by one space and nothing
else - no capital, no period added (BP-4: print_cell) - so no cell ends in , ; : or . (an abbreviation's last full stop
included: "a.m." prints "a.m"), and a cell that is nothing but such marks prints nothing. A table section composes as
lane R reads one (dictation.render.note_document: its columns, its rows, then what was said there that is no row's
values and its fixed lines, BP-6), each row printed as one line (BP-11:
note_document.printed_row, the ONE row line - printed_sentences prints it, the review's row lines carry it with their
cells). A required table with nothing in it is a gap as any required section is; an optional one is left out. With
the parked check on, D609's check before Sign reads each row as it prints too (BP-10: dictation.note.linecheck) -
never as it ships, where no row is checked or doubted ("Rows checked by eye", below): a row it doubts, or could not
check, is a must-act item - answered Keep the row (`keep_row`, on that check's finding of that row's exact text, as
`line_keep` answers a line's), Delete the row, or an edit of a cell, after which the row as it then reads is checked
again (a row is current for Sign by its id and exact text, and so is a finding of it). Whatever prints as one cell is
one sentence to every check (the repair of B1's refutation, CELL-1 and B1-FALSE-1), and its join is settled after the
claim (the lead's D792, after its second refutation): each cell the writer gave claims its words as any sentence does,
in the stored order, then a row's cells of one column are merged into ONE cell (Evaluation._one_cell_a_column) that
prints its claimed words in transcript order; a cell is one run (N15) when the words it prints stand together in the
transcript - any word between them that it does not print (another sentence's, now or once, one an edit took out, one
no sentence and no set-aside entry claims) breaks the run, so no act on another sentence can ever release a join, but
a word the writer SET ASIDE, its own must-act entry until he decides it, does not (the lead's D796 (2)); and the
writer's order of a cell's
sources is no test, for a cell prints in transcript order. A sentence that is no cell keeps N15 as release 4.2 holds it.
By the same decision an empty cell of a row - one that prints nothing - takes his own typed words (TYPE_CELL), which
print as an Edit's do (with the parked check on, the row as it then reads is checked again); so every value of a table
can be put into its
right cell by his typing it there. A dictated cell that prints nothing only because the trim took all its words (D957/
D958) prints them under release 4.4, whose replay refuses Type it there, so his words into it are stored as an Edit of
that cell (validate_op): replayed by its id in every release, the same act. Put it back keeps release 4.2's meaning (the sentences printing the words just before
and just after the listed ones) - with the parked check on, a cell among them named by its row and column, as it ships
never a table cell ("Rows checked by eye", below); no act moves dictated words into another cell. His Add a row (ADD_ROW, the lead's D796 (1)) makes a row of his own typed words at a table's end - a value of a
row the writer never made then has its own row - which, with the parked check on, the check over each row reads.

**Rows checked by eye** (the lead's D833 (B), lane B's B6c - THE SHIPPED RULE, after the paid writer test D832: 20
made-up dictations, 160 rows, 0 values in a wrong row or leg, 0 merges, drops or inventions; and six reviews in a row
of the automatic row check below, each finding new placements it got wrong, D831). A table section ships as the note
writer wrote it, and the doctor checks its rows by eye against his dictation, which the page draws beside each table
with each row's words marked. While AUTOMATIC_ROW_CHECK is off - as it ships - every cell claims in the one claim order
with every sentence (a cell is a sentence: located in the segment its source names, N2 when it is not, N6, N15 as
above), and NO CODE CHOOSES AMONG COPIES (the lead's D885 (2), lane B's B6j, after round 12 and the owner's Fable
answer D884: five rounds in a row had found a coded copy rule printing a row on another row's copy of words said more
than once - B6e's copy by surface, B6f's one saying, B6g's one order, B6h's place of a row's name, B6i's row's own
stretch, each the repair of the last counterexample - and every one of them is deleted, not repaired). THE WRITER
SAYS WHICH COPY: in a labelled table answer (note-answer@3, dictation.note.schema - the writer read every word of the
dictation with its letter label, dictation.note.request.labelled_document) a source whose `tags` are VALID pins the run
they label - valid when they are not empty, each a label of this draft's document (label k the word at Transcript
position k, rebuilt from the transcript exactly as the request printed it: request.word_label), their positions
consecutive and in order, all inside the segment the source names, as many as the words it quotes, and each position's
SURFACE the quoted word's (loose_surface, the lead's D843 - lane B's B6l, the lead's D893 P1: never word_key, so a quoted
'.5' never validates a tag on a '5', nor '5%' or '-5' one on a '5'); words '' with tags [] is the whole segment. A
source whose tags are NOT valid - of a cell, a section's sentence, a set-aside entry, a kept copy or a fact - claims and
locates NOTHING (lane B's B6o, the lead's D906 (1), after the owner's Fable answer D905 and round 15's R15-WORDS-1:
release 4.2's "said once first" by surface had printed the only copy of a slipped quote - another row's value, a whole
segment, a row's own value without its 'no'): it is NOT PINNED, and its card names both readings - the dictated words
its labels point at and the words it quoted (_readings, SENTENCE_MARKS['labels'], FLAG_REASONS['fact_labels']). An
UNTAGGED table draft (note-answer@2, stored before B6j) keeps the said-once rule: a source whose words are said ONCE in
the segment it names - by their surface (occurrences_by_surface: case and trailing sentence marks aside, a leading
decimal mark, %, a sign, # and a foot or inch mark kept) - claims that copy; one whose words are said MORE THAN ONCE
there is NOT PINNED: it claims nothing. No code chooses among
copies anywhere in a table note: valid tags, an untagged draft's only copy, or nothing. A cell or a sentence then prints
nothing of it, and its must-act item (N2: Keep as your own, Type it as it
should read, Delete it; Sign held) says so, naming its place first (SENTENCE_MARKS['labels'] - true of every input that
makes it: its labels and its words disagree, and the card says both; an untagged draft's SENTENCE_MARKS['not_pinned'] -
its words are said at least twice in the segment the writer named, and nothing says which time); a
set-aside entry's words stay on the list where they were said, as no entry's (N6's "not placed in the note"), and since
lane B's B6p (the lead's D912 P1, round 17's R17-WORDS-1) the entry is ASKED, never dropped: one must-act item naming the
writer's reason and both readings, its one answer keeping the note as it prints (ASIDE, KEEP_ASIDE). The card is true of
what its cell or sentence prints NOW - his put-back words said as his - and two readings that are the same words are
told apart by WHERE (LABEL_READINGS' 'same_' kinds; since lane B's B6q, labels whose words lie in more than one line
say so). The
writer's facts and kept copies are located by their valid tags alone (an untagged draft's, as before), and print
nothing: a fact located nowhere is asked by its flag, a kept copy is no link - a valid correction one of whose kept
copies fails names every kept copy on its card, as its aside card does (_kept_readings, B6q). A word two sources claim
is used twice (N6),
and an entry whose words a cell prints is used and set aside, as before - labelled Keep it in the note / Leave it out,
never Keep the printed one (since the lead's D859 (N3) in every note), its ONE Leave it out naming every place it takes
them out of ("The list", below); the dictation view beside the table tags a row on the copies its cells print and
nothing else. A note without a table claims as release 4.2 but for its set-aside entries said more than once (above).
Every word the note leaves out is on the list in release 4.2's
entries - a run of one segment, asked by itself in spoken order, shown in its line of the dictation - whose Put it back
offers the sentences printing the nearest printed word before and after it but never a table cell (that would name a
row for it), else Leave it out alone; his Edit or Delete of a cell and his Delete the row decide the words the row
printed, as a sentence's do, and no word it did not print. No code marks a row or judges where a word belongs; the
check before Sign reads the note's fixed lines alone (dictation.note.linecheck: release 4.2's request); no labelling
read or row-start read is made; a labels record and a check's rows, content answers and row starts read as nothing.
SINCE THE OWNER'S D889 (lane B's B6k) a SECOND READING checks the rows: the TABLE CHECK (TABLE_CHECK, below;
dictation.note.labels) - a note-blind Fable read of his labelled dictation compared cell by cell with what the draft
prints, a Fable referee for the cells they disagree on - and a row is asked about, or said not checked, only by its items:
a dispute the referee did not settle for the note's copy whose other copy would change what prints (a row item showing
both), a check not made (each row of the writer's, to check against his dictation), and the check still out (Sign
waits); a dispute the referee gave the checker's copy of the same words pins that copy, only the marks moving. And a
table draft is read only under the claim rule its acts were made under (the lead's D838 (C), after round
6's GATE-R6-1 and R6-WORDS-3): validate_op records the rule (TABLE_CLAIM) with every act of his while rows are checked by
eye, and an act of his recorded under another - none, as every act before B6d (0ead2e3df's anchored rule, B6b's labels,
B6c's first free copy), or this one read with the parked check on - makes the draft unreadable ('replay'): nothing is
re-read under a rule it was not acted under, and the page offers the server's sentence with Try again or Discard. The
dictation loop's own records (a line check's result, current only for the note text it read; a labels record; a table
check's record) are no act of his. TABLE_CLAIM does not move for the table check: a draft whose record pins a cell is
read under that pin only while the record stands before every act of his, so each act is replayed under the claim it
was made under, and a draft with no record (every draft before B6k) claims exactly as under 'by-eye/pinned/7' before
it. SINCE LANE B'S B6l (the lead's D893 P2) THE RECORD ALWAYS STANDS FIRST: while the check is out every act of his
waits (dictation.views_note.note_edit: 409 'checking', as Sign), and a stored act log in which an act of his precedes the
record (an older log, or one written by hand) reads FAIL-CLOSED - every row of the writer's the note prints a must-act
'not double-checked' item, no pin applied - never a silent skip; a dispute the referee gave the checker's copy of the same
words that the pin cannot take is a must-act item too, never dropped. 'The same words' are loose_surface's, never
word_key's (the lead's D893 P1, D843: '.5 seconds' and '5 seconds' are other words). Everything from "The row is one
stretch" to "The
grouping by labels" below is that check, PARKED behind the one gate: unreachable while it is off, kept and tested with
it on (tests/dictation_table_support.AutomaticRowCheck).

**The row is one stretch** (the lead's D805, list-free per D807; D803 (1)): positions only - no word list, no word
class; where a value belongs is the row check's (Fable's) and the doctor's to judge. THE CLAIM ORDER: (1) every sentence
that is no cell and every set-aside entry, exactly as above (release 4.2's order); (2) the ANCHORS - each row's
first-column cell, with any opener the writer put there (BP-7: no heading rows) - of every table in template order:
each placed on a copy of its words, in the segment its source names, that no sentence prints and no earlier table's
anchor stands on (a name said in both legs is placed where the writer says this row was), as the longest chain of the
table's rows, in table order, whose anchors were said in spoken
order, each ending before the next begins (ties to the earliest; a name said twice takes the copy right before its row's
values) - a row outside that chain, or with no first cell said, places nothing; (3) the WINDOWS - a chained row's runs
from its anchor's first word to the first word of another anchor or of any sentence (another section's, or its own
table section's, BP-6), else the end: it depends on the anchors and the sentences alone, which is why the cells claim
last (its edge needs every word printed outside the row), and a bad row never moves a neighbour's; (4) the CELLS - each
source of a row's other cells claims the first copy inside its row's window that nothing claims (the segment it names
first, then any segment of the window), else one only the writer's set-aside entries claim (N6's "used and set aside"),
never a word a sentence, an anchor or another cell claims. So a sentence never loses a word to a cell, and a cell never
takes a word a sentence prints. A source said only outside its window - or any source of a row the chain does not hold -
is OUTSIDE: it claims nothing, prints nothing until he answers, is no N2 (a source said nowhere is), and its words stay
on the list where they were said. THE RULE ON POSITIONS: a row the writer made breaks when a dictated cell of it holds an
OUTSIDE source, or when a word another row or sentence prints now, or claimed in the draft, stands inside its stretch
(its first printed word to its last); a word set aside or claimed by nothing there breaks nothing - it is already its
own must-act entry. A row that breaks is ONE must-act item (STRETCH; a swap's two rows, each holding a value said in the
other's part, one item): it names the row and the cell, quotes the dictation from its anchor to the next, says where
each value was said (with which row, outside any row, after words the note prints elsewhere, or only where the note
already prints it), what prints now, what Keep the row would print and what Delete the row takes out; its answers are
Keep the row (KEEP_STRETCH: his override, tied to the row's exact line and positions - any change reopens it - its
cells' words claimed where they were said, a copy said in the row's own part before any other, so it never takes an
identical copy said for another row off the list; not offered when a word of it prints elsewhere), Type a cell (typed,
never matched), Delete a cell (its words stay on the list where they were said) and Delete the row; no answer
pre-selected. A value said outside the row's own part is the copy of the row it was taken from BY THE ROWS' ORDER (the
lead's D818 (C), ROWS-R4-6): a copy no claim and no edit of his ever touched first (the words the writer left out), then
the copy in the row nearest this one, then the earliest - a copy the note prints is a candidate too, and when it wins the
row copied printed words: only the copying row is marked, its Keep not offered; so a shift marks the row that lost the
value, never an earlier row whose part says the same words. A row the chain does not hold was said in its OWN part
(D818 (B), ROWS-R4-8): a placing of its name (in the segment the writer names) that no chained row's anchor stands on, no
other unplaced row took, and that is not the words of a same-named chained row the chain's tie put on this row's copy
(swapped with that row's placing, either fits better: that row's values follow it better than they follow that row's
own, or this row's values follow that row's better than they follow it) - of those, the one its own values follow (the
fewest missing before its cut, then the nearest, then the earliest); never the first copy of its name, which can be
another row's anchor in the other leg. Its part runs to its cut or to where another unplaced row's part begins. Its item
quotes that part and says where a word of it was said only when that is elsewhere; with no such placing it has no part -
its item says it could not be placed in the order of the table's rows and quotes nothing. A value of it said outside its
own part marks the row whose window holds it (BOTH ROWS MARKED, below), so no act on one row moves another row's words
through it.
Typed cells, typed rows (Add a row) and a row his Keep holds are never matched; the claim is made once, before the acts,
so an act changes only the rows it names.

**The merged-row design** (the lead's D811, after Fable 5.2's answer to brief 4), positions only. (1) BOTH ROWS MARKED: a
chained row whose window holds words a PLACED row's cell was given - that value said there and unprinted, the taking cell
claiming nothing (the copy its item says was said with this row), or printed there by that cell after his Keep of it - is
marked too, in ONE item with the row that took them (a swap's two rows were such an item already; a column pulled up a
row is one item of every row it touched, the row that lost its value among them). Never words this row prints itself (a
copy marks only the copying row), words its own act decided, nor an unplaced row's words (its own: its item quotes them).
A row marked so answers Keep the row (as it prints), Type each column it lost, or Delete the row. (2) ROW ITEMS BY
POSITION: the PARTS are each chained row's window and each table's words before its first anchor (after the last word
printed before it, in no window); a part's left-out words are ONE must-act item (LEFT_OUT), not one-by-one entries - the
entries whose words all stand in parts are its (`absorbed`: no choice, no offer, no hold; one whose words stand in two
parts is named by its first word's item and answered when both items are - D818 (F), ACTS-R4-5) and the item quotes the
part, names each word group with its reason, says where words of another section go (typed there - ROWS-R4-7), says what
the row prints, and answers Keep the row as printed (KEEP_PRINTED: his override - since the lead's D818 (A) - tied to the
row's exact line, the words the item ASKED and the words it CARRIED as marked when he pressed it, which stay out, and the
marks it showed, by their content; any change of any of them reopens it, carried words moving into the asking
included; a part before a table's first row keeps the table as printed - its row lines, so any change of the table asks
again: ROWS-R4-9), Edit each cell (typed, never matched), Delete the row and Add a row. Delete the row decides every word
of its part nothing prints (unlike a deleted sentence in release 4.2, whose neighbours' undecided words hold it): so,
since D818 (E) (ROWS-R4-1, disclosure; its scope is today's), while the item asks words its own Delete the row - which
names its part, and says every word it leaves out, the asked and the carried - is the row's only Delete; the row line's,
a marked item's and the row check's are refused 'held', pointing to the item. The item asks about the words an entry of
it holds undecided and the words an act of his on ANOTHER row took out of the note; words a marked item carries (a broken
row's value said there) are that item's, and words his act on this row's cells took out are decided, shown only. A row
item is no flag: (3) MARKED is a separate state with its own fixed words - a traced value (1), or a mark a read added
(dictation.note.linecheck): the row-start read's start inside a part, after its row's anchor, its word left out; the
content question's yes or unsure on the words the item asks about of that row. The reads only ADD marks (a later "no"
removes none) and never answer an item; a mark a read adds after his Keep the row as printed reopens it. Marks are named
BY THEIR CONTENT, never by a check's id (D818 (A)): a start by its position, a content judgement by the row line and the
words it was given for - so a judgement given again, unchanged, never reopens a Keep made after it (every judgement given
before his latest Keep answers a later one of the same content). A content mark, once given for a part, stays on it
until his own act on that row - a Keep made after it, his edit of that row (it then reads otherwise), Delete the row -
never removed by another row's act nor by a later read. A read that could not be made adds
none, and the items say so; so (D818 (D)) do the table sections of a note holding a row item - which the page draws in the
Sign box and before Sign - and Sign's check makes it once more.

**The grouping by labels** (the lead's D828, lane B's B6b, after brief 9 and its check: every position rule for which
dictated words belong to which row broke on some way doctors talk). A table draft written since B6b carries a labels
record (dictation.note.labels): ONE Fable read of his whole dictation, note-blind, labelling every word - a segment's
(segment-<k>), an opener's, about no row (neither), unsure - FROZEN per dictation, regrouped after every act. The claim
above stays the position claim (anchors, the windows for a cell's claim, OUTSIDE); what changes is which question asks
each left-out word, from the labels and the trace alone, as brief 9's check's prototype built it (_group): P edges (a
row prints a segment's word - words he put back himself excluded), G edges (a source the writer gave a row that printed
nowhere, traced to its copies the draft claimed for nothing - one in the row's OWN segment first, its anchor's - the
trace flag restated on segments), union-find over rows and segments. A segment printed by exactly one row, nothing else
joined, is that row's QUESTION (row: its left-out words); a segment no row prints is one flagged question (unprinted:
Keep the table as printed, Add a row); every other component is ONE flagged question (conflict) naming all its rows and
asking all its segments' words - a merge, a swap, a copy, a value given from another segment. Flags (each said in the
item, MARKED): segment_two_rows, row_two_segments, given_other_segment, not_printed, unprinted_segment, copied,
prints_neither, no_segment, given_elsewhere, opener_outside_first_cell, segment_in_sentence. A question touching an
unsure, unlabelled or twice-labelled word is not checked (its rows must be confirmed). Words about no row stay today's
one-by-one entries; an entry is split into the runs of one label, so an opener's words, uncertain words and a segment's
are never one entry. THE ANSWERS (D828 (3)): Keep the row(s) as printed decides only its question's words, tied to the
question's whole content (kind, rows, segments, lines, asked words, flags, not checked) and answering only the content
marks it showed (D818 (A)); Delete the row and an Edit or Delete of a cell decide only the words of the row's OWN
segment that no other row prints - never an opener's, never words about no row, never another segment's or an uncertain
word: each of those is asked again where it now falls (B3: 'left leg.' asked by itself after the delete, offering the
head of the rows it opens); a Put it back of words about no row is into their own sentence, never a table cell (a put
back inside a table was a neighbour's cell). WITHOUT a valid read (not made, not a full read - D828 (5), interim):
every left-out word is asked one run at a time (today's entries, their Put it back never a cell), no position stretch is
used, no Edit or Delete of a row decides a word, and every table section - so the Sign box - says its rows were not
checked for merged or missing segments. The per-row content question is kept (each question asking words; unsure counts
as yes), and the row-start read is not made for such a draft. A draft with no labels record (written before B6b) keeps
the position grouping below, unchanged.

**Bold value marks** (the lead's D958, release 4.5 - Fable's option (d) of FOLLOWUP-1 and its interim side
emphasis). Cells stay whole runs: no word moves, nothing is set aside, nothing is asked. For each value cell the writer
also points to the run of it that states the finding - the number with its unit, or the 'no' with what it denies,
together with any word that changes or limits it - by the labels of its first and last words (dictation.note.schema's
`value`, stored on the cell as `value_run`); and for a row whose first cell opens with words that name what the next
rows share, said on their own (a leg), to those words (`opener`, stored on the row item as `opener_run`). ONE place
decides what prints bold: Evaluation.cell_strong - only in a labelled table answer read by eye; only a dictated, unmerged
cell; only a run every position of which, first to last, this cell alone prints (one unbroken run inside its own
cell); for a value cell only where the table check's CHECKED record stands before every act of his, names no dispute
of the cell and gives the checker's own run of that value (its `runs`, dictation.note.labels.value_runs) as the same
two positions, each compared with the same trim (D957: a run's last word moved back over the cell's trailing words the
trim drops, so runs differing only by a trailing lone ',' agree - the Dictation refutation's refute:false-green) - the
second reading's agreement, read with no new send; for the first column only a run that opens
the cell and is not the whole of it (no checker reading); at least one of its words left by the trim; and its words
fitting their column in the faces they print in. Anything else prints the cell plain, exactly as release 4.4 printed
it, and NOTHING about a mark raises Unreadable, opens an item, changes a word, a position, a claim, a dispute or an act.
The composition's row blocks and the review's cells name the run (lane R's STRONG: dictation.render.note_document), the
PDF and the Word file print it bold - and a side row with a heavier rule above it - and the coding text, the shown text
and every line stay the plain words. The run is part of what he signs: the digest is note_text.digest (the shown text,
and its runs only when a cell prints one, so every note without one keeps its digest). A table check record that makes
a value cell bold changes what the page draws, so it is no silent record (D800 (2)); a note over the PDF's page cap only
because of its bold runs prints plain (Evaluation.unmark, compose.load) - so no item ever comes from a mark. Old drafts
and stored answers without marks print exactly as before.

**The list** (N17, V1-D-20). A word the trim takes off an item's end (D957/D958: nothing but END_MARKS, a lone "," or
"." - never a letter or a digit) stays its sentence's position, printed by it, and is no entry. Every position the
composed body does not print as a located dictated word is on the list, in exactly one entry: the latest edit of his
that took it out of a sentence ("removed by your edit", decided by that edit); else the first set-aside entry of the
writer that covers it (its reason; must-act, one by one); else a run of unclaimed words in one segment ("not placed in
the note", N6; must-act) - but, with the parked check on, the words of a table's part are its row item's (D811 (2),
above): one item, no one-by-one answer; the entry names that item (`within`)
and is drawn answered when every item holding a word of it is (as it ships no part exists and `within` is always ''). An undecided entry holds the sentences its Put it
back would offer - the one printing the nearest printed
dictated word before it and the one printing the nearest after it, in transcript order - and any sentence printing one
of its own words: an edit, a delete or a keep-as-own of a held sentence is refused (V1-D-20 point 4). No Seen (V1-D-27).
A self-correction's or a repetition's entry none of whose words a sentence prints, with a valid link, offers Keep both
(Put it back, into release 4.2's places) and Keep the printed one (Leave it out, which then takes nothing printed out),
and shows the kept words as words. An entry whose words a sentence prints - in any note - offers Keep it in the note and
Leave it out (USED_LABELS), its ONE Leave it out naming EVERY place it takes those printed words out of ('Leave it out
of Findings, item 1'; 'Leave it out of Findings, item 1 and Impression, item 1'; 'Leave it out of all 3 places: A; B;
C'; places named alike told apart by their sentences' words in quotes): AN ANSWER CHANGES ONLY WHAT ITS LABEL NAMES (the
lead's D885 (3), lane B's B6j, after round 12's R12-VIEW-1 and the owner's Fable answer D884 - B6i's Leave it out of
each place decided the entry with its first press, so no order of answers took a patient's identity out of every place
it printed in; the press is release 4.2's, taking the words out of every sentence printing them), and names no copy as
kept:
NO ANSWER IS EVER LABELLED TO KEEP WORDS IT DELETES (the lead's D859 (N3), lane B's B6g, after round 9's R9-WORDS-1,
R9-IDEN-1, R9-VIEW-2 and R9-GATE-1 - release 4.2 labelled it Keep the printed one in a note without a table, and its
press took the printed one out). There is no "Keep this one" (the lead's D800 (1), after
lane B's combined refutation, SELFCORR-1 to -3: it was the one act that deleted printed words its link found by a text
search, and three rounds of location rules each changed a value other than the one corrected) - the doctor who wants
the first version types it, by the Edit of that value. A Keep this one stored before D800 is read as not made: its entry
is open again and the note prints as before it (Evaluation._apply_decision; RETIRED_KEEP_THIS_ONE). The kept words a
self-correction's entry shows are the occurrence that follows its corrected words in their own segment (the lead's
D792 (3), MERGE-2: positions only); when that occurrence is not printed, the entry shows none. A repetition's kept copy
is located as release 4.2 locates it - the first copy a sentence claims whole none of whose words is the entry's, else its
first occurrence - but never the entry's own words: where that first occurrence shares a word with the entry, it has none
(the lead's D859 (N2): release 4.2 fell back to it, often the entry's own printed words); when it is not printed, the
entry shows none.

**Acts.** The doctor's edits (NoteEdit.op) and decisions (NoteDecision, stored by the entry's positions [start, end))
are replayed in the order they were made: an edit by its id, a decision after the edit whose id it recorded
(`after_edit`, the last edit's id when it was made, under the dictation's lock) and before any later edit. validate_op
refuses an act on the state it would change, and the same function's state is what N16 recomputes at signing. With the
parked check on, D811's keep_printed records - since the lead's D818 (A) - the row line, the words the item asked, the words it carried as marked
and the marks it answered by their content, which validate_op takes from the item the page drew (one stored before D818,
tied to every left-out position and to marks by a check's id, is read as not made: the item is asked again); a
delete_item of a chained row decides its part's words, and while its row item asks words only the item's own (naming
its part) is taken (D818 (E)) - as it ships no row item opens, keep_printed is refused and a delete_item is release
4.2's ({op, item}). Since the lead's D838 (C) validate_op records the claim rule with every act of his on a table note
(TABLE_CLAIM) and - since the lead's D859 (N) - on a note without a table read under NOTE_CLAIM (its claim changed by its
set-aside entries said more than once, and no act of his recorded under release 4.2's claim standing), with every act of
his but a typed field's [Edit], stored under CLAIMED (the lead's D862 (R)); on any other note - a draft read under release
4.2's claim among them - it stores exactly what release 4.2 stores. B6i's Leave it out of one of several places
('leave_out_of', the lead's D879 (I2)) was offered by no released code and is offered no more (the lead's D885 (3)): a
decision stored with it - only lane B's test databases hold one - reads 'replay', unreadable, as release 4.2's and 4.3's
code reads it.

What the checks cannot catch is SPEC 3.6's list as revision 5 section 9 amends it: a word the speech engine missed or one
said outside a take (in neither the transcript nor the list); a whole run placed in the wrong section; a fact marked
`dictated` with words that do not show it (shown beside the fact); a misfit the writer calls a fit and names no other
template; the order of whole sentences; and in a table, a value under the wrong column or in the wrong row - a judgment
of meaning (D568), which the doctor makes by eye against his dictation drawn beside each table, as it ships (the lead's
D833 (B)). With the parked check on, BUILD-PLAN 3.6's check over each row makes it too, and since the lead's D805 a value
said with another row is caught by position (the row is one stretch), but not one said in its own row's part under the
wrong column, nor identical words; two rows the writer merged (D807's named gap) leave the dropped row's words in one row's
part, which since D811 is one row item he answers, marked when a read finds a segment start there or that the words say
more.
"""
import bisect
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field as dc_field
from datetime import date

from studio import physician_pdf
from studio.fable.document import canonical_text

from ..render import note_document, note_pdf, note_text
from .schema import (NOT_A_CELL, STATUS, STORED_SCHEMA, TABLE, TAGS, UNSTORABLE, WHY, column_keys, fact_item_id,
                     field, labelled_answer, table_answer)

DICTATED, TYPED = 'dictated', 'typed'
PUT_BACK, LEAVE_OUT = 'put_back', 'leave_out'  # dictation.models.NoteDecision's
# D800 (1): no longer a choice of any entry; a decision stored with it before D800 is read as not made (_apply_decision)
RETIRED_KEEP_THIS_ONE = 'keep_this_one'
SET_ASIDE, UNPLACED, EDITED = 'set_aside', 'unplaced', 'edit'
SELF_CORRECTION = 'self_correction'
CORRECTIONS = (SELF_CORRECTION, 'repetition')
IDENTIFIER = 'identifier'
SENTENCE_ENDS = '.?!'
# The lead's D843 (A) (2), after round 7: the closed set of sentence marks a cited word is read without, at its END only,
# when a source's copy is chosen among several (loose_surface) - full stop, comma, semicolon, colon, question mark,
# exclamation mark, ellipsis, each of Unicode category Po. Marks, not words: no other mark is taken off, so '5%' never
# reads as '5', and never a leading one, so a cited '.5' never reads as '5'
TRAILING_MARKS = '.,;:?!\u2026'
NOT_DOCUMENTED = 'Not documented.'
SHAPES = ('paragraphs', 'numbered', TABLE)  # lane T's section shapes (dictation.library's @4); no other is read
ANSWER_TYPED, ANSWER_NOT_DONE, ANSWER_NOT_APPLICABLE, ANSWER_ELSEWHERE = (
    'typed', 'not_done', 'not_applicable', 'sedation_elsewhere')
# V1-D-26: the third answer is accepted on this one fact key (an id comparison, as N10's), and only on a not_dictated
# answer of the writer's; the line it prints is the template's data, never written here
SEDATION_TIME = 'sedation_time'

# The Dictate screen's six typed fields (V1-D-3). The identity lines print first (V1-D-19); insurance is never printed.
FIELDS = ('patient', 'date_of_birth', 'date_of_service', 'place_of_service', 'insurance', 'referring_clinician')
IDENTITY_FIELDS = (('patient', 'Patient'), ('date_of_birth', 'Date of birth'))
HEADER_FIELDS = (('date_of_service', 'Date of service'), ('place_of_service', 'Place of service'))
REFERRING_FIELD = ('referring_clinician', 'Referring clinician')
ENDOSCOPIST = 'Endoscopist'
DATE_FIELDS = frozenset({'date_of_birth', 'date_of_service'})
REQUIRED_FIELDS = frozenset({'patient', 'date_of_birth', 'date_of_service'})
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
FIELD_CHARS, TYPED_CHARS, NAME_CHARS = 200, 4000, 120
_ISO_DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
FONTS = (physician_pdf.BODY, physician_pdf.BODY_SEMI, physician_pdf.DISPLAY)

# V1-D-21: the refusal when the writer names no other note type, verbatim; and the one when it names the other one
MISFIT_NONE = ('The note writer found that this dictation does not fit {title} and named no other note type, so it '
               'cannot be signed as {title}. Both procedures of one session are dictated as two notes. Write it again, '
               'or discard it.')
MISFIT_OTHER = ('The note writer found that this dictation fits {other} better than {title}, so it cannot be signed as '
                '{title}. Write it again as {other} or as {title}, or discard it. Writing it again loses your changes '
                'to this note.')

# The page's labels, by reason code and choice (SPEC section 1 as revision 5 amends it)
REASON_LABELS = {'filler': 'Filler', 'spoken_command': 'Spoken command', 'self_correction': 'Self-correction',
                 'repetition': 'Repetition', 'not_for_the_note': 'Not for the note', 'identifier': 'Identifier',
                 'other': 'Other', UNPLACED: 'Not placed in the note', EDITED: 'Removed by your edit'}
CHOICE_LABELS = {PUT_BACK: 'Put it back', LEAVE_OUT: 'Leave it out'}
CORRECTION_LABELS = {PUT_BACK: 'Keep both', LEAVE_OUT: 'Keep the printed one'}
IDENTIFIER_LABELS = {PUT_BACK: "This is not the patient's identity: keep it", LEAVE_OUT: 'Leave out'}
USED_LABELS = {PUT_BACK: 'Keep it in the note', LEAVE_OUT: 'Leave it out'}

# What a refused act answers (409; nothing appended). Fixed sentences: no word of the note, no name, no field.
REFUSALS = {
    'shape': 'This change is not understood. Reload the page and try again.',
    'unreadable': 'The note could not be written from this dictation. Try again, or discard it.',
    'missing': 'That part of the note is not there any more. Reload the page.',
    'held': 'First decide the words left out of the note next to this sentence: put them back or leave them out.',
    'decided': 'That choice was already made. Reload the page.',
    'choice': 'That choice is not offered here. Reload the page.',
    'text': 'Type the text, or choose another action.',
    'too_long': 'The text is too long for one sentence.',
    'unstorable': 'The text holds a character that cannot be saved. Remove it and try again.',
    'unprintable': 'The text holds a character the note cannot print ({name}). Remove it and try again.',
    'keep_own': 'This sentence cannot be kept as written. Edit it instead.',
    'field': 'That value cannot be used for this field.',
    'date': 'Type the date as year-month-day, for example 1970-01-31.',
    'answered': 'This question is already answered from your dictation.',
    'not_a_gap': 'This section already has text.',
    # the lead's D818 (E): a Delete the row other than its row item's own, while that item asks words (code 'held')
    'held_row': 'First answer the words this row leaves out, in its item under Questions and gaps: its own Delete the '
                'row says every word it leaves out.',
    # the lead's D885 (4) (lane B's B6j): the answer guard - the act would change a place its answer does not name, leave
    # a Leave it out's words in a place it named, or leave the note unreadable (answer_guard); nothing is appended
    'unnamed': 'This answer would change a part of the note it does not name, so it was not made. Reload the page.',
}

# The review payload's `items` (DICT-R-4): the page's words for each must-act item and its choices. Fixed words only.
FACT_CHOICE_LABELS = {ANSWER_TYPED: 'Type it', ANSWER_NOT_DONE: 'Not done', ANSWER_NOT_APPLICABLE: 'Not applicable'}
# D609 (the lead's decision after round 3, which found the fixed-line class a fourth time): a one-click answer's button
# is the exact line it adds to the note, so the click is the doctor confirming that sentence; and before Sign one Fable
# read (dictation.note.linecheck, the dictation loop's) checks every fixed line he chose against his dictated words and
# the note. Its result is an act appended to the draft's log (LINE_CHECK, never the doctor's); each line it finds
# contradicted, or could not check, is a must-act item quoting both, answered Keep the line or Remove it.
ADD = 'Add: {line}'
LINE_CHECK, KEEP_LINE, REMOVE_LINE = 'line_check', 'line_keep', 'line_remove'
AGREES, CONTRADICTED, UNCHECKED = 'agrees', 'contradicted', 'unchecked'
LINE_SOURCES = ('dictation', 'note', '')
LINE_CONTRADICTED = "You dictated: '{quote}'. This line says: '{line}'."
LINE_IN_NOTE = "Your note says: '{quote}'. This line says: '{line}'."
# D619 (2) (SIGN4-2): a contradiction quoted from a sentence of the note that has since changed - the finding stands
# until his Keep or Remove (D619 (1)), and the item says only what is true of the note as it stands
LINE_WAS_IN_NOTE = "Your note said: '{quote}'. It no longer does. This line says: '{line}'."
LINE_NOT_CHECKED = "This line could not be checked against your dictation. This line says: '{line}'."
LINE_CHOICE_LABELS = {KEEP_LINE: 'Keep the line', REMOVE_LINE: 'Remove it'}
# BP-10 (the lead's D777; BUILD-PLAN 3.6): the same check reads each table row as it prints (its one line, BP-11); a
# row it doubts with a quote found, or could not check, is a must-act item quoting both, named by its place in its
# table, as a line's is; the row is current for Sign by its id and exact text, so its finding is of that text
DOUBTED = 'doubted'
ROW_DOUBTED = "You dictated: '{quote}'. This row says: '{row}'."
ROW_NOT_CHECKED = "This row could not be checked against your dictation. This row says: '{row}'."
# CELL-5 of B1's refutation: a doubted row quotes what he dictated, a transcript segment's words - never a line of the
# note, its own line least of all (that shows him nothing he said): a row's quote comes from the dictation alone
ROW_SOURCES = ('dictation', '')
KEEP_ROW = 'keep_row'  # Keep the row: his answer to that check's finding of that row's exact text (as KEEP_LINE)
# Lane B's B2 (Auto mode, the lead's D777; BUILD-PLAN 4.4): who chose the note type a review is written in - the
# doctor (at the Dictate screen, at "Choose the note type", or by a Change) or Auto's two reads that agreed. These
# checks hold no record: dictation.note.compose reads it from the records and review() names it
CHOSEN_BY_DOCTOR, CHOSEN_BY_AUTO = 'doctor', 'auto'
# D792 (the lead's, after B1's second refutation, in place of the first repair's places and move_words): his own typed
# words into an empty cell of a row - "Type it" - printed as an Edit's are
TYPE_CELL = 'type_cell'
# D796 (1) (the lead's, on the second repair's open items): "Add a row" - a row of his own typed words at the END of
# a table, one cell a column he typed into, printed as Type it's words are; the row check reads it
ADD_ROW = 'add_row'
DELETE_ROW = 'delete_item'  # Delete the row: the item's own act (validate_op's delete_item)
ROW_CHOICE_LABELS = {KEEP_ROW: 'Keep the row', DELETE_ROW: 'Delete the row'}
# THE TABLE CHECKER (lane B's B6k: the owner's D889, by his standing D568 - dictation.note.labels): one note-blind Fable
# read of a table note's labelled dictation, compared with the cells the writer's draft prints (labels.disputes), a Fable
# referee for the cells they disagree on, and its RECORD appended to the draft's act log by the dictation loop (never his
# act): {op: TABLE_CHECK, state, kind, job, run, request, document, disputes: [{sentence, table, item, column, printed,
# heard, answer}], referee}. Applied here exactly: a dispute the referee gave the checker with the SAME words pins its cell
# to the checker's copy (_repins: only the marks move); one whose copy would change what prints (other words, or none),
# that the referee was unsure of, or that no referee answer settled is a must-act ROW item showing both (kind 'row', as
# BP-10's, its answers Keep the row - KEEP_ROW on this record - and Delete the row; his Edit or Delete of the cell, or of
# the row, answers it too); a check not made, or whose job ended with no record, leaves every row of the writer's to check
# against his dictation (the same item, its own words) - never a silent pass; and while the check is out Sign waits (its
# own item, TABLE_CHECKING)
TABLE_CHECK = 'table_check'  # the record's op (dictation.note.labels.TABLE_CHECK)
TABLE_CHECKING = 'table_check'  # the review item of a check still out (no answer: Sign waits; dictation.views_note)
TABLE_CHECKED, TABLE_NOT_CHECKED = 'checked', 'not_checked'
WRITER_COPY, CHECKER_COPY = 'writer', 'checker'
CHECK_ANSWERS = (WRITER_COPY, CHECKER_COPY, 'unsure', 'none')
DISPUTED = 'disputed'
CHECK_ROW_LABELS = {
    DISPUTED: '{place}: a second reading of your dictation heard this row differently',
    TABLE_NOT_CHECKED: '{place}: a second reading of your dictation could not check this row - check it against your '
                       'dictation yourself',
}
CHECK_ROW_WORDS = {
    'heard': "{column}: this row prints '{printed}'; the second reading heard '{heard}'.",
    'none': "{column}: this row prints '{printed}'; the second reading did not hear that as this row's {column}.",
    # lane B's B6m (D896 Q1): a disputed cell another card's act emptied stays asked, saying what it prints now
    'heard_nothing': "{column}: this row prints nothing there now; the second reading heard '{heard}'.",
    'none_nothing': "{column}: this row prints nothing there now, and the second reading heard no {column} for this row.",
    'row': "This row says: '{row}'.",
}
# The anchored row rule (the lead's D805, list-free per D807; D803 (1), THE ROW IS ONE STRETCH): a table row whose
# values are not one stretch of his dictation is ONE must-act item (a swap's two rows one item), answered Keep the row
# (KEEP_STRETCH: his override for the row's exact content, its cells' words claimed where they were said), Type (a cell,
# never matched), Delete (a cell: its words stay on the list where they were said) or Delete the row. Fixed words only:
# what they quote is the transcript's own words, what they name the template's titles and the row's place
STRETCH = 'stretch'
KEEP_STRETCH = 'keep_stretch'
STRETCH_LABEL = "This row's values are not one stretch of your dictation."
STRETCH_PAIR_LABEL = 'These two rows each hold a value said with the other row.'
STRETCH_WORDS = {
    'quote': "{place}: you dictated '{quote}'.",
    'order': "{place}: its {column} could not be placed in the order of this table's rows.",
    'loose': "You dictated '{quote}'.",
    'no_anchor': '{place}: no {column} of it was found in your dictation, so it cannot be placed among the rows.',
    'with_row': "{column} '{words}' was said with {other}.",
    'outside': "{column} '{words}' was said outside any row.",
    'after': "{column} '{words}' was said in this row's part of your dictation, but after words the note prints "
             'elsewhere.',
    'printed': "{column} '{words}' was said only where the note already prints it, in {other}.",
    'partly': "{column} '{words}' was said only where the note already prints part of it, '{part}', in {other}.",
    # D811 (1): a row whose part holds words another row was given (BOTH ROWS MARKED)
    'given': "Its part of your dictation holds '{words}', which the note writer gave to {other}.",
    'taken': "Its part of your dictation holds '{words}', which prints in {other}.",
    'inside': "Inside this row's part of your dictation the note prints other words: {words}.",
    'now': "It prints now: '{row}'.",
    'nothing': 'It prints nothing now.',
    'keep': "Keep the row prints: '{row}'.",
    'delete': "Delete the row takes '{row}' out of the note.",
    'delete_nothing': 'Delete the row takes nothing out of the note.',
}
STRETCH_CHOICES = {'keep': 'Keep the row', 'type': 'Type {column}', 'delete': 'Delete {column}',
                   'delete_row': 'Delete the row'}
STRETCH_PAIR_CHOICES = {'keep': 'Keep {place}', 'type': 'Type {cell}', 'delete': 'Delete {cell}',
                        'delete_row': 'Delete {place}'}
UNPRINTED_ROW = '{section}, a row that prints nothing now'
# The lead's D811 (Fable 5.2's answer to brief 4, adopted), THE MERGED-ROW DESIGN, positions only: (1) BOTH ROWS MARKED -
# a row whose part of the dictation (its window) holds words another row's cell was given (unprinted there, the taking
# cell claiming nothing, or printed by it after his Keep of that row) is marked too, in one item with that row; (2) ROW
# ITEMS BY POSITION - each chained row's left-out words inside its window, and a table's left-out words before its first
# anchor, are ONE must-act item each (LEFT_OUT), answered Keep the row as printed (KEEP_PRINTED: his override, tied to
# the row's exact line, its left-out words and the marks the item showed), Edit a cell, Delete the row or Add a row;
# (3) the two reads only ADD marks (dictation.note.linecheck): a segment start inside a part, after its anchor, whose
# words are left out, and a row item the content question answered yes or unsure. Fixed words only: what they quote is
# the transcript's own words, what they name the template's titles and the row's place
STRETCH_GROUP_LABEL = "A value said in one of these rows' part of your dictation was given to another of them."
STRETCH_TAKEN_LABEL = "Words said in this row's part of your dictation print in another row."
LEFT_OUT = 'left_out'
KEEP_PRINTED = 'keep_printed'
BEFORE_FIRST = 'before'  # a table's part before its first anchor: its item's id 'left_out:before:<section key>'
LEFT_OUT_LABEL = "Words said in this row's part of your dictation are not in the note."
LEFT_OUT_BEFORE_LABEL = "Words said before this table's first row are not in the note."
LEFT_OUT_WORDS = {
    'row': "{place}: you dictated '{quote}'.",
    'before': "Before the first row of {section}: you dictated '{quote}'.",
    'out': 'Not in the note: {groups}.',
    'group': "'{words}' ({reason})",
    'prints': "It prints: '{row}'.",
    'prints_nothing': 'It prints nothing now.',
    'start': 'Marked: a new segment starts in this part of your dictation, and its words are not in the note.',
    'content_row': 'Marked: the check found that these words may say something about the patient that the row does '
                   'not.',
    'content_before': 'Marked: the check found that these words may say something about the patient that the table '
                      'does not.',
    'starts_unread': 'Where each new segment starts could not be checked: read these words yourself.',
    'content_unread': 'These words could not be checked against the row: read them yourself.',
    # the lead's D818 (E): what the item's own Delete the row leaves out - every word of its part it asks or carries as
    # marked, quoted - and (F, ROWS-R4-7) where words that belong to another section go
    'delete': "Delete the row takes '{row}' out of the note and leaves out every word of its part: {words}.",
    'delete_nothing': 'Delete the row leaves out every word of its part: {words}.',
    'elsewhere': 'Words that belong to another section of the note are typed there.',
}
# the lead's D818 (D): the row-start read of a note holding a row item not made - every table section of the review says
# so (`starts_unread`), and the page draws it in the Sign box and before Sign
STARTS_UNREAD_NOTE = ('Where each new segment starts in the table dictation could not be checked: read the words the '
                      'tables leave out yourself.')
LEFT_OUT_CHOICES = {'keep': 'Keep the row as printed', 'edit': 'Edit {column}', 'delete_row': 'Delete the row',
                    'add_row': 'Add a row'}
LEFT_OUT_BEFORE_CHOICES = {'keep': 'Keep the table as printed', 'add_row': 'Add a row'}
# D811 (3): what a check result records of the two reads - the row-start read's state, and each row item's answer to
# the content question ('unsure' counts as yes: it marks; 'unchecked' when the check could not be made or read)
STARTS_READ, STARTS_NOT_READ = 'read', 'not_read'
# The lead's D828 (B6b): a draft's labels record (dictation.note.labels: the op, and its two states), and how its
# evaluation groups the left-out words of its tables - by the labels of a valid read, or one run at a time without one
LABELS, LABELS_READ, LABELS_NOT_READ = 'labels', 'read', 'not_read'
LABELLED, UNLABELLED = 'labelled', 'unlabelled'
# THE ONE GATE (lane B's B6c: the lead's D833 (B), after the paid writer test D832 and six reviews of the automatic row
# check, D831): a table note's rows are the doctor's to check by eye against his dictation, drawn beside each table with
# each row's words marked - no AI read and no position rule judges where a word belongs (the module's "Rows checked by
# eye"). (A)'s automatic row check - the anchored row rule (D805), the merged-row design and its row items (D811), the
# row-start read and the content question (D811 (3)), the check over each row (BP-10), the labelling read and its
# grouping (D828) - is PARKED behind it: unreachable while it is False, as it ships, and kept tested with it True
AUTOMATIC_ROW_CHECK = False
# The lead's D838 (C), after round 6 (GATE-R6-1, R6-WORDS-3; D837 (2)): the claim rule a table note's acts are made under
# while its rows are checked by eye - since the lead's D854 (lane B's B6f, after round 8), the writer's set-aside entries
# first, then the copy by surface read loosely, a row's sources said equally often one saying (B6f-B6i's
# rules, deleted since); B6e's copy by surface with its exact tier was 'by-eye/copy-by-surface/2', B6d's 'the copy said with
# its row' 'by-eye/copy-said-with-its-row/1'. validate_op records it with every act of his (a decision's data through
# decision_data), and a table draft is read only under the rule its acts were made under: an act of his recorded under
# another - none, B6d's, B6e's, B6f's ('by-eye/set-asides-first-one-saying/3'), B6g's, or this one read with the parked
# check on - makes it unreadable ('replay'). Given a new value whenever what a cell or a set-aside entry claims changes, so no
# older act is ever re-read under it - since the lead's D859 (lane B's B6g, R9-WORDS-2) with ONE ORDER;
# since the lead's D862 (W) (lane B's B6h, R10-WORDS-1) ONE ORDER placing each row at the copy of its name its own words
# follow before another row is said, and the set-aside's exact surface deciding only where it tells the set-aside apart
# (B6g's was
# 'by-eye/set-asides-first-one-saying-one-order/4'); since the lead's D879 (lane B's B6i, after round 11) each cell
# printing a copy of its own row's stretch, the set-asides choosing among the copies no cell needs, a used entry's Leave
# it out offered once per place it prints in (B6h's was 'by-eye/set-asides-first-one-saying-one-order/5'); since the
# lead's D885 (2) (lane B's B6j, after round 12) no copy is chosen among: a source said once in the segment it names
# pins that copy, one said more than once is NOT PINNED (B6i's was 'by-eye/set-asides-first-own-stretch/6')
TABLE_CLAIM = 'by-eye/pinned/7'
# The lead's D859 (N) (lane B's B6g, after round 9's R9-WORDS-1, R9-IDEN-1, R9-VIEW-2, R9-GATE-1 - one class, live since
# release 4.2): the claim rule of a note WITHOUT a table whose claim the writer's set-aside entries said more than once
# change - each choosing its copy before the note's sentences (_claim_set_asides), as a table note's do. A draft read
# under it (`note_rule`: its claim changes, and no act of his recorded under release 4.2's claim stands) records it with
# every act of his but a typed field's [Edit] (CLAIMED, below); a draft read under release 4.2's claim - its claim
# unchanged, or an act of his recorded under release 4.2's claim standing, which records none - stores exactly what
# release 4.2 stores, and such an act is replayed under release 4.2's claim, exactly as it was decided (_claim); acts
# under both make the draft unreadable ('replay')
NOTE_CLAIM = 'set-asides-first/1'
# The lead's D862 (R) (lane B's B6h, after round 10's R10-IDEN-1, R10-WORDS-2 and R10-GATE-1): release 4.2's and 4.3's
# code never reads a recorded rule, so after a switch-back from this release it would replay an act made under
# NOTE_CLAIM under release 4.2's claim - on other copies of the words than the ones the doctor saw - and could sign
# without them. So every such act is STORED UNDER A KIND THEIR REPLAY DOES NOT KNOW: a NoteEdit's op {op: CLAIMED, claim:
# NOTE_CLAIM, act: the edit}, a NoteDecision's choice CLAIMED with his own choice in its data ({after_edit, claim, act,
# sentence}); their replay ends on it (Unreadable('replay'): their server answers the draft unreadable and refuses Sign
# and every act - release 4.3's page, which has no drawing of that answer, shows an empty note with Sign off: round 11's
# R11-VIEW-1 - never a note), and this release replays the act it wraps. A typed field's [Edit] (FIELD_EDIT: the header's typed form, the same under either
# claim, and what the hand-off reads from a signed draft at any release) is stored as release 4.2 stores it and is no act
# of the rule's. A table note's acts keep their shape: no earlier release reads a table template (its library has none:
# 'template'). An act naming NOTE_CLAIM in any other shape is no act this release stores: 'replay'
CLAIMED = 'claimed'
FIELD_EDIT = 'field'
# The label classes (dictation.note.labels' own words): a segment's, an opener's, words about no row, unsure; and a word
# no good range labels or two do - each with the uncertain classes (its own question, the rows touching it not checked)
SEGMENT_CLASS, OPENER_CLASS, NEITHER_CLASS, UNSURE_CLASS = 'segment', 'opener', 'neither', 'unsure'
UNLABELED_CLASS, TWICE_CLASS = 'unlabeled', 'twice'
UNCERTAIN_CLASSES = (UNSURE_CLASS, UNLABELED_CLASS, TWICE_CLASS)
# D828 (2), (3): the must-act items the labels make - a segment QUESTION (a row's own, a CONFLICT of rows and segments,
# a segment the table does not print) and a RUN of words an act of his took out and did not decide - answered by ANSWER
# (Keep the row(s) as printed, Keep the table as printed, Leave it out: each tied to the item's content; Put it back:
# the run's words printed in its own sentence); REASKED, the owner of a word an act took out without deciding it
QUESTION, RUN, ANSWER, REASKED = 'question', 'run', 'answer', 'reasked'
QUESTION_ROW, QUESTION_CONFLICT, QUESTION_UNPRINTED = 'row', 'conflict', 'unprinted'
KEEP_TABLE = 'keep_table'
QUESTION_LABELS = {
    QUESTION_ROW: "Words said about this row's segment of your dictation are not in the note.",
    QUESTION_CONFLICT: "These rows and the segments of your dictation do not match one to one.",
    QUESTION_UNPRINTED: 'A segment of your dictation is printed in no row of the table.',
}
QUESTION_WORDS = {
    'said': "You dictated: '{quote}'.",
    'out': 'Not in the note: {groups}.',
    'none_out': 'Every word of it is in the note or decided.',
    'group': "'{words}' ({reason})",
    'prints': "{place} prints: '{row}'.",
    'prints_nothing': '{place} prints nothing now.',
    'elsewhere': 'Words that belong to another section of the note are typed there.',
    'not_checked': 'Which segment some of these words are about could not be read: read them yourself.',
    'content': 'Marked: the check found that these words may say something about the patient that the rows do not.',
    'content_table': 'Marked: the check found that these words may say something about the patient that the table '
                     'does not.',
    'content_unread': 'These words could not be checked against the rows: read them yourself.',
    'delete': "Delete the row takes '{row}' out of the note; any word it prints that is not about its own segment is "
              'asked again.',
}
FLAG_WORDS = {
    'segment_two_rows': 'Marked: one segment of your dictation is printed in more than one row.',
    'row_two_segments': 'Marked: a row prints words of more than one segment of your dictation.',
    'given_other_segment': 'Marked: a row was given words said about another segment, and they print nowhere.',
    'not_printed': 'Marked: a segment of your dictation is printed in none of these rows.',
    'unprinted_segment': 'Marked: no row of the table prints it.',
    'copied': 'Marked: a row was given words the note already prints elsewhere.',
    'prints_neither': 'Marked: a row prints words that are about no row of the table.',
    'no_segment': 'Marked: a row prints dictated words that are about no segment.',
    'given_elsewhere': 'Marked: a row was given words said outside the tables.',
    'opener_outside_first_cell': 'Marked: a row prints words naming the rows after them (such as a leg) in a cell '
                                 'other than its first.',
    'segment_in_sentence': 'Marked: words about a segment print in a sentence, not in a row.',
}
QUESTION_CHOICES = {'keep': 'Keep the row as printed', 'keep_rows': 'Keep the rows as printed',
                    'keep_table': 'Keep the table as printed', 'edit': 'Edit {column}', 'edit_in': 'Edit {cell}',
                    'delete_row': 'Delete the row', 'delete_row_in': 'Delete {place}',
                    'add_row': 'Add a row', 'add_row_in': 'Add a row to {section}'}
RUN_LABELS = {
    OPENER_CLASS: 'Words that name the rows after them (such as a leg) are not in the note.',
    NEITHER_CLASS: 'Words your edit took out of a row are about no row of the table.',
    UNSURE_CLASS: 'Words your edit took out of the note: which row they are about could not be read.',
    UNLABELED_CLASS: 'Words your edit took out of the note: which row they are about could not be read.',
    TWICE_CLASS: 'Words your edit took out of the note: which row they are about could not be read.',
}
RUN_CHOICES = {'put_back': 'Put it back into {place}', 'head': 'Put it back at the head of {place}',
               'leave_out': 'Leave it out'}
# D828 (5): the labelling read of a table note not made or not valid - every table section of the review says so (the
# page draws it in the Sign box and before Sign, as D818 (D)'s sentence)
LABELS_UNREAD_NOTE = ('Which row each word of the table dictation is about could not be read: the rows were not '
                      'checked for merged or missing segments. Read the words the tables leave out yourself.')
OPENER_REASON = 'opener'  # the reason label of an entry of an opener's words (D828 (3)): names the rows after it
REASON_LABELS_LABELLED = {OPENER_REASON: 'Names the rows after it', 'uncertain': 'Not checked'}
SAYS = ('yes', 'no', 'unsure')
MARKING_SAYS = ('yes', 'unsure')
PART_UNCHECKED = 'unchecked'
GONE_ROW = 'a row no longer in the note'
ANCHOR_PLACINGS = 512  # the placings of one row's anchor tried at most (its sources' copies combined); past it: none
FLAG_REASONS = {'not_dictated': 'Not in your dictation', 'partly': 'Only partly in your dictation',
                'not_checked': 'Not checked', 'answered_twice': 'Answered twice by the writer',
                'fact_not_found': 'Not found in your dictation', 'fact_not_in_note': 'Its words are not in the note',
                # lane B's B6o (D906 (1), (2)): a fact of a labelled table answer cited with labels that fail - not located,
                # its flag naming both readings (Evaluation._review_items)
                'fact_labels': "The writer's labels and its words disagree",
                'found_elsewhere': 'Found in another place',
                'not_applicable_refused': 'Marked not applicable, which this question does not allow'}
SENTENCE_MARKS = {'not_found': 'Not found in your dictation', 'joined': 'Joined from two places in your dictation',
                  # the lead's D885 (2) (lane B's B6j): NOT PINNED - a source whose words are said more than once in
                  # the segment it names, nothing saying which time; its place first ('Before you sign' lists labels)
                  'not_pinned': '{place}: said more than once in your dictation - which time belongs here is yours '
                                'to say',
                  # lane B's B6o (the lead's D906 (2), the owner's Fable answer D905): a source of a labelled table
                  # answer whose labels are not the words it quotes - NOT PINNED, never a copy chosen by its surface (B6m's
                  # other-row words, for the one shape of it B6m refused, are subsumed) - its card naming each such
                  # source's two readings (_readings), the dictated words before the writer's, nothing pre-selected
                  'labels': '{place}: {readings}. Nothing prints here until you answer.',
                  'labels_rest': '{place}: {readings}. Only its other words print here until you answer.',
                  # lane B's B6p (the lead's D912 P2 (i), R17-WORDS-2): words he put back himself print there too -
                  # said as his, and that an answer here takes them out too (each replaces or deletes the whole sentence)
                  'labels_yours': "{place}: {readings}. Only the words you put back print here, '{yours}', and an "
                                  "answer here takes them out too.",
                  'labels_rest_yours': "{place}: {readings}. Only its other words and the words you put back, "
                                       "'{yours}', print here, and an answer here takes them out too.",
                  'unprintable': 'A character the note cannot print: {name}',
                  # LOSS-3 of B1's refutation: a cell's word wider than its column at every size down to lane R's least
                  # (note_pdf.too_wide) - never split in the PDF, so his to shorten or space before Sign
                  'too_wide': 'A word too wide to print in its column: {word}'}
# lane B's B6o (the lead's D906 (2)): one source's two readings, in plain words - the dictated words its labels point
# at (each of its tags that is a label of this draft's document, in the writer's order) and the words it quoted; each
# true of every input that makes it (labels naming no word of this dictation, or none; no words quoted)
LABEL_READINGS = {
    'both': "the writer's labels point at '{pointed}' in your dictation, but its words say '{quoted}'",
    'no_labels': "the writer's words say '{quoted}', but its labels point at no word of your dictation",
    'no_words': "the writer's labels point at '{pointed}' in your dictation, but it quoted no words",
    'neither': "the writer's labels point at no word of your dictation, and it quoted no words",
    # lane B's B6p (the lead's D912 P2 (ii); B6o's Left (e)): the two readings are the SAME words (loose_surface, D843 - in
    # any order): the card says WHERE they disagree, as _tagged_run tests it, in its order (_same_kind) - never 'X ... but
    # its words say X', true and no difference he can see
    'same_no_line': "the writer's labels and its words name the same words, '{quoted}', but it names a line your "
                    "dictation does not have",
    'same_not_labels': "the writer's labels and its words name the same words, '{quoted}', but some of its labels are "
                       "not labels of your dictation",
    'same_twice': "the writer's labels and its words name the same words, '{quoted}', but its labels point at one word "
                  "of your dictation more than once",
    'same_order': "the writer's labels and its words name the same words, '{quoted}', but its labels name them out of "
                  "the order you said them",
    'same_apart': "the writer's labels and its words name the same words, '{quoted}', but its labels point at words you "
                  "did not say together",
    'same_other_line': "the writer's labels and its words name the same words, '{quoted}', but its labels point at them "
                       "in another line of your dictation than the one it names",
    # lane B's B6q (the lead's D918; round 18's R18-WORDS-2): its labels point at the words in MORE THAN ONE line - they
    # straddle a line break, whatever line it names - of which 'same_other_line' (all of them in another line than the
    # one it names) is not true
    'same_lines': "the writer's labels and its words name the same words, '{quoted}', but its labels point at them in "
                  "more than one line of your dictation, and it names only one",
    'same_quote_order': "the writer's labels and its words name the same words, '{quoted}', but its words are not in the "
                        "order you said them",
}
# what N2's 'Keep as your own' keeps for such a source (D906 (2)): the writer's text, its detail's "The writer wrote: ..."
KEEP_WRITERS_TEXT = "Keep the writer's text as your own"
# lane B's B6p (the lead's D912 P1; round 17's R17-WORDS-1): a writer's SET-ASIDE entry of a labelled table answer whose
# labels fail is NOT PINNED (it claims nothing: _claim) and ASKED, never dropped - one must-act item (ASIDE, its id
# 'aside:<the entry's id>') naming the writer's reason and both readings (_readings), and a correction's words kept
# instead (_kept_said); its one answer KEEP_ASIDE keeps the note as it prints. Nothing is located, set aside or taken out
# for it - a set-aside never prints a word - so its words print where the note's other parts print them and are listed
# otherwise, and he changes a line himself; release 4.2's and 4.3's replay refuse the act (an unknown op: 'replay')
ASIDE = 'aside'
KEEP_ASIDE = 'keep_aside'
ASIDE_LABEL = '{reason}, set aside by the writer: {readings}. Nothing is set aside for it.'
ASIDE_DETAIL = ('Its words print wherever another part of the note prints them, and any that do not are listed under Not '
                'in the note. Change a line yourself if they should not print.')
ASIDE_KEPT = 'The words it kept instead: {kept}.'
KEEP_ASIDE_LABEL = 'Keep the note as it prints'
FIELD_LABELS = dict(IDENTITY_FIELDS + HEADER_FIELDS + (REFERRING_FIELD, ('insurance', 'Insurance')))
FIELD_REASONS = {'empty': 'not set', 'date': 'not a date (type it as year-month-day, for example 1970-01-31)',
                 'unprintable': 'cannot print as typed',
                 'too_long': 'too long', 'text': 'cannot be used', 'insurance': 'not one of the choices'}
OTHER_MARKS = {'empty_note': 'Nothing in this note would print, so it cannot be signed. Write it again, or discard it.',
               # LOSS-2 of B1's refutation: lane R's 30-page cap (note_pdf.MAX_PAGES), told before Sign
               'too_long': 'This note would print on more than 30 pages, the most one note can print, so it cannot be '
                           'signed. Make it shorter by deleting rows or sentences, or discard it and dictate it as two '
                           'notes.',
               'name_to_print': 'Set the name to print on your notes, then reload this page.',
               'practice_name': "This practice's name cannot print on a note. Ask CPT Studio to correct it.",
               'template_text': 'This note type holds a character the note cannot print ({name}). Ask CPT Studio to '
                                'correct it.',
               # lane B's B6k (the owner's D889): the table check still out - no answer is his to give, and Sign waits
               # lane B's B6m (the lead's D896 Q2, R14-VIEW-2): every answer waits for it since B6l, and the page shows
               # what it found when it ends (it polls) - no reload
               TABLE_CHECKING: 'A second reading of your dictation checks the table rows: every answer waits for it, '
                               'and so does Sign.'}


class Unreadable(Exception):
    """The draft cannot be checked: the template, the transcript or the stored answer is not the shape they must be,
    or the acts do not replay. ``reason`` is a fixed code; the page offers Try again or Discard (V1-D-9)."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


class OpRefused(Exception):
    """An act refused on the current state (409, nothing appended): ``code`` names it; ``message`` is its sentence (the
    code's own, or REFUSALS[``sentence``] where one code has more than one: a date's 'field' says its form, SG-4)."""

    def __init__(self, code, *, sentence='', **values):
        super().__init__(code)
        self.code = code
        words = REFUSALS[sentence or code]
        self.message = words.format(**values) if values else words


# --- words, keys and printing -----------------------------------------------------------------------------------------

def word_key(word: str) -> str:
    """The word's key: NFC, leading and trailing punctuation (category P) removed, case-folded, NFC."""
    text = unicodedata.normalize('NFC', word)
    start, end = 0, len(text)
    while start < end and unicodedata.category(text[start]).startswith('P'):
        start += 1
    while end > start and unicodedata.category(text[end - 1]).startswith('P'):
        end -= 1
    return unicodedata.normalize('NFC', text[start:end].casefold())


def loose_surface(word: str) -> str:
    """The lead's D843 (A) (2): a word as a copy is read against a citation no copy reads as exactly - NFC, case-folded
    and NFC again (word_key's case), then its trailing sentence marks (TRAILING_MARKS) taken off its end; its leading
    characters and every other mark stay, so a cited '.5' never reads as '5', nor '5%' as '5'."""
    return unicodedata.normalize('NFC', unicodedata.normalize('NFC', word).casefold()).rstrip(TRAILING_MARKS)


# The lead's D957 and D958 (release 4.5; Fable's rule on the table cells' look, its part 3): the marks the very END of a
# printed item loses - comma, semicolon, colon, full stop - and no other, so a '?', '!', '…', '%', '+', '-', '/' or a
# quote prints. Not TRAILING_MARKS: that set reads a copy against a citation (loose_surface); this one prints.
END_MARKS = ',;:.'


def trim_end(words) -> list:
    """D957/D958: ``words`` (the transcript's own, each a run of non-space characters, in order) with END_MARKS taken
    off the very end of the whole item, repeated until none is left: while words remain, the last word loses the
    END_MARKS at its end; a word left with nothing (a lone ',' is a word) is dropped, its joining space with it, and the
    word before it is trimmed the same way; the first word that keeps a character ends it. Never a mark at an item's
    start or inside it ('.5' keeps its point, '2.1' its decimal mark), never any other character, so never a letter or
    a digit. The ONE trim: print_words and print_cell print what it leaves, so every reader of a printed item reads it
    trimmed."""
    kept = list(words)
    while kept:
        last = kept[-1].rstrip(END_MARKS)
        if last:
            kept[-1] = last
            break
        kept.pop()
    return kept


def print_words(words) -> str:
    """N3: ``words`` (the transcript's own, in transcript order) trimmed at the end (trim_end: , ; : . there only) and
    joined by one space, the first character's case and at most one closing period the only other changes; an item the
    trim leaves empty prints '' and gets no period."""
    text = ' '.join(trim_end(words))
    if not text:
        return ''
    first = text[0]
    if first.islower():
        capital = first.upper()
        if len(capital) == 1:
            text = capital + text[1:]
    if text[-1] not in SENTENCE_ENDS:
        text += '.'
    return text


def print_cell(words) -> str:
    """BP-4 (the lead's D777), beside N3: a table's cell prints ``words`` (the transcript's own, in transcript order)
    trimmed at the end (trim_end, D957/D958: , ; : . there only) and joined by one space, and nothing else - no capital,
    no period added; N3's two changes stay for sentences. So a cell never ends in , ; : or . ('a.m.' prints 'a.m')."""
    return ' '.join(trim_end(words))


def _xml_char(ch: str) -> bool:
    """Allowed in XML 1.0 (Word's XML): a tab, a line break, or a character outside the controls, the surrogates and
    U+FFFE and U+FFFF. Bounds are characters, so no five-digit literal sits under dictation/ (DS-27's scan)."""
    return (ch in '\t\n\r' or ' ' <= ch <= '\ud7ff' or '\ue000' <= ch <= '\ufffd'
            or '\U00010000' <= ch <= '\U0010ffff')


def _char_name(ch: str) -> str:
    return unicodedata.name(ch, f'U+{ord(ch):04X}')


def _first_difference(text: str, other: str) -> str:
    """The first character of ``text`` that a filter changed or removed to make ``other``."""
    for index, (mine, theirs) in enumerate(zip(text, other)):
        if mine != theirs:
            return text[index]
    if len(text) > len(other):
        return text[len(other)]
    return text[-1] if text else ''


def _not_canonical(text: str) -> str:
    """The first character canonical_text would change: a CR or NUL, one NFC replaces, or a combining mark NFC
    composes with what precedes it."""
    for ch in text:
        if ch in '\r\x00' or unicodedata.normalize('NFC', ch) != ch or unicodedata.combining(ch):
            return ch
    return text[-1] if text else ''


def unprintable(text) -> str:
    """N11 for one printed string: '' when every character prints exactly as stored - allowed in Word's XML,
    canonical_text(text) == text, the PDF's own filters change nothing (clean_text, displayable in each report font),
    and no letter is written right to left (bidirectional classes R and AL: the PDF lays text out in its stored order,
    so the page and the files would show it in different orders; lane R's build refuses it at signing,
    note_document.RIGHT_TO_LEFT, so it is a must-act here before Sign, never a refusal at Sign) - else the Unicode name
    of the first character that does not, which the page shows."""
    if not isinstance(text, str):
        return 'NOT TEXT'
    for ch in text:
        if not _xml_char(ch):
            return _char_name(ch)
    if canonical_text(text) != text:
        return _char_name(_not_canonical(text))
    cleaned = physician_pdf.clean_text(text)  # also registers the report fonts, which displayable reads
    if cleaned != text:
        return _char_name(_first_difference(text, cleaned))
    for font in FONTS:
        shown = physician_pdf.displayable(text, font)
        if shown != text:
            return _char_name(_first_difference(text, shown) or text[-1])
    for ch in text:
        if unicodedata.bidirectional(ch) in note_document.RIGHT_TO_LEFT:
            return _char_name(ch)
    return ''


def typed_text(raw, limit=TYPED_CHARS) -> str:
    """A sentence the doctor typed, as it is stored, shown and signed: canonical_text, white space runs made one space,
    ends stripped; OpRefused when empty, too long, unstorable or unprintable (N11), so CRLF or NFD typed in a box never
    changes the signed bytes and no box stores what the note cannot print."""
    if not isinstance(raw, str):
        raise OpRefused('shape')
    if UNSTORABLE.search(raw):
        raise OpRefused('unstorable')
    text = ' '.join(canonical_text(raw).split())
    if not text:
        raise OpRefused('text')
    if len(text) > limit:
        raise OpRefused('too_long')
    name = unprintable(text)
    if name:
        raise OpRefused('unprintable', name=name)
    if physician_pdf.blank(text):  # lane R's build refuses a printed string with no ink: never stored, never signed
        raise OpRefused('text')
    return text


def _fold(text: str) -> str:
    return unicodedata.normalize('NFC', text).casefold()


def name_to_print_problem(name, username='') -> str:
    """'' when ``name`` (a PrintName row's stored form) may print as the signer (V1-D-3), else a fixed code: unset;
    not stored normalised (NFC, white space runs one space, ends stripped, as the console's _field stores a name); over
    120 characters; a character no one can see or type (studio.console.hidden_in); no letter or digit; unprintable (N11);
    no ink when printed (studio.physician_pdf.blank); or the account's username, case-folded. Lane A's print-name route
    and start route may import this rule rather than keep a second copy."""
    if not isinstance(name, str) or not name:
        return 'unset'
    if name != ' '.join(unicodedata.normalize('NFC', name).split()):
        return 'not_normalised'
    if len(name) > NAME_CHARS:
        return 'too_long'
    from studio.console import hidden_in  # the console's own rule, imported when used (it loads the console module)
    if hidden_in(name):
        return 'hidden'
    if not any(ch.isalnum() for ch in name):
        return 'no_letter_or_digit'
    if unprintable(name):
        return 'unprintable'
    if physician_pdf.blank(name):
        return 'no_ink'
    if isinstance(username, str) and username.strip() and _fold(name) == _fold(username.strip()):
        return 'username'
    return ''


def date_text(iso: str) -> str:
    """'14 Jan 2027' for '2027-01-14' (the print zone's date style, V1-D-3; a typed date has no zone)."""
    day = date.fromisoformat(iso)
    return f'{day.day} {MONTHS[day.month - 1]} {day.year}'


def field_value(name, raw) -> str:
    """A typed field as an [Edit] stores it (V1-D-19), or OpRefused('field'): a date as YYYY-MM-DD; insurance one of
    CPT Studio's values; text canonical with white space runs one space, printable, at most 200 characters, the patient's
    name not empty."""
    if name in DATE_FIELDS:
        # SG-4 of the review repair's own attack: the refusal names the one form a date takes (nothing on the page said
        # it), and spaces typed around the date are not part of it
        day = raw.strip() if isinstance(raw, str) else raw
        if not isinstance(day, str) or not _ISO_DATE.fullmatch(day):
            raise OpRefused('field', sentence='date')
        try:
            return date.fromisoformat(day).isoformat()
        except ValueError:
            raise OpRefused('field', sentence='date') from None
    if name == 'insurance':
        from studio.jobs import INSURANCE
        if raw not in INSURANCE:
            raise OpRefused('field')
        return raw
    if not isinstance(raw, str) or UNSTORABLE.search(raw):
        raise OpRefused('field')
    text = ' '.join(canonical_text(raw).split())
    if len(text) > FIELD_CHARS or (name in REQUIRED_FIELDS and not text) or (text and unprintable(text)):
        raise OpRefused('field')
    return text


def field_problem(name, value) -> str:
    """'' when the typed field ``value`` can print (and reach the hand-off), else a fixed code."""
    if name in DATE_FIELDS:
        if not isinstance(value, str) or not _ISO_DATE.fullmatch(value):
            return 'date'
        try:
            date.fromisoformat(value)
        except ValueError:
            return 'date'
        return ''
    if name == 'insurance':
        from studio.jobs import INSURANCE
        return '' if value in INSURANCE else 'insurance'
    if not isinstance(value, str) or UNSTORABLE.search(value):
        return 'text'
    if name in REQUIRED_FIELDS and not value.strip():
        return 'empty'
    if len(value) > FIELD_CHARS:
        return 'too_long'
    # the files print it by lane R's rule (white space at an end, no ink, ... refused there), and the start route
    # stores a typed value as typed: so what build would refuse at Sign is a must-act here, which [Edit] resolves
    if value and (unprintable(value) or note_document.printable_problem(value) is not None):
        return 'unprintable'
    return ''


# --- the writer's fit judgment (V1-D-21) ------------------------------------------------------------------------------

def better_template(template_fit, template_id) -> str:
    """The other template the writer's ``template_fit`` names as the better one for the template ``template_id``: ''
    when it names none, or names that template itself."""
    named = template_fit['better_template']
    return named if named != template_id else ''


def misfit(template_fit, template_id) -> bool:
    """Whether the writer's ``template_fit`` finds the dictation a misfit for the template ``template_id``: it says it
    does not fit, or it names another template as the better one. The one reading of a misfit - the review's fit item
    (Evaluation._open_items) and lane T's stage, which never writes an empty misfit again by itself (D700, round 1 of
    its refutation: the fit item puts the choice of note type to the doctor)."""
    return bool(better_template(template_fit, template_id)) or not template_fit['fits']


# --- the writer's own words, as the doctor reads them -----------------------------------------------------------------

def missing_shown(slot) -> str:
    """What the writer says a fact's one answer lacks (its `missing`) as the review shows it - the facts list and the
    flag's detail - or '' for a slot with no one answer. The model-words item (the owner's rule of 2026-12-19, the
    lead's D1148 and D1160 point 4: no customer learns which AI vendor or model CPT Studio uses): the writer's own
    sentence, never the doctor's words and never printed in his note, so it passes the one filter of what a model writes
    (studio.customer.shown), which replaces a vendor or model name with "the system" and changes nothing else. Read at
    its use, as studio.bulk reads it: studio.customer loads the app's models, and this module stays pure."""
    if len(slot['answers']) != 1:
        return ''
    from studio.customer import shown  # noqa: PLC0415 - at its use (above)

    return shown(slot['answers'][0]['missing'])


def quoted_shown(words) -> str:
    """The words a source of a labelled answer QUOTED when its labels fail (_readings' 'both' and 'no_labels'), as a
    card shows them - a fact's flag, a set-aside entry's card, the words a correction kept instead, and a sentence's or
    a cell's card (SENTENCE_MARKS['labels']). The model-words repair (the lead's D1171 L3, the owner's rule D1148):
    those words are the writer's claim of his dictation, which no check verified, and nothing he answers on any card
    prints them, so they pass the one filter of what a model writes (studio.customer.shown), as missing_shown's do. A
    sentence's Keep prints the writer's TEXT (sentence.writer_text), never these words (the lead's D1212, LEAK-1).
    Never filtered: his own words - the dictated words its labels point at, the quoted words of a 'same_' kind
    (loose_surface) - and what prints: the writer's text, which a sentence's card shows as its detail ("The writer
    wrote: ...") and its Keep prints (N1), and the note he signs. Read at its use, as missing_shown reads it."""
    from studio.customer import shown  # noqa: PLC0415 - at its use (missing_shown)

    return shown(words)


# --- the template and the transcript ----------------------------------------------------------------------------------

def _fact_answers(value):
    """A question's one-click answers as lane T's record names them: None when it names none (a @1 or @2 record), else
    a tuple of ANSWER_NOT_DONE and ANSWER_NOT_APPLICABLE; anything else is Unreadable('template')."""
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or any(answer not in (ANSWER_NOT_DONE, ANSWER_NOT_APPLICABLE)
                                                    for answer in value):
        raise Unreadable('template')
    return tuple(value)


class TemplateView:
    """What the checks read of lane T's template record (a mapping or an object): id, version, title, print_title;
    the clinician line's label (`clinician_label`: lane T's record gives "Endoscopist" for gastroenterology's @1 templates
    and the template's own label for a @2 one, D562; a record without one is read as ENDOSCOPIST); whether it is coded
    (`goes_to_coding`: only a false value, a letter's, is not); sections (key, title, required, shape - one of SHAPES,
    never another read as paragraphs - and `columns`: a table's ((key, title), ...) in order, none for any other
    section, as _columns reads them) in print order;
    facts (key, scope, section, label, ask, applies, and `answers`: lane T's @3 record names the one-click answers each
    question takes - FID2R-1 and FID2R-2 of round 2 - while a @1 or @2 record names none, read as None: both on a
    labelled question, as before); and V1-D-26's fixed line and its choice's words - lane T's
    `sedation_elsewhere` {fact, choice, line} when its fact is the sedation time (a @2 template without that question
    holds none), or the flat `sedation_elsewhere_line` / `sedation_elsewhere_choice` (the choice defaulting to the line).
    Anything missing or duplicated is Unreadable('template')."""

    def __init__(self, record):
        if record is None:
            raise Unreadable('template')
        self.id = field(record, 'id')
        self.version = field(record, 'version')
        self.title = field(record, 'title') or ''
        self.print_title = field(record, 'print_title') or self.title
        if not isinstance(self.id, str) or not self.id or not isinstance(self.print_title, str):
            raise Unreadable('template')
        label = field(record, 'clinician_label')
        self.clinician_label = label if isinstance(label, str) and label else ENDOSCOPIST
        self.goes_to_coding = field(record, 'goes_to_coding') is not False
        self.sections, self.section = [], {}
        for entry in field(record, 'sections') or ():
            key = field(entry, 'key')
            if not isinstance(key, str) or not key or key in self.section:
                raise Unreadable('template')
            shape = field(entry, 'shape')
            if shape not in SHAPES:  # a shape these checks do not hold is unreadable, never read as paragraphs
                raise Unreadable('template')
            section = {'key': key, 'title': field(entry, 'title') or '', 'required': bool(field(entry, 'required')),
                       'shape': shape, 'columns': _columns(entry, shape)}
            if not isinstance(section['title'], str):
                raise Unreadable('template')
            self.sections.append(section)
            self.section[key] = section
        if not self.sections:
            raise Unreadable('template')
        self.section_keys = [section['key'] for section in self.sections]
        self.facts, self.fact = [], {}
        for entry in field(record, 'facts') or ():
            key = field(entry, 'key')
            if not isinstance(key, str) or not key or key in self.fact:
                raise Unreadable('template')
            fact = {'key': key, 'scope': field(entry, 'scope') or 'note', 'section': field(entry, 'section'),
                    'label': field(entry, 'label') or '', 'ask': field(entry, 'ask') or '',
                    'applies': field(entry, 'applies') or '', 'answers': _fact_answers(field(entry, 'answers'))}
            self.facts.append(fact)
            self.fact[key] = fact
        line = field(record, 'sedation_elsewhere_line') or ''
        choice = field(record, 'sedation_elsewhere_choice') or ''
        elsewhere = field(record, 'sedation_elsewhere')
        if not line and elsewhere is not None and field(elsewhere, 'fact') == SEDATION_TIME:
            # lane T's record holds V1-D-26's data as one value, {fact, choice, line} (library.SedationElsewhere, the
            # template's "sedation_elsewhere"): read it there, and only for the one fact V1-D-26 names
            line, choice = field(elsewhere, 'line') or '', field(elsewhere, 'choice') or ''
        self.sedation_line = line if isinstance(line, str) else ''
        self.sedation_choice = choice if isinstance(choice, str) and choice else self.sedation_line


def _columns(entry, shape) -> tuple:
    """A section's table columns as lane T's record names them, ((key, title), ...) in order, the keys
    schema.column_keys's: a table's at least one, each key a non-empty string no other column has, each title a string;
    none for a section that is no table (a @1-@3 record names none). Anything else is Unreadable('template')."""
    columns = tuple(zip(column_keys(entry), (field(column, 'title') for column in field(entry, 'table_columns') or ())))
    if (shape == TABLE) != bool(columns) or any(not isinstance(key, str) or not key or not isinstance(title, str)
                                                for key, title in columns) \
            or len({key for key, _ in columns}) != len(columns):
        raise Unreadable('template')
    return columns


@dataclass(frozen=True)
class Word:
    position: int
    segment: int
    text: str
    key: str


class _Outside:
    """D805: the mark of a table cell's source whose words ARE said (it is no N2) but that claimed nothing - not inside
    its row's window, or its row not in the chain of anchors (see the module): it holds no position, prints nothing, and
    breaks its row until he answers. One instance, OUTSIDE."""
    __slots__ = ()

    def __contains__(self, position) -> bool:
        return False

    def __repr__(self) -> str:
        return 'OUTSIDE'


OUTSIDE = _Outside()


class Transcript:
    """The confirmed transcript's segments@1, read from TranscriptVersion.segments: a list of rows, each with `label`
    ("S1"...) and `text` (no line break); anything else is Unreadable('transcript')."""

    def __init__(self, segments):
        self.labels, self.segment_words, self.words, self._index = [], [], [], {}
        for number, (label, text) in enumerate(segments):
            folded = label.strip().casefold()
            if not folded or folded in self._index:
                raise Unreadable('transcript')
            self._index[folded] = number
            self.labels.append(label.strip())
            words = []
            for token in text.split():
                word = Word(position=len(self.words), segment=number, text=token, key=word_key(token))
                self.words.append(word)
                words.append(word)
            self.segment_words.append(words)

    @classmethod
    def read(cls, rows):
        if not isinstance(rows, list) or not rows:
            raise Unreadable('transcript')
        pairs = []
        for row in rows:
            if not isinstance(row, Mapping):
                raise Unreadable('transcript')
            label, text = row.get('label'), row.get('text')
            if not isinstance(label, str) or not isinstance(text, str) or '\n' in text or '\r' in text:
                raise Unreadable('transcript')
            pairs.append((label, text))
        return cls(pairs)

    def segment_of(self, label):
        return self._index.get(label.strip().casefold()) if isinstance(label, str) else None


def occurrences(transcript: Transcript, source) -> list:
    """Every run of positions where ``source`` is located, in order (see the module)."""
    number = transcript.segment_of(source.get('segment'))
    if number is None:
        return []
    words = transcript.segment_words[number]
    wanted = source.get('words')
    if not isinstance(wanted, str):
        return []
    if not wanted.strip():
        return [tuple(word.position for word in words)] if words else []
    keys = [word_key(token) for token in wanted.split()]
    size = len(keys)
    return [tuple(words[start + offset].position for offset in range(size))
            for start in range(len(words) - size + 1)
            if all(words[start + offset].key == keys[offset] for offset in range(size))]


def occurrences_by_surface(transcript: Transcript, source) -> list:
    """Lane B's B6l (the lead's D893 P1; D843 (A) (2)): every run of positions where ``source`` is located by its words'
    SURFACE - loose_surface word by word: case and trailing sentence marks aside, every other mark kept (a leading decimal
    mark, %, a sign, #, a foot or an inch mark), so a cited '.5' is never a '5' - in order; a source naming no words is
    its own segment's whole run, as `occurrences`. A table note whose rows are checked by eye locates by it
    (Evaluation._occurrences): what pins, prints and is asked there is decided by the exact-enough words, never by
    word_key; every other note locates by `occurrences`, as it always did."""
    number = transcript.segment_of(source.get('segment'))
    if number is None:
        return []
    words = transcript.segment_words[number]
    wanted = source.get('words')
    if not isinstance(wanted, str):
        return []
    if not wanted.strip():
        return [tuple(word.position for word in words)] if words else []
    surfaces = [loose_surface(token) for token in wanted.split()]
    size = len(surfaces)
    return [tuple(words[start + offset].position for offset in range(size))
            for start in range(len(words) - size + 1)
            if all(loose_surface(words[start + offset].text) == surfaces[offset] for offset in range(size))]


def said_anywhere(transcript: Transcript, source) -> list:
    """D805: every run of ``source``'s word keys in the whole transcript - the segment it names first, then every other
    segment's, each in transcript order - as the anchored row rule locates a table's cells and anchors by position (a
    cell, or an anchor, belongs where its row was said, whatever segment the writer named); a source naming no words is
    its own segment's whole run, as `occurrences`."""
    named = occurrences(transcript, source)
    wanted = source.get('words')
    if not isinstance(wanted, str) or not wanted.strip():
        return named
    keys = [word_key(token) for token in wanted.split()]
    size = len(keys)
    others = [tuple(words[start + offset].position for offset in range(size))
              for words in transcript.segment_words for start in range(len(words) - size + 1)
              if all(words[start + offset].key == keys[offset] for offset in range(size))]
    return named + [run for run in others if run not in named]


# lane B's B6o (the lead's D906 (3)): the kinds of a labelled answer's sources the counts row counts (label_counts)
LABEL_KINDS = ('cells', 'sentences', 'set_aside', 'kept_copies', 'facts')


def label_counts(answer, segments) -> dict:
    """Lane B's B6o (the lead's D906 (3), the owner's Fable answer D905): of a stored labelled table ``answer`` for
    ``segments``, {kind: how many sources, kind_failed: how many of them have tags that are not VALID} for each of
    LABEL_KINDS - a cell's sources, a section's sentence's, each set-aside entry, each kept copy, each fact's - judged by
    the claim's own rule (Evaluation._tagged_run against the labels of the segments' own document). Counts only."""
    shell = Evaluation()
    shell.transcript = Transcript.read(segments)
    labels = shell._label_table()
    counts = {}
    for kind in LABEL_KINDS:
        counts[kind], counts[f'{kind}_failed'] = 0, 0

    def count(kind, source):
        counts[kind] += 1
        if shell._tagged_run(source, labels) is None:
            counts[f'{kind}_failed'] += 1
    for section in answer['sections']:
        for item in section['items']:
            for sentence in item['sentences']:
                for source in sentence['sources']:
                    count('cells' if sentence.get('column') else 'sentences', source)
    for entry in answer['set_aside']:
        count('set_aside', entry)
        for source in entry['kept_as']:
            count('kept_copies', source)
    for fact in answer['facts']:
        for source in fact['sources']:
            count('facts', source)
    return counts


def _ranked(found: list, ranks) -> tuple | None:
    """The first occurrence meeting the first rank any occurrence meets; else the first occurrence; None if none."""
    for rank in ranks:
        for occurrence in found:
            if rank(occurrence):
                return occurrence
    return found[0] if found else None


# --- the working note -------------------------------------------------------------------------------------------------

@dataclass
class Sentence:
    id: str
    kind: str
    writer_text: str = ''
    text: str = ''
    raw_sources: list = dc_field(default_factory=list)
    sources: list = dc_field(default_factory=list)      # each located run of positions, or None (N2)
    positions: set = dc_field(default_factory=set)      # what it prints, as located dictated words
    kept: set = dc_field(default_factory=set)           # of those, the words "kept by you"
    origin: str = 'writer'                              # writer, typed (an edit or keep-as-own), answer, gap
    column: str = NOT_A_CELL                            # a table's cell: its column's key (note-answer@2)
    value_run: tuple | None = None                      # D958: the writer's (first, last) labels of its finding
    merged: bool = False                                # D792 (2): the cells of one column merged into this one


@dataclass
class Item:
    id: str
    section: str
    sentences: list
    origin: str = 'writer'                              # writer, answer (a fact's own item), gap
    row: bool = False                                   # a table's row, its sentences its cells (note-answer@2)
    opener_run: tuple | None = None                     # D958: the writer's (first, last) labels of its opener


@dataclass
class Entry:
    """One decidable entry of the list: a writer's set-aside entry or a run of unclaimed words (N6), keyed by its
    positions [start, end); its `listed` positions (not printed, owned by it) and `used` ones (printed: N6's "used and
    set aside") are filled per state."""
    key: tuple
    kind: str
    reason: str
    positions: tuple
    writer_id: str = ''
    raw_kept_as: list = dc_field(default_factory=list)
    used_entry: bool = False     # the part of a set-aside entry a sentence also claimed: N6's "used and set aside"
    kept_as: tuple | None = None
    listed: list = dc_field(default_factory=list)
    used: list = dc_field(default_factory=list)
    offers: list = dc_field(default_factory=list)
    decision: tuple | None = None

    @property
    def id(self):
        return f'{self.key[0]}:{self.key[1]}'


def _his_act(act) -> bool:
    """The lead's D838 (C): whether a replayed act is the doctor's - every decision, and every edit but the dictation
    loop's own records (a line check's result, a labels record), which validate_op never takes from him."""
    return act[0] == 'decision' or not (isinstance(act[2], Mapping)
                                        and act[2].get('op') in (LINE_CHECK, LABELS, TABLE_CHECK))


def _claim_of(act):
    """The lead's D838 (C): the claim rule an act recorded - its op's `claim`, or its data's for a decision - or None."""
    held = act[2] if act[0] == 'edit' else act[5]
    return held.get('claim') if isinstance(held, Mapping) else None


def _claimed(act) -> bool:
    """The lead's D862 (R): whether an act is stored under CLAIMED - a NoteEdit's op, or a NoteDecision's choice."""
    if act[0] == 'edit':
        return isinstance(act[2], Mapping) and act[2].get('op') == CLAIMED
    return act[4] == CLAIMED


def _rule_act(act) -> bool:
    """The lead's D862 (R): whether an act of his tells which claim a note without a table is read under (_claim) -
    every act of his but a typed field's [Edit] (FIELD_EDIT), which means the same under either claim."""
    return _his_act(act) and not (act[0] == 'edit' and isinstance(act[2], Mapping) and act[2].get('op') == FIELD_EDIT)


def _unclaimed(op):
    """The lead's D862 (R): the edit a NoteEdit stored under CLAIMED wraps ({op: CLAIMED, claim: NOTE_CLAIM, act: the
    edit}); Unreadable('replay') for any other shape - a typed field's [Edit], the dictation loop's records and CLAIMED
    itself are never wrapped, and the wrapped edit names no rule of its own."""
    act = op.get('act')
    if set(op) != {'op', 'claim', 'act'} or op.get('claim') != NOTE_CLAIM or not isinstance(act, Mapping) \
            or act.get('op') in (CLAIMED, FIELD_EDIT, LINE_CHECK, LABELS, TABLE_CHECK) or 'claim' in act:
        raise Unreadable('replay')
    return act


def _act_order(act):
    if act[0] == 'edit':
        return (act[1], 0, act[1])
    data = act[5] if isinstance(act[5], Mapping) else {}
    after = data.get('after_edit', 0)
    return (after if type(after) is int else 0, 1, act[1])


class Evaluation:
    """One draft checked (see evaluate). After building: `readable` and `reason`; the note (`sections`); `printed`
    {position: [sentence ids]}; `entries` (decidable) and `list_entries` (every entry with listed words, in transcript
    order); `holds` {sentence id: [entry ids]}; `open` (every must-act item, flag and gap, N16's list); `composition`,
    `text` and `sha256` (N12's text: the identity lines, the header lines, the body)."""

    def __init__(self):
        self.readable, self.reason = True, ''
        self.template = self.transcript = None
        self.sections = {}
        self.entries, self.entry_by_key, self.list_entries = [], {}, []
        self.removed, self.decisions = {}, {}
        self.doctor_answers, self.gap_answers = {}, {}
        self.printed, self.holds, self.open = {}, {}, []
        self.taken = set()  # D796 (2): the positions an edit took out of a sentence (_derive)
        self.composition, self.text, self.sha256, self.shown_lines = None, '', '', []
        self.typed, self.name_to_print, self.username, self.practice_name = {}, '', '', ''
        self.other_templates, self.writer_facts, self.slots, self.fit = {}, [], [], {}
        self.last_edit = 0
        # D609: the line checks' results in the order appended, his Keep the line acts, whether a check is out now;
        # the fixed lines the note holds ({id, text, section}), the note's text without them (its sha256), the state
        self.line_checks, self.kept_lines, self.checking = [], {}, False
        self.fixed_lines, self.fixed_line_of, self.line_context, self.line_check = [], {}, '', {}
        self.row_number = {}  # each printed row's place in its table, by its item's id (_where: "row 2")
        self.table_rows = []  # BP-10: each printed table row ({id: its item's, text: its one line, section}), as checked
        self.kept_rows = {}  # BP-10: his Keep the row acts, by (row, its exact text, the check whose finding he kept)
        # D805, the anchored row rule: set by the claim - each chained row's window [its anchor's first word, the cut)
        # and its part [its anchor, the next anchor), where a row outside the chain was said, the positions that cut a
        # window, each word's claiming sentences in the draft, each row's cells as the writer gave them; by the acts -
        # his Keep the row of a row, (the row line it printed, the positions it printed); and by _derive - each row the
        # rule breaks now (_stretches)
        self.windows, self.territories, self.loose, self.cut = {}, {}, {}, frozenset()
        self.out_of_order = frozenset()  # D818 (B): the rows outside the chain whose name was found
        self.claimed_ids, self.row_cells, self.kept_stretches, self.stretches = {}, {}, {}, {}
        # the lead's D811: set by the claim - the parts whose left-out words are one row item each ({part id: {row,
        # section, positions}}, in the note's order), each position's part, each chained row's anchor end; by the acts -
        # his Keep the row as printed of a part - since the lead's D818 (A) (its act id, the row line, the words the item
        # asked, the words it carried as marked, the marks it showed by their content); by _derive - where each
        # left-out position belongs (`owner`), the words a marked item carries (`traced`), the entries a part's item
        # answers (`absorbed`: entry key -> part), each part's item now (`part_states`), and the reads
        self.parts, self.part_of, self.anchor_end, self.kept_parts = {}, {}, {}, {}
        self.owner, self.traced, self.absorbed, self.part_states = {}, {}, {}, {}
        self.removed_row = {}  # D811 (2): the table row each removal of his concerned ('' a sentence that is no cell)
        self.starts_read, self.starts_unread, self.content_judged = None, False, []
        # the lead's D828 (B6b): the labelling read of a table note's dictation (dictation.note.labels) - `label_mode`
        # None for a draft with no labels record (written before B6b: grouped by position, as it was), LABELLED when its
        # read is valid (`cover`: every position's (class, segment number)), UNLABELLED when it was not made or not
        # valid (every left-out word asked one run at a time, every table row not checked); `label_records` each labels
        # record replayed
        self.label_mode, self.label_kind, self.cover, self.label_records = None, '', {}, []
        # D828 (2), (3): set by the claim - each word's sentences in the draft (`draft_printed`), each row's anchor in
        # the draft; by the acts - the words his put backs printed (`placed`), the words each act of his decided
        # (`edit_decides`), his answers by the content they answered (`answers`: key -> act); by _derive - the
        # questions and the runs
        self.draft_printed, self.draft_anchor, self.placed, self.edit_decides, self.answers = {}, {}, set(), {}, {}
        # R5-ACTS-1, R5-READS-4: every content mark a Keep of his showed - by part (a draft grouped by position), and in
        # all (a labelled one): a judgement is drawn whenever its content stands, unless a Keep already showed it
        self.kept_marks, self.answer_marks = {}, set()
        self.questions, self.runs, self.label_rows, self.split_of = [], [], [], {}
        # the lead's D833 (B): a table note whose rows the doctor checks by eye - AUTOMATIC_ROW_CHECK off (build)
        self.by_eye = False
        # the lead's D859 (N) (lane B's B6g): set by the claim of a note WITHOUT a table - whether the writer's set-aside
        # entries said more than once, choosing first, change it from release 4.2's (`claims_differ`), and the rule his
        # acts on this draft record (`note_rule`: NOTE_CLAIM, or None - release 4.2's, which records none); `_marks` the
        # rules his acts recorded, read before the claim (the lead's D862 (R): `_unwrapped_rule`, an act of his naming
        # NOTE_CLAIM in a shape this release never stores)
        self.claims_differ, self.note_rule, self._marks, self._his_acts = False, None, set(), False
        self._unwrapped_rule = False
        # lane B's B6k (the owner's D889): the table check of a table note checked by eye - its latest record (`table_check`,
        # by its act's id `table_check_edit`), whether it stands before every act of his (`table_check_first`: only then do
        # its pins apply - every act he made is replayed under the claim he made it under), where its job stands
        # (`table_check_job`: 'checking' while it is queued or running, 'ended', or None - no check of this draft: written
        # before B6k), his Keep the row of its items by (row, record), the cells it pinned ({sentence id: positions}) and
        # how many of its records change nothing the page draws (`silent_checks`: compose.load's revision)
        self.table_check, self.table_check_edit, self.table_check_first, self.table_check_job = None, 0, False, None
        self.kept_check_rows, self.repinned, self.silent_checks = {}, {}, 0
        # lane B's B6m (the lead's D896 Q1, round 14's R14-WORDS-1): the acts of his that NAME a table check's dispute,
        # each by its own kind and address - his Edit, Delete or Type it of a cell ({sentence id: the act's id}) and his
        # Delete of a row ({row id: the act's id}); nothing else answers a dispute (_table_check_items)
        self.named_cells, self.deleted_rows = {}, {}
        # lane B's B6o (the lead's D906 (1)): a LABELLED table answer (note-answer@3) read while its rows are checked by
        # eye - its sources pin by their valid tags alone, never by surface or by rank (build); and the label table of the
        # draft's document, made once (_label_table)
        self.labelled = False
        self._labels = None
        # lane B's B6p (the lead's D912 P1): set by the claim - the writer's set-aside entries of a labelled answer whose
        # labels fail, in the answer's order (each asked: ASIDE); by the acts - his KEEP_ASIDE of each (entry id: act id)
        self.aside_failed, self.kept_asides = [], {}
        # release 4.5 (the lead's D958): whether every cell prints plain (unmark: compose.load's page-cap fallback), how
        # many cells print a bold run now (_compose), and whether the latest table check record was counted silent by
        # its content (_read_table_check) - it is not when it makes a value cell bold (build)
        self.marks_off, self.strong_count, self._latest_silent = False, 0, False

    # --- lookups
    def find_sentence(self, sentence_id):
        for key in self.template.section_keys:
            for item in self.sections[key]:
                for index, sentence in enumerate(item.sentences):
                    if sentence.id == sentence_id:
                        return item, index, sentence
        return None

    def find_item(self, item_id):
        for key in self.template.section_keys:
            for index, item in enumerate(self.sections[key]):
                if item.id == item_id:
                    return key, index, item
        return None

    def dictated(self):
        for key in self.template.section_keys:
            for item in self.sections[key]:
                for sentence in item.sentences:
                    if sentence.kind == DICTATED:
                        yield sentence

    def printed_map(self) -> dict:
        printed = defaultdict(list)
        for sentence in self.dictated():
            for position in sentence.positions:
                printed[position].append(sentence.id)
        return dict(printed)

    def sentence_text(self, sentence) -> str:
        if sentence.kind == TYPED:
            return sentence.text
        words = (self.transcript.words[p].text for p in sorted(sentence.positions))
        return print_cell(words) if sentence.column else print_words(words)  # a cell by BP-4, a sentence by N3

    def words_of(self, positions) -> str:
        return ' '.join(self.transcript.words[p].text for p in sorted(positions))

    def valid_link(self, entry) -> bool:
        return (entry.reason in CORRECTIONS and entry.kept_as is not None
                and all(position in self.printed for position in entry.kept_as))

    # --- building
    def build(self, template, answer, segments, acts, typed, name_to_print, username, other_templates, practice_name,
              checking=False, labels=None, table_check=None):
        self.checking = bool(checking)
        self.table_check_job = table_check if table_check in ('checking', 'ended') else None
        self.template = TemplateView(template)
        # D833 (B): the one gate, read once for the whole of this evaluation - a table note's rows checked by eye
        self.by_eye = not AUTOMATIC_ROW_CHECK and any(section['shape'] == TABLE for section in self.template.sections)
        self.transcript = Transcript.read(segments)
        self.answer = _stored_answer(answer, self.template)
        self.labelled = self.by_eye and labelled_answer(self.answer)  # lane B's B6o (D906 (1))
        self._read_labels(labels)
        self.typed = {name: (typed or {}).get(name, '') if isinstance(typed, Mapping) else '' for name in FIELDS}
        self.name_to_print = name_to_print or ''
        self.username = username or ''
        self.practice_name = practice_name
        self.other_templates = {key: value for key, value in (other_templates or {}).items()
                                if key != self.template.id}
        self._build_note()
        acts = list(acts)
        # D859 (N): the claim rules his acts recorded - a note without a table is claimed under the rule its acts were
        # made under (_claim); the lead's D862 (R): of every act of his but a typed field's [Edit], which means the same
        # under either claim; and an act of his naming NOTE_CLAIM not stored under CLAIMED is no act this release stores
        self._marks = {_claim_of(act) for act in acts if _rule_act(act)}
        self._his_acts = any(_rule_act(act) for act in acts)
        self._unwrapped_rule = any(_claim_of(act) == NOTE_CLAIM and not _claimed(act) for act in acts if _his_act(act))
        self._read_table_check(acts)
        self._claim()
        self._one_cell_a_column()
        self._locate_links_and_facts()
        if self._latest_silent and self._value_strong(self.printed_map()):
            # D958 (D800 (2)): the latest table check record makes a value cell bold - what the page draws changes - so
            # it is no silent record; read on the draft as it stood when the record came, before any act of his, so an
            # act never moves the revision back
            self.silent_checks -= 1
        if self.label_mode is not None:  # D828: what the draft printed, and each row's anchor, before any act of his
            self.draft_printed = self.printed_map()
            for key in self.template.section_keys:
                for item in self.sections[key]:
                    if item.row:
                        first = self.template.section[key]['columns'][0][0]
                        self.draft_anchor[item.id] = frozenset().union(*(
                            sentence.positions for sentence in item.sentences if sentence.column == first))
        if any(section['shape'] == TABLE for section in self.template.sections):
            # the lead's D838 (C): a table draft is read only under the claim rule its acts were made under
            rule = TABLE_CLAIM if self.by_eye else None
            if any(_claim_of(act) != rule for act in acts if _his_act(act)):
                raise Unreadable('replay')
        self.last_edit = max([act[1] for act in acts if act[0] == 'edit'], default=0)
        for act in sorted(acts, key=_act_order):
            if act[0] == 'edit':
                self._apply_edit(act[1], act[2])
            elif act[0] == 'decision':
                self._apply_decision(act[1], (act[2], act[3]), act[4], act[5])
            else:
                raise Unreadable('replay')
        self._derive()

    def _read_labels(self, labels):
        """D828 (1): what the evaluation is given of the draft's labels (dictation.note.labels.for_evaluation): None -
        no labels record, the grouping by position as before; (READ, ranges) - the valid read's good ranges, made the
        cover of every position; (NOT_READ, kind) - no valid read. A note without a table is never given labels, nor -
        the lead's D833 (B) - a table note whose rows are checked by eye: a labels record reads as none."""
        if self.by_eye or labels is None or not any(section['shape'] == TABLE for section in self.template.sections):
            return
        state, value = labels
        if state == LABELS_READ:
            from .labels import cover_of
            self.label_mode = LABELLED
            self.cover = cover_of(value, len(self.transcript.words))
        else:
            self.label_mode, self.label_kind = UNLABELLED, str(value or '')

    def _build_note(self):
        tabled = table_answer(self.answer)  # rows and cells: a table template's answer only (note-answer@2 or @3)
        by_key = {section['section']: section for section in self.answer['sections']}
        self.sections = {key: [] for key in self.template.section_keys}
        for key in self.template.section_keys:
            for item in (by_key.get(key) or {}).get('items', ()):
                self.sections[key].append(Item(id=item['id'], section=key, row=tabled and item['row'], sentences=[
                    Sentence(id=sentence['id'], kind=DICTATED, writer_text=sentence['text'],
                             raw_sources=list(sentence['sources']), sources=[None] * len(sentence['sources']),
                             column=sentence['column'] if tabled else NOT_A_CELL,
                             value_run=_stored_run(sentence.get('value_run')) if tabled else None)
                    for sentence in item['sentences']], opener_run=_stored_run(item.get('opener_run')) if tabled
                    else None))
        self.original_items = {key: [item.id for item in items] for key, items in self.sections.items()}

    def _claim(self):
        order = []
        for key in self.template.section_keys:
            for item in self.sections[key]:
                for sentence in item.sentences:
                    # D805: a table's cells claim by the anchored row rule, after all of these; D833 (B): while rows are
                    # checked by eye a cell claims here, as every sentence does - in the one order, where its source says
                    if sentence.column and not self.by_eye:
                        continue
                    for index, source in enumerate(sentence.raw_sources):
                        order.append(('s', sentence, index, source))
        for entry in self.answer['set_aside']:
            order.append(('a', entry, 0, {'segment': entry['segment'], 'words': entry['words'],
                                          **({TAGS: entry[TAGS]} if TAGS in entry else {})}))
        found_all = [self._occurrences(source) for (_, _, _, source) in order]  # B6l (D893 P1): by surface, by eye
        # the lead's D885 (1) (lane B's B6j): a labelled table answer's VALID tags pin their run first (_tagged_runs);
        # every other source - and every source of any other answer - claims as before: its only copy, said once
        tagged = self._tagged_runs([source for (_, _, _, source) in order])
        # lane B's B6k (the owner's D889): a cell the table check's referee gave the checker's copy of the SAME words pins
        # that copy (_repins) - the referee's answer applied exactly; nothing else here reads the check
        repinned = self._repins(order, found_all, tagged)
        # lane B's B6o (the lead's D906 (1), the owner's Fable answer D905; round 15's R15-WORDS-1, round 16's
        # R16-WORDS-1): in a labelled table answer read by eye a source - a cell's, a sentence's, a set-aside entry -
        # whose tags are NOT valid never claims words by its surface: NOT PINNED, asked by its card naming both readings
        # (_unpinned); B6m's other-row refusal, of the one shape of it whose copy another row's cell cites, is subsumed
        # and deleted. Every other answer's source - an untagged table draft's (note-answer@2), a note's without a table -
        # claims as before: its only copy, said once
        claims = defaultdict(list)
        chosen = [None] * len(order)
        for number, found in enumerate(found_all):
            run = repinned[number] if number in repinned else tagged[number] if tagged[number] is not None \
                else None if self.labelled else found[0] if len(found) == 1 else None
            if run is None and self.labelled and order[number][0] == 'a':
                # lane B's B6p (the lead's D912 P1, R17-WORDS-1): a set-aside entry whose labels fail claims nothing, and
                # is ASKED - never dropped (its reason and both readings: ASIDE)
                self.aside_failed.append(order[number][1])
            if run is not None:
                chosen[number] = run
                for position in run:
                    claims[position].append(order[number][0])

        def first_free(numbers, chosen, claims):
            """Release 4.2's second pass: each source of ``numbers`` with several copies claims its first occurrence
            none of whose words is claimed yet, else its first occurrence (a word claimed twice)."""
            for number in numbers:
                found = found_all[number]
                if len(found) == 1 or not found:
                    continue
                free = next((run for run in found if not any(claims.get(p) for p in run)), None)
                chosen[number] = free if free is not None else found[0]
                for position in chosen[number]:
                    claims[position].append(order[number][0])
        if self.by_eye:
            # the lead's D885 (2) (lane B's B6j, after round 12 and the owner's Fable answer D884): NO CODE CHOOSES AMONG
            # COPIES - a source's valid tags (a labelled answer's) or the one copy said in the segment it names claimed
            # above; any other source said more than once there is NOT PINNED and claims nothing (its sentence's N2 item says so: _not_pinned; a set-aside entry's words
            # are listed where they were said, as no entry's). B6e-B6i's copy rules are deleted, not repaired
            pass
        elif not any(section['shape'] == TABLE for section in self.template.sections):
            # the lead's D859 (N1) (lane B's B6g, after round 9's R9-WORDS-1, R9-IDEN-1, R9-VIEW-2, R9-GATE-1 - one class,
            # live since release 4.2): in a note WITHOUT a table too, the writer's set-aside entries said more than once
            # choose their copy FIRST (_claim_set_asides, as a table note's do since B6f), then the sentences take release
            # 4.2's first free copy - so a set-aside never takes a copy a sentence prints while another is free (release
            # 4.2's set-aside, claiming last, took the copy a finding printed and became 'used'). Release 4.2's claim is
            # made too: where the two differ the draft is read under the rule its acts were made under - an act of his
            # recorded under release 4.2's (no rule recorded) is replayed under release 4.2's claim exactly as it was
            # decided, and the acts he makes on it from then on record none, as release 4.2's; a draft with no such act
            # is read under NOTE_CLAIM (`note_rule`), and every act of his but a typed field's [Edit] records it, stored
            # under CLAIMED (validate_op; the lead's D862 (R): so release 4.2's and 4.3's replay refuses it); acts under
            # both make it unreadable ('replay'); where they do not differ, nothing is recorded, as in release 4.2. A
            # typed field's [Edit] means the same under either claim: it records none and decides no rule
            old_chosen, old_claims = list(chosen), defaultdict(list, {p: list(owners) for p, owners in claims.items()})
            first_free(range(len(order)), old_chosen, old_claims)
            self._claim_set_asides(order, found_all, chosen, claims,
                                   [number for number, each in enumerate(order) if each[0] == 'a'])
            first_free([number for number, each in enumerate(order) if each[0] == 's'], chosen, claims)
            self.claims_differ = chosen != old_chosen
            if self._marks - {None, NOTE_CLAIM} or self._unwrapped_rule:
                raise Unreadable('replay')  # a rule no note without a table is made under, or a shape never stored
            if self.claims_differ:
                if self._marks == {None, NOTE_CLAIM}:
                    raise Unreadable('replay')  # acts under both rules
                if self._his_acts and self._marks == {None}:  # made under release 4.2's claim: replayed under it
                    chosen[:], claims = old_chosen, old_claims
                else:
                    self.note_rule = NOTE_CLAIM
        else:  # the parked check on: release 4.2's order for every sentence that is no cell, the cells after it
            first_free(range(len(order)), chosen, claims)
        set_aside_runs = {}
        claimed_ids = defaultdict(set)  # D805 (d): the sentences claiming each word in the draft
        for number, (kind, owner, index, _) in enumerate(order):
            if kind == 's':
                owner.sources[index] = chosen[number]
                if chosen[number] is not None:
                    owner.positions.update(chosen[number])
                    for position in chosen[number]:
                        claimed_ids[position].add(owner.id)
            else:
                set_aside_runs[owner['id']] = chosen[number]
        if self.by_eye:  # D833 (B): no anchor, window or OUTSIDE - every cell claimed above, as a sentence
            self.claimed_ids = claimed_ids
        else:
            self._claim_rows(claims, claimed_ids)
        self.claims = {p: owners for p, owners in claims.items() if owners}
        self.claimed_by_sentence = {p for p, owners in self.claims.items() if 's' in owners}
        taken = set()  # entries are disjoint: a word two set-aside entries name belongs to the first
        for entry in self.answer['set_aside']:
            run = [p for p in (set_aside_runs[entry['id']] or ()) if p not in taken]
            if not run:
                continue  # names no word of the transcript, or only words an earlier entry holds
            taken.update(run)
            # the words no sentence prints are one entry (Put it back, Leave it out); the words a sentence also prints
            # are another (keep them where they print, or leave them out): one act never changes both, so a decision
            # on what the page shows as "not in the note" never takes a printed word out of its sentence
            for part, used in (([p for p in run if p not in self.claimed_by_sentence], False),
                               ([p for p in run if p in self.claimed_by_sentence], True)):
                if part:
                    made = Entry(key=(min(part), max(part) + 1), kind=SET_ASIDE, reason=entry['why'],
                                 positions=tuple(part), writer_id=entry['id'], raw_kept_as=list(entry['kept_as']),
                                 used_entry=used)
                    self.entries.append(made)
                    self.entry_by_key[made.key] = made
        for segment_words in self.transcript.segment_words:
            run = []
            for word in segment_words + [None]:
                if word is not None and word.position not in self.claims:
                    run.append(word.position)
                    continue
                if run:
                    made = Entry(key=(run[0], run[-1] + 1), kind=UNPLACED, reason=UNPLACED, positions=tuple(run))
                    self.entries.append(made)
                    self.entry_by_key[made.key] = made
                    run = []
        self._split_entries()

    def _read_table_check(self, acts):
        """Lane B's B6k (the owner's D889): the latest table check record of a table note checked by eye
        (_table_check_result: one not of its shape is passed over), whether it stands before every act of his - a
        decision made before it recorded an earlier last edit (after_edit) - and how many records change nothing the page
        draws (silent_checks, read by compose.load's revision: an act made on the drawing before such a record is made on
        the drawing as it still is). A note without a table, or one read with the parked check on, reads none."""
        if not (self.by_eye and any(section['shape'] == TABLE for section in self.template.sections)):
            return
        latest, size, records = None, len(self.transcript.words), []
        for act in acts:
            if act[0] == 'edit' and isinstance(act[2], Mapping) and act[2].get('op') == TABLE_CHECK:
                result = _table_check_result(act[2], size)
                if result is None:
                    continue
                records.append((act[1], result))
                if latest is None or act[1] > latest[0]:
                    latest = (act[1], result)
        if latest is None:
            return
        self.table_check_edit, self.table_check = latest

        def before(act):
            if act[0] == 'edit':
                return act[1] < latest[0]
            data = act[5] if isinstance(act[5], Mapping) else {}
            after = data.get('after_edit', 0)
            return (after if type(after) is int else 0) < latest[0]
        self.table_check_first = not any(_his_act(act) and before(act) for act in acts)
        # lane B's B6l (the lead's D893 P2): the latest record read after an act of his opens every printed row - it is
        # never silent; an earlier record (superseded) is counted by its own content, as before
        # D958: a superseded record whose `runs` could make a value cell bold is no silent record (fail-closed: its
        # bold when it was the latest is not read again); the latest's bold is read on the claimed draft (build)
        self.silent_checks = sum(1 for edit, result in records if self._silent_check(result)
                                 and (edit != latest[0] or self.table_check_first)
                                 and (edit == latest[0] or not self._record_could_bold(result)))
        self._latest_silent = self.table_check_first and self._silent_check(latest[1])

    def _same_words(self, dispute) -> bool:
        """Whether a dispute's two copies say the same words - its answer then changes no printed value, whichever copy
        pins, but a trailing sentence mark or a capital. Lane B's B6l (the lead's D893 P1, after round 13's R13-WORDS-1
        and R13-VIEW-1): word by word by loose_surface (D843: '.5' never equals '5', nor '5%', '-5', '#5', "5'" or '5"'
        a '5'), never word_key, which strips leading marks."""
        words = self.transcript.words
        return bool(dispute['heard']) and len(dispute['heard']) == len(dispute['printed']) \
            and [loose_surface(words[at].text) for at in dispute['heard']] \
            == [loose_surface(words[at].text) for at in dispute['printed']]

    def _silent_check(self, result) -> bool:
        """Whether a table check record changes nothing the page draws: checked, and each dispute the writer's copy, or
        the same words not given to the checker (no pin, no item)."""
        return result['state'] == TABLE_CHECKED and all(
            dispute['answer'] == WRITER_COPY or (self._same_words(dispute) and dispute['answer'] != CHECKER_COPY)
            for dispute in result['disputes'])

    # --- release 4.5's bold value marks and side emphasis (the lead's D958; the module's "Bold value marks")
    def _resolved(self, run):
        """The transcript positions (first, last) a stored mark's two labels name in this draft's document, or None:
        a label that is no label of it, or first after last."""
        if run is None:
            return None
        labels = self._label_table()
        first, last = labels.get(run[0]), labels.get(run[1])
        if first is None or last is None or first > last:
            return None
        return first, last

    def cell_strong(self, sentence, item, printed=None):
        """THE ONE PLACE THAT DECIDES BOLD (the lead's D958, release 4.5): (i, j) - the words of ``sentence``, a cell of
        the row ``item``, that print bold, by their places among the words it prints (print_cell: trimmed) - or None,
        and then the cell prints plain, as release 4.4 printed it. A missing or invalid mark is never an item: nothing
        here raises Unreadable or opens one. Bold only when ALL of these hold:
        - the answer is a labelled table answer read by eye (`labelled`), and no fallback turned bold off (unmark);
        - the cell is dictated, under a column, not merged from two cells of the writer's (_one_cell_a_column);
        - its mark - the writer's `value_run` for a value column, the row's `opener_run` for the first column - names
          two labels of this dictation, first not after last (_resolved);
        - every position from first to last is printed by this cell and by no other sentence (``printed``: the
          evaluation's printed map unless given) - so the mark is one unbroken run inside its own cell, and a word set
          aside inside it, taken out by an act, or used twice makes it plain;
        - a value column's only while a CHECKED table check record stands before every act of his
          (`table_check_first`), names no dispute of this cell, and its checker's run for this cell (the record's
          `runs`) is (first, last), the two compared with the same trim (D957; the Dictation refutation's
          refute:false-green: _same_run moves a run's last word back over the cell's trailing words the trim drops, so
          runs that differ only by a trailing lone ',' agree) - where the two readings differ the cell prints plain
          (fail-closed: plain while the check is out, was not made, or was read after an act - and every row is then a
          must-act item);
        - the first column's (the side emphasis) only when the run opens the cell, and is not the whole cell (the
          likeliest misuse: a row's own name marked); it has no checker reading;
        - at least one word of the run survives the trim (a lone mark word at its end is not drawn);
        - its words fit their column at some size in the faces they print in (note_pdf.word_sizes with the run), so a
          bold word never opens a too_wide item the plain cell would not."""
        if self.marks_off or not self.labelled or not item.row or sentence.kind != DICTATED or not sentence.column \
                or sentence.merged or not sentence.positions:
            return None
        columns = [column for column, _ in self.template.section[item.section]['columns']]
        opener = sentence.column == columns[0]
        resolved = self._resolved(item.opener_run if opener else sentence.value_run)
        if resolved is None:
            return None
        first, last = resolved
        printed = self.printed if printed is None else printed
        if any(position not in sentence.positions or printed.get(position) != [sentence.id]
               for position in range(first, last + 1)):
            return None
        ordered = sorted(sentence.positions)
        kept = trim_end(self.transcript.words[position].text for position in ordered)
        if opener:
            if first != ordered[0]:
                return None
        else:
            check = self.table_check
            if check is None or check['state'] != TABLE_CHECKED or not self.table_check_first \
                    or any(dispute['sentence'] == sentence.id for dispute in check['disputes']) \
                    or not _same_run(check['runs'].get(sentence.id), (first, last), ordered, len(kept)):
                return None
        i, j = ordered.index(first), ordered.index(last)
        if i >= len(kept):
            return None  # nothing of the run survives the trim
        j = min(j, len(kept) - 1)
        if opener and j >= len(kept) - 1:
            return None  # the whole cell is no opener
        width = note_pdf.cell_width(len(columns), columns.index(sentence.column))
        if note_pdf.word_sizes(' '.join(kept), width, (i, j)) is None:
            return None
        return i, j

    def _value_strong(self, printed) -> bool:
        """Whether a value cell (any cell but a row's first column's) prints a bold run with ``printed`` (D958): only a
        table check record can make one - the side emphasis needs none - so the latest record is silent only without
        one (build)."""
        for key in self.template.section_keys:
            first = (self.template.section[key]['columns'] or (('',),))[0][0]
            for item in self.sections[key]:
                if item.row and any(sentence.column != first and self.cell_strong(sentence, item, printed) is not None
                                    for sentence in item.sentences):
                    return True
        return False

    def _record_could_bold(self, result) -> bool:
        """Whether a table check record's `runs` name, for some cell, the run its writer's mark names (D958): such a
        record could make a value cell bold, so a superseded one is never counted silent (fail-closed). Read before the
        claim, when no cell holds its positions yet, so with a rule WIDER than cell_strong's trimmed comparison
        (_same_run): the same first word, and every word between the two last ones nothing but END_MARKS (the
        Dictation refutation's refute:false-green) - every pair cell_strong finds agreeing is such a pair."""
        runs = result.get('runs') or {}
        words = self.transcript.words
        return any(_could_agree(runs.get(sentence.id), self._resolved(sentence.value_run), words)
                   for key in self.template.section_keys for item in self.sections[key] if item.row
                   for sentence in item.sentences)

    def unmark(self):
        """Print every cell plain (D958): compose.load's page-cap fallback - a note over the PDF's page cap only because
        of its bold runs prints them plain, so a mark never opens an item. The composition, its lines and its digest are
        made again; what prints as text, the items and the acts change in nothing."""
        if self.readable and not self.marks_off:
            self.marks_off = True
            self._compose()

    def _repins(self, order, found_all, tagged) -> dict:
        """Lane B's B6k (the owner's D889): {order number: the checker's copy} for each cell the table check's referee
        gave the checker's copy of the SAME words (the referee's answer B: only the marks move) - only while its record
        stands before every act of his (each act is replayed under the claim he made it under), and only where the pin is
        the record's own: the cell its row's one sentence of its column with one source, printing exactly the copy the
        record names (`printed`, the writer's), the checker's copy one run of the same words in the segment that source
        names. Anything else pins nothing (its printed value is the same either way)."""
        check = self.table_check
        if not (check is not None and check['state'] == TABLE_CHECKED and self.table_check_first):
            return {}
        columns = defaultdict(int)
        for key in self.template.section_keys:
            for item in self.sections[key]:
                if item.row:
                    for sentence in item.sentences:
                        columns[(item.id, sentence.column)] += 1
        owner = {sentence.id: item.id for key in self.template.section_keys for item in self.sections[key]
                 for sentence in item.sentences}
        out = {}
        for dispute in check['disputes']:
            if dispute['answer'] != CHECKER_COPY or not self._same_words(dispute) \
                    or dispute['heard'] == dispute['printed']:
                continue
            numbers = [number for number, (kind, held, _, _) in enumerate(order)
                       if kind == 's' and held.id == dispute['sentence']]
            if len(numbers) != 1 or columns[(owner.get(dispute['sentence']), order[numbers[0]][1].column)] != 1:
                continue
            number = numbers[0]
            found = found_all[number]
            # lane B's B6o (D906 (1)): the claim's own rule, as one - a labelled answer's source whose tags fail pins nothing
            run = tagged[number] if tagged[number] is not None else None if self.labelled \
                else found[0] if len(found) == 1 else None
            heard = tuple(dispute['heard'])
            segment = self.transcript.segment_of(order[number][3].get('segment'))
            if run is None or list(run) != dispute['printed'] or segment is None \
                    or any(self.transcript.words[at].segment != segment for at in heard) \
                    or list(heard) != list(range(heard[0], heard[0] + len(heard))):
                continue
            out[number] = heard
            self.repinned[dispute['sentence']] = heard
        return out

    def _occurrences(self, source) -> list:
        """Lane B's B6l (the lead's D893 P1): a source's copies as this note locates them - by their SURFACE
        (occurrences_by_surface) in a table note whose rows are checked by eye, where they decide what pins, prints and is
        asked; by word_key (occurrences) in every other note, exactly as before."""
        return occurrences_by_surface(self.transcript, source) if self.by_eye else occurrences(self.transcript, source)

    def _tagged_runs(self, sources) -> list:
        """The lead's D885 (1) (lane B's B6j, brief 6a): the run each source's `tags` pin - None for every source of an
        answer that is no labelled table answer (note-answer@3) read while its rows are checked by eye, and for every
        source whose tags are not VALID (_tagged_run). The label table is the draft's document's own: label k the word
        at Transcript position k, rebuilt with the request's own labeller (dictation.note.request.word_label)."""
        if not (self.by_eye and labelled_answer(self.answer)):
            return [None] * len(sources)
        labels = self._label_table()
        return [self._tagged_run(source, labels) for source in sources]

    def _label_table(self) -> dict:
        """{label: Transcript position} of the draft's document, made once - the document's own labeller
        (dictation.note.request.word_label): the labels exactly as the writer read them."""
        if self._labels is None:
            from .request import word_label
            self._labels = {word_label(word.position): word.position for word in self.transcript.words}
        return self._labels

    def _readings(self, sources, *, filtered=False) -> str:
        """Lane B's B6o (the lead's D906 (2), the owner's Fable answer D905): each of ``sources`` - a labelled answer's,
        whose tags are not valid - in plain words, its two readings (LABEL_READINGS): the dictated words its labels point
        at, the words it quoted, joined by '; '. Words only - no label, no position. ``filtered`` (the model-words
        repair, D1171 L3; every caller since its refutation's LEAK-1, D1212): the words it quoted that are not his,
        which nothing he answers on a card prints (quoted_shown)."""
        labels = self._label_table()
        out = []
        for source in sources:
            tags = source.get(TAGS) if isinstance(source.get(TAGS), list) else []
            at = [labels[tag] for tag in tags if isinstance(tag, str) and tag in labels]
            pointed = ' '.join(self.transcript.words[position].text for position in at)
            words = source.get('words') if isinstance(source.get('words'), str) else ''
            quoted = ' '.join(canonical_text(words).split())
            kind = 'both' if pointed and quoted else 'no_labels' if quoted else 'no_words' if pointed else 'neither'
            if kind == 'both':  # lane B's B6p (the lead's D912 P2 (ii)): the same words - the card says where
                kind = self._same_kind(source, tags, at, quoted) or kind
            if filtered and kind in ('both', 'no_labels'):  # the writer's words, never verified as his (D1171 L3)
                quoted = quoted_shown(quoted)
            out.append(LABEL_READINGS[kind].format(pointed=pointed, quoted=quoted))
        return '; '.join(out)

    def _same_kind(self, source, tags, at, quoted):
        """Lane B's B6p (the lead's D912 P2 (ii); B6o's Left (e)): when a source's two readings are the SAME words - word
        for word by loose_surface (D843), in any order - the LABEL_READINGS kind saying WHERE they disagree: the first of
        _tagged_run's tests it fails, in that test's order (the line it names; every label one of this dictation; one
        word each; one run in the order said; inside the line it names; the words in that order); None when they are
        other words (``at``: the positions of its tags that are labels of this dictation, in the writer's order). Lane
        B's B6q (the lead's D918; round 18's R18-WORDS-2): a run that fails 'inside the line it names' is told by where
        its words lie - in more than one line ('same_lines': they straddle a line break, whatever line it names), else
        in one other line ('same_other_line') - never 'in another line' of words that lie in more than one line, some
        of them perhaps in the very line it names."""
        words = self.transcript.words
        if sorted(loose_surface(words[position].text) for position in at) \
                != sorted(loose_surface(token) for token in quoted.split()):
            return None
        number = self.transcript.segment_of(source.get('segment'))
        if number is None:
            return 'same_no_line'
        if len(at) != len(tags):
            return 'same_not_labels'
        if len(set(at)) != len(at):
            return 'same_twice'
        if at != list(range(at[0], at[0] + len(at))):
            return 'same_order' if sorted(at) == list(range(min(at), min(at) + len(at))) else 'same_apart'
        lines = {words[position].segment for position in at}
        if lines != {number}:  # lane B's B6q (R18-WORDS-2): in more than one line, whatever it names; else in one other
            return 'same_lines' if len(lines) > 1 else 'same_other_line'
        return 'same_quote_order'

    def _writer_entry(self, entry_id):
        """The stored answer's set-aside entry ``entry_id`` (the writer's own, with its tags and kept copies)."""
        return next(each for each in self.answer['set_aside'] if each['id'] == entry_id)

    def _kept_said(self, writer) -> str:
        """Lane B's B6p (the lead's D912 P1): a correction's words kept instead, as an ASIDE card names them - a copy its
        valid labels pin by its words ('...'), one whose labels fail by its two readings (_readings); '' for an entry of
        any other reason, or with no kept copy."""
        if writer.get('why') not in CORRECTIONS:
            return ''
        labels = self._label_table()
        said = []
        for source in writer.get('kept_as') or ():
            run = self._tagged_run(source, labels)
            said.append(f"'{self.words_of(run)}'" if run is not None else self._readings([source], filtered=True))
        return '; '.join(said)

    def _kept_readings(self, entry) -> str:
        """Lane B's B6p (the lead's D912 P1; B6o's Left (a)): on the card of a VALID correction of a labelled answer one of
        whose kept copies' labels fail - it then links none of them (a correction links its kept copies all or nothing:
        _locate_links_and_facts) - the words it kept instead, as ASIDE_KEPT says them; '' for any other entry. Lane B's
        B6q (the lead's D918; round 18's R18-WORDS-1): EVERY kept copy, in the writer's order, as its aside card names
        the same kept_as (_kept_said) - a copy whose labels are valid by its words, one whose labels fail by its two
        readings - never the failing copies alone, which read as the whole list."""
        if not self.labelled or entry.kind != SET_ASIDE or entry.reason not in CORRECTIONS or not entry.writer_id:
            return ''
        labels = self._label_table()
        writer = self._writer_entry(entry.writer_id)
        if all(self._tagged_run(source, labels) is not None for source in writer.get('kept_as') or ()):
            return ''
        return ASIDE_KEPT.format(kept=self._kept_said(writer))

    def _tagged_run(self, source, labels):
        """The positions a source's tags label, when they are VALID (the lead's D885 brief 6a): not empty; each a label
        of this draft's document (``labels``); consecutive and in order; all inside the segment the source names; as
        many as the words it quotes; each position's SURFACE the quoted word's (loose_surface - lane B's B6l, the lead's
        D893 P1: never word_key, so '.5' is no '5'). Words '' with tags [] is the whole segment. Else None - the source
        then claims and locates nothing in a labelled answer (lane B's B6o, the lead's D906 (1): never by its surface or
        by rank)."""
        tags, words = source.get(TAGS), source.get('words')
        number = self.transcript.segment_of(source.get('segment'))
        if number is None or not isinstance(words, str) or not isinstance(tags, list):
            return None
        own = self.transcript.segment_words[number]
        if not words.strip():
            return tuple(word.position for word in own) if not tags and own else None
        tokens = words.split()
        positions = [labels.get(tag) if isinstance(tag, str) else None for tag in tags]
        if not positions or len(positions) != len(tokens) or None in positions:
            return None
        if positions != list(range(positions[0], positions[0] + len(positions))):
            return None
        if any(self.transcript.words[position].segment != number for position in positions):
            return None
        if [loose_surface(self.transcript.words[position].text) for position in positions] \
                != [loose_surface(token) for token in tokens]:
            return None  # lane B's B6l (the lead's D893 P1, R13-WORDS-2): the SURFACE, never word_key - '.5' is no '5'
        return tuple(positions)

    def _claim_set_asides(self, order, found_all, chosen, claims, numbers):
        """The lead's D859 (N1) (lane B's B6g, after round 9's R9-IDEN-1 and R9-VIEW-2 - live since release 4.2): in a
        note WITHOUT a table each of the writer's set-aside entries - his repetition, filler, self-correction, spoken
        command or identifier - whose words are said more than once in the segment it names chooses its copy BEFORE the
        note's sentences take release 4.2's first free copy (_claim), as an entry said once already does (release 4.2's
        "said once first"). Among the FREE copies (none of whose words a source said once claims): the first whose surface
        is its cited words exactly (NFC) - an entry is one run, never split across two sayings, so the surface the writer
        cited for it decides first ('reflux 2 seconds,' set aside where 'reflux 2 seconds reflux 2 seconds,' was said is
        the second copy) - then the first reading as them (loose_surface: case-folded, each word's trailing sentence marks
        off, its leading marks and '%' kept); else release 4.2's first free copy; no free copy at all - release 4.2's
        first occurrence (a word a sentence also prints: N6's "used and set aside"). So a set-aside never takes a copy a
        sentence prints while another is free (release 4.2's set-aside, claiming LAST, took the copy a finding printed and
        became 'used'). A table note's set-asides came here from the lead's D854 (B6f) to D879 (B6i), with the copies its
        cells needed held back; since the lead's D885 (2) (lane B's B6j) a table note's set-aside said more than once
        claims nothing (_claim)."""
        words = self.transcript.words
        for number in numbers:
            found = found_all[number]
            if len(found) < 2:
                continue  # said once: claimed with every single copy; said nowhere: names no word
            tokens = order[number][3]['words'].split()
            exact, cited = [unicodedata.normalize('NFC', token) for token in tokens], [loose_surface(token) for token in tokens]
            free = [run for run in found if not any(claims.get(position) for position in run)]
            pick = next((run for run in free if [unicodedata.normalize('NFC', words[position].text)
                                                 for position in run] == exact),
                        next((run for run in free if [loose_surface(words[position].text) for position in run] == cited),
                             free[0] if free else found[0]))
            chosen[number] = pick
            for position in pick:
                claims[position].append(order[number][0])

    def _claim_rows(self, claims, claimed_ids):
        """D805 (the lead's, list-free per D807; D803 (1)): the anchored row rule's claim, made after every sentence that
        is no cell and every set-aside entry claimed (_claim), so that a window's edge knows what prints outside its row:
        (a) the anchors - each row's first-column cell - of every table, in template order, the longest chain of its rows
        said in spoken order (_anchor_chain); (b) each chained row's window, from its anchor's first word to the first
        word of another anchor or of a sentence, else the end; (c) each row's other cells, each source the first copy
        inside its row's window that nothing claims, else one only the writer's set-aside claims - never a word a
        sentence, an anchor or another cell claims; a source said elsewhere only, or every source of a row outside the
        chain, is OUTSIDE. Positions only; see the module."""
        self.claimed_ids = claimed_ids
        tables = [section for section in self.template.sections if section['shape'] == TABLE]
        if not tables:
            return
        size = len(self.transcript.words)
        printed = {position for position, kinds in claims.items() if 's' in kinds}  # what the sentences print
        blocked, anchors, parts_of, all_values = set(printed), {}, {}, {}
        for section in tables:
            first = section['columns'][0][0]
            rows = [item for item in self.sections[section['key']] if item.row]
            placings, values = {}, {}
            for item in rows:
                self.row_cells[item.id] = frozenset(sentence.id for sentence in item.sentences)
                parts_of[item.id] = [(sentence, index, source) for sentence in item.sentences
                                     if sentence.column == first for index, source in enumerate(sentence.raw_sources)]
                values[item.id] = [source for sentence in item.sentences if sentence.column != first
                                   for source in sentence.raw_sources]
                placings[item.id] = self._anchor_placings(parts_of[item.id], blocked)
            chain = self._anchor_chain([item.id for item in rows], placings, values, blocked, size)
            all_values.update(values)
            for item_id, placing in chain.items():
                anchors[item_id] = placing
                blocked.update(placing[2])
            for item in rows:
                if item.id not in chain and placings[item.id]:
                    self.loose[item.id] = (placings[item.id], values[item.id])  # its own placing: below (D818 (B))
        for item_id, placing in anchors.items():
            for number, run in placing[3].items():
                sentence, index, _ = parts_of[item_id][number]
                self._claim_run(sentence, index, run, claims, claimed_ids)
        anchor_of = {position: item_id for item_id, placing in anchors.items() for position in placing[2]}
        self.cut = frozenset(printed | set(anchor_of))
        starts = sorted(placing[0] for placing in anchors.values())

        def cut_after(end, item_id):
            return next((position for position in range(end, size)
                         if position in printed or anchor_of.get(position, item_id) != item_id), size)
        for item_id, placing in anchors.items():
            self.windows[item_id] = (placing[0], cut_after(placing[1], item_id))
            self.territories[item_id] = (placing[0], next((start for start in starts if start >= placing[1]), size))
            self.anchor_end[item_id] = placing[1]  # D811 (3): a start "after its anchor"
        # the lead's D818 (B), ROWS-R4-8: a row the chain could not place was said in its OWN part - a placing of its name
        # that no chained row's anchor (of any table) stands on, no other unplaced row took, and that is no same-named
        # chained row's words (below), the one its own values follow (the fewest missing before its next cut, then the
        # nearest, then the earliest) - never the first copy of its name, which can be another row's anchor in the other
        # leg; none such: no part of its own (its item says it could not be placed in the order, and quotes none)
        unplaced, held = self.loose, set(anchor_of)
        self.loose, chosen_all = {}, {}

        def follows(placing, item_id, values, blocked_=frozenset()):
            """(how many of ``values`` follow ``placing`` before its cut - unfound, how far the last found, where)."""
            end, missing, reach = cut_after(placing[1], item_id), 0, placing[0]
            for source in values:
                hit = next((run for run in sorted(said_anywhere(self.transcript, source)) if run[0] >= placing[1]
                            and run[-1] < end and not (printed | blocked_).intersection(run)), None)
                if hit is None:
                    missing += 1
                else:
                    reach = max(reach, hit[0])
            return missing, reach - placing[0], placing[0]

        def name_of(placing):
            return tuple(self.transcript.words[position].key for position in placing[2])
        named = defaultdict(list)  # a chained row by the words of its anchor
        for row_id, placing in anchors.items():
            named[name_of(placing)].append(row_id)
        self.out_of_order = frozenset(unplaced)  # rows the chain could not hold, their name found (their item says so)
        for item_id, (options, values) in unplaced.items():
            # its own words: a placing no chained anchor stands on (nor another unplaced row took), and not the words of
            # a same-named chained row the chain's tie put on this row's copy (in the other leg) - a placing that, swapped
            # with that row's, fits either better: that row's values follow it better than they follow that row's own
            # placing, or this row's values follow that row's placing better than they follow it; none such, no part of
            # its own
            def another_rows(placing, item_id=item_id, values=values):
                mine = follows(placing, item_id, values)[0]
                return any(follows(placing, other, all_values.get(other, ()))[0]
                           < follows(anchors[other], other, all_values.get(other, ()))[0]
                           or follows(anchors[other], item_id, values)[0] < mine
                           for other in named.get(name_of(placing), ()))
            free = [placing for placing in options if not held.intersection(placing[2]) and not another_rows(placing)]
            if not free:
                continue
            chosen = min(free, key=lambda placing: follows(placing, item_id, values, held))
            held.update(chosen[2])
            chosen_all[item_id] = chosen
        # its part runs to its cut, or to where another unplaced row's own part begins - never into that row's words
        begins = sorted(placing[0] for placing in chosen_all.values())
        for item_id, chosen in chosen_all.items():
            self.loose[item_id] = (chosen[0], min([cut_after(chosen[1], item_id)]
                                                  + [start for start in begins if start > chosen[0]]))
        for section in tables:
            for item in (item for item in self.sections[section['key']] if item.row):
                window = self.windows.get(item.id)
                for sentence in item.sentences:
                    for index, source in enumerate(sentence.raw_sources):
                        if sentence.sources[index] is not None:
                            continue  # its anchor's, claimed above
                        found = said_anywhere(self.transcript, source)
                        if not found:
                            continue  # N2: its words are said nowhere
                        inside = [run for run in found if window is not None and window[0] <= run[0]
                                  and run[-1] < window[1]] if sentence.column != section['columns'][0][0] else []
                        run = next((run for run in inside if not any(claims.get(p) for p in run)), None) or next(
                            (run for run in inside if not any('s' in claims.get(p, ()) for p in run)), None)
                        if run is None:
                            sentence.sources[index] = OUTSIDE
                        else:
                            self._claim_run(sentence, index, run, claims, claimed_ids)
        # the lead's D811 (2): the parts whose left-out words are one row item each - per table in template order, its
        # words before its first anchor (after the last word printed before it, in no row's window), then each chained
        # row's window, in the table's order. After the cells, so "printed" is every claim a sentence, an anchor or a
        # cell made; fixed by the claim, as the windows are
        in_window = {position for start, end in self.windows.values() for position in range(start, end)}
        for section in tables:
            chained = [item.id for item in self.sections[section['key']] if item.row and item.id in self.windows]
            if not chained:
                continue
            first = min(self.windows[row][0] for row in chained)
            last = max((position for position in range(first) if 's' in claims.get(position, ())), default=-1)
            ahead = tuple(position for position in range(last + 1, first) if position not in in_window)
            if ahead:
                self.parts[f"{LEFT_OUT}:{BEFORE_FIRST}:{section['key']}"] = {'row': '', 'section': section['key'],
                                                                             'positions': ahead}
            for row in chained:
                self.parts[f'{LEFT_OUT}:{row}'] = {'row': row, 'section': section['key'],
                                                   'positions': tuple(range(*self.windows[row]))}
        self.part_of = {position: part for part, info in self.parts.items() for position in info['positions']}

    def _claim_run(self, sentence, index, run, claims, claimed_ids):
        sentence.sources[index] = run
        sentence.positions.update(run)
        for position in run:
            claims[position].append('s')
            claimed_ids[position].add(sentence.id)

    def _anchor_placings(self, parts, blocked) -> list:
        """D805 (a): where a row's anchor - its first-column cell's sources, ``parts`` - can stand: one copy of each part,
        in the segment it names, that has a copy none of whose words ``blocked`` holds (a sentence prints it, an earlier
        table's anchor stands there), the copies apart; each placing (start, end, positions, {part: run}), in transcript
        order. A part whose words are not said there is N2's, and one whose every copy is blocked is no part of a placing;
        none at all, or more than ANCHOR_PLACINGS, and the row is placed nowhere."""
        free = []
        for number, (_, _, source) in enumerate(parts):
            # in the segment the writer names: a name said in both legs is placed where he said this row (the seeded
            # property's reorders, B4: placed anywhere, a moved row took the copy of a twin row of the other leg)
            runs = [run for run in occurrences(self.transcript, source) if not blocked.intersection(run)]
            if runs:
                free.append((number, runs))
        if not free:
            return []
        placings = [{}]
        for number, runs in free:
            grown = []
            for placing in placings:
                taken = {position for run in placing.values() for position in run}
                for run in runs:
                    if not taken.intersection(run):
                        made = dict(placing)
                        made[number] = run
                        grown.append(made)
            placings = grown
            if len(placings) > ANCHOR_PLACINGS:
                return []
        out = []
        for placing in placings:
            positions = tuple(sorted(position for run in placing.values() for position in run))
            out.append((positions[0], positions[-1] + 1, positions, placing))
        return sorted(out, key=lambda each: (each[0], each[1], each[2]))

    def _anchor_chain(self, rows, placings, values, blocked, size) -> dict:
        """D805 (a), as the reference program's anchored window chains them: the longest chain of ``rows`` (ids, in table
        order) whose anchors stand in spoken order, each placing ending before the next begins - ties to the earliest (the
        chain whose last anchor starts first; then the first found) - then, for a name said twice, each chained row's copy
        right before its values: the placing between its neighbours' that leaves the fewest of its ``values`` (its other
        cells' sources) unfound between it and the next anchor, then the nearest. {row id: placing}."""
        held = [row for row in rows if placings[row]]
        best = {}
        for at, row in enumerate(held):
            for number, placing in enumerate(placings[row]):
                top = (1, None)
                for earlier in held[:at]:
                    for other, before in enumerate(placings[earlier]):
                        if before[1] <= placing[0] and best[(earlier, other)][0] + 1 > top[0]:
                            top = (best[(earlier, other)][0] + 1, (earlier, other))
                best[(row, number)] = top
        if not best:
            return {}
        chosen = {}
        node = max(best, key=lambda key: (best[key][0], -placings[key[0]][key[1]][0]))
        while node:
            chosen[node[0]] = node[1]
            node = best[node][1]
        order = [row for row in held if row in chosen]
        for at, row in enumerate(order):
            low = placings[order[at - 1]][chosen[order[at - 1]]][1] if at else 0
            high = placings[order[at + 1]][chosen[order[at + 1]]][0] if at + 1 < len(order) else size

            def cost(number, row=row, high=high):
                placing = placings[row][number]
                missing, reach = 0, placing[0]
                for source in values[row]:
                    hit = next((run for run in sorted(said_anywhere(self.transcript, source)) if run[0] >= placing[1]
                                and run[-1] < high and not blocked.intersection(run)), None)
                    if hit is None:
                        missing += 1
                    else:
                        reach = max(reach, hit[0])
                return missing, reach - placing[0], placing[0]
            options = [number for number, placing in enumerate(placings[row]) if low <= placing[0] and placing[1] <= high]
            chosen[row] = min(options, key=cost)
        return {row: placings[row][chosen[row]] for row in order}

    def _one_cell_a_column(self):
        """D792 (2), the lead's, after B1's second refutation: the cells the writer gave one column of a row print as ONE
        cell (lane R joins a column's words, note_document.row_cells), so after each of them claimed its words as B1 did
        - per cell, in the stored order (_claim) - they are merged into the first of them: its positions all of theirs,
        printed in transcript order (sentence_text), its sources and the writer's text theirs in the order given. Every
        check then holds what prints as one cell as one sentence, and N15 holds it as one run (_joined). A row whose
        column the writer gave one cell is unchanged; nothing that is no cell is touched."""
        for key in self.template.section_keys:
            for item in self.sections[key]:
                if not item.row:
                    continue
                kept, merged = {}, []
                for sentence in item.sentences:
                    first = kept.setdefault(sentence.column, sentence)
                    if first is sentence:
                        merged.append(sentence)
                        continue
                    first.writer_text = ' '.join(text for text in (first.writer_text, sentence.writer_text) if text)
                    # lane B's B6o (the lead's D906 (2); R15-WORDS-2's class): each source joins the cell with its own tags
                    # and words (raw_sources) and its claim (sources), so the merged cell's card names every reading of it
                    # (_unpinned, _readings) - never N2's 'Not found in your dictation' for words that were said
                    first.raw_sources += sentence.raw_sources
                    first.sources += sentence.sources
                    first.positions |= sentence.positions
                    first.merged = True  # D958: a merged cell prints no bold run (cell_strong)
                item.sentences = merged

    def _locate_links_and_facts(self):
        claimed = self.claimed_by_sentence
        sentence_claims = defaultdict(set)
        for key in self.template.section_keys:
            for item in self.sections[key]:
                for sentence in item.sentences:
                    for position in sentence.positions:
                        sentence_claims[position].add((key, item.id))
        for entry in self.entries:
            if entry.kind != SET_ASIDE or entry.reason not in CORRECTIONS or not entry.raw_kept_as:
                continue
            own = set(entry.positions)
            # the lead's D885 (1) (lane B's B6j): a kept copy's valid tags say which copy (never the entry's own words)
            tagged = [None if run is not None and own.intersection(run) else run
                      for run in self._tagged_runs(entry.raw_kept_as)]
            if entry.reason == SELF_CORRECTION:
                # D792 (3), the lead's, after B1's second refutation (MERGE-2, on release 4.2 too): the words that
                # replaced a self-correction are the occurrence that FOLLOWS the corrected words in their own segment -
                # positions only, never meaning; none follows, the entry links nothing. Since D800 (1) the link only
                # labels the entry's choices and shows the kept words as words: no act replaces them
                segment = self.transcript.words[entry.positions[0]].segment
                # lane B's B6o (the lead's D906 (1)): a labelled answer's kept copy by its valid tags alone - never by
                # the words' place when its tags fail (it then links nothing: its entry is asked with its own choices)
                runs = [tagged[index] or (None if self.labelled else next(
                    (run for run in self._occurrences(source) if run[0] >= entry.key[1]
                     and self.transcript.words[run[0]].segment == segment), None))
                        for index, source in enumerate(entry.raw_kept_as)]
            else:
                # the lead's D859 (N2) (lane B's B6g, after round 9's R9-WORDS-1, R9-IDEN-1, R9-GATE-1 - live since release
                # 4.2): a repetition's kept copy is located as release 4.2 locates it - the first copy a sentence claims
                # whole, none of whose words is the entry's, else its first occurrence - but NEVER the entry's own words:
                # where that first occurrence shares a word with the entry, none (release 4.2 fell back to it, often the
                # entry's own printed words, and the page drew 'Kept: "..."' over the very words its answer took out)
                runs = [tagged[index] or (None if self.labelled else _ranked(  # lane B's B6o (D906 (1)): never by rank
                    self._occurrences(source), [lambda run: all(p in claimed for p in run) and not own.intersection(run)]))
                        for index, source in enumerate(entry.raw_kept_as)]
                runs = [None if run is not None and own.intersection(run) else run for run in runs]
            if runs and all(run is not None for run in runs):
                entry.kept_as = tuple(sorted(set().union(*runs)))
        self.writer_facts = []
        for answer in self.answer['facts']:
            fact = self.template.fact[answer['fact']]
            item_id = fact_item_id(fact['scope'], fact['section'], answer['item_number'], self.original_items)
            if answer.get('item', item_id) is not None and answer.get('item', item_id) != item_id:
                raise Unreadable('answer')  # stored re-keyed to another item than the stored order gives

            def in_scope(run, item_id=item_id, section=fact['section'], scope=fact['scope']):
                if scope == 'note':
                    return all(any(owner[0] == section for owner in sentence_claims[p]) for p in run)
                return all(any(owner[1] == item_id for owner in sentence_claims[p]) for p in run)
            tagged = self._tagged_runs(answer['sources'])  # the lead's D885 (1): a fact's valid tags say which copy
            # lane B's B6o (the lead's D906 (1)): in a labelled answer by its valid tags alone - one whose tags fail is
            # located nowhere (its flag opens, saying both readings: 'fact_labels'), never 'today's location' by rank
            runs = [tagged[index] or (None if self.labelled else _ranked(
                self._occurrences(source), [in_scope, lambda run: all(p in claimed for p in run)]))
                    for index, source in enumerate(answer['sources'])]
            self.writer_facts.append({'fact': answer['fact'], 'item': item_id, 'number': answer['item_number'],
                                      'status': answer['status'], 'runs': runs, 'missing': answer['missing'],
                                      'sources': list(answer['sources'])})

    # --- the acts
    def _sentence_or_fail(self, sentence_id):
        found = self.find_sentence(sentence_id)
        if found is None:
            raise Unreadable('replay')
        return found

    def _apply_edit(self, edit_id, op):
        if not isinstance(op, Mapping):
            raise Unreadable('replay')
        if op.get('op') == CLAIMED:  # the lead's D862 (R): the edit it wraps, made under NOTE_CLAIM
            op = _unclaimed(op)
        kind = op.get('op')
        if kind in ('edit', 'keep_own'):
            owner_item, _, sentence = self._sentence_or_fail(op.get('sentence'))
            if kind == 'edit':  # B6m (D896 Q1): his Edit names THAT sentence; Keep as your own is its N2 item's answer
                self.named_cells[sentence.id] = edit_id
            if sentence.kind == DICTATED:
                self.removed[edit_id] = set(sentence.positions)
                self.removed_row[edit_id] = owner_item.id if owner_item.row else ''
                self.edit_decides[edit_id] = self._edit_decides(owner_item, sentence.positions)
                sentence.positions, sentence.kept = set(), set()
            sentence.kind, sentence.text, sentence.origin = TYPED, op.get('text', ''), 'typed'
        elif kind == 'delete':
            item, index, sentence = self._sentence_or_fail(op.get('sentence'))
            self.named_cells[sentence.id] = edit_id  # B6m (D896 Q1): his Delete names THAT sentence
            if sentence.kind == DICTATED:
                self.edit_decides[edit_id] = self._edit_decides(item, sentence.positions)
            item.sentences.pop(index)
            if sentence.kind == DICTATED:
                self.removed[edit_id] = set(sentence.positions)
                self.removed_row[edit_id] = item.id if item.row else ''
        elif kind == 'delete_item':
            found = self.find_item(op.get('item'))
            if found is None:
                raise Unreadable('replay')
            key, index, item = found
            self.deleted_rows[item.id] = edit_id  # B6m (D896 Q1): his Delete of THAT item or row names it
            removed = set().union(*[s.positions for s in item.sentences if s.kind == DICTATED])
            self.edit_decides[edit_id] = self._edit_decides(item, removed)
            self.sections[key].pop(index)
            part = self.parts.get(f'{LEFT_OUT}:{item.id}') if self.label_mode is None else None
            if part is not None:
                # the lead's D811 (2): a deleted row's words are decided by that delete, as a deleted sentence's are -
                # its part's words that nothing prints (its own cells' among them) are this edit's, shown only
                printed = self.printed_map()
                removed |= {position for position in part['positions'] if position not in printed}
            self.removed[edit_id] = removed
            self.removed_row[edit_id] = item.id if item.row else ''
        elif kind == 'place':
            span = set(range(op.get('start', 0), op.get('end', 0)))
            for sentence in self.dictated():
                if sentence.id != op.get('sentence'):
                    sentence.positions -= span
                    sentence.kept -= span
        elif kind == 'fact':
            slot = (op.get('fact'), op.get('item', ''))
            self.doctor_answers[slot] = (edit_id, op.get('answer'))
            if op.get('answer') == ANSWER_TYPED:
                typed = Sentence(id=f't{edit_id}', kind=TYPED, text=op.get('text', ''), origin='answer')
                if slot[1]:
                    found = self.find_item(slot[1])
                    if found is None:
                        raise Unreadable('replay')
                    found[2].sentences.append(typed)
                else:
                    section = (self.template.fact.get(slot[0]) or {}).get('section')
                    if section not in self.sections:
                        raise Unreadable('replay')
                    self.sections[section].append(Item(id=f'n{edit_id}', section=section, sentences=[typed],
                                                       origin='answer'))
        elif kind == 'gap':
            section = op.get('section')
            if section not in self.sections:
                raise Unreadable('replay')
            self.gap_answers[section] = (edit_id, op.get('answer'))
            if op.get('answer') == ANSWER_TYPED:
                self.sections[section].append(Item(id=f'n{edit_id}', section=section, origin='gap', sentences=[
                    Sentence(id=f't{edit_id}', kind=TYPED, text=op.get('text', ''), origin='gap')]))
        elif kind == 'field':
            if op.get('field') not in FIELDS:
                raise Unreadable('replay')
            self.typed[op['field']] = op.get('value', '')
        elif kind == LINE_CHECK:
            # D609: the dictation loop's result of one check, never the doctor's act (validate_op refuses it from him); a
            # record not of this shape is passed over - the lines then read as not checked yet, and Sign checks again
            result = _line_result(op)
            if result is not None:
                self.line_checks.append(dict(result, edit=edit_id))
        elif kind == KEEP_LINE:
            self.kept_lines[(op.get('line'), op.get('text'), op.get('check'))] = edit_id
        elif kind == KEEP_ROW:  # BP-10: his Keep of that check's finding of that row's exact text
            self.kept_rows[(op.get('row'), op.get('text'), op.get('check'))] = edit_id
            # lane B's B6k: his Keep the row of a table check's item answers that record's item of that row
            self.kept_check_rows[(op.get('row'), op.get('check'))] = edit_id
        elif kind == TABLE_CHECK:  # lane B's B6k: the dictation loop's record, read before the claim (_read_table_check)
            pass
        elif kind == TYPE_CELL:  # D792: his typed words into an empty cell of a row (validate_op's TYPE_CELL)
            found = self.find_item(op.get('item'))
            column = op.get('column')
            if found is None or not found[2].row or column not in dict(self.template.section[found[0]]['columns']):
                raise Unreadable('replay')
            cell = next((sentence for sentence in found[2].sentences if sentence.column == column), None)
            if cell is not None and self.sentence_text(cell):
                raise Unreadable('replay')  # a cell that prints words is changed by its own Edit
            if cell is None:  # the column's one sentence (one cell a column), made his typed one
                cell = Sentence(id=f't{edit_id}', kind=TYPED, column=column)
                found[2].sentences.append(cell)
            elif cell.kind == DICTATED:  # the writer's cell that prints nothing (N2): his typed words, as an Edit
                self.removed[edit_id] = set(cell.positions)
                self.removed_row[edit_id] = found[2].id
                self.edit_decides[edit_id] = self._edit_decides(found[2], cell.positions)
                cell.positions, cell.kept = set(), set()
            cell.kind, cell.text, cell.origin = TYPED, op.get('text', ''), 'typed'
            self.named_cells[cell.id] = edit_id  # B6m (D896 Q1): his Type it names THAT cell (D792: an Edit's words)
        elif kind == ADD_ROW:  # D796 (1): his typed row at the END of its table (validate_op's ADD_ROW)
            section = self.template.section.get(op.get('section'))
            cells = op.get('cells')
            if section is None or section['shape'] != TABLE or not isinstance(cells, list) or not cells:
                raise Unreadable('replay')
            columns = dict(section['columns'])
            row = Item(id=f'n{edit_id}', section=section['key'], sentences=[], origin='typed', row=True)
            for at, cell in enumerate(cells, 1):
                if not isinstance(cell, Mapping) or not isinstance(cell.get('column'), str) or cell['column'] not in columns \
                        or any(each.column == cell.get('column') for each in row.sentences) \
                        or not isinstance(cell.get('text'), str):
                    raise Unreadable('replay')
                row.sentences.append(Sentence(id=f't{edit_id}.{at}', kind=TYPED, text=cell['text'], origin='typed',
                                              column=cell['column']))
            section_items = self.sections[section['key']]
            section_items.insert(max((at + 1 for at, item in enumerate(section_items) if item.row), default=0), row)
        elif kind in (KEEP_STRETCH, KEEP_PRINTED) and self.by_eye:
            pass  # D833 (B): no item by eye, nothing to keep (an older log holding one is unreadable first: D838 (C))
        elif kind == KEEP_STRETCH:  # D805 (e): his Keep the row - its cells' words claimed where they were said
            found = self.find_item(op.get('row'))
            if found is None or not found[2].row:
                raise Unreadable('replay')
            copies = self._said_copies(found[2])
            if any(copy is None for _, _, copy, _ in copies):
                raise Unreadable('replay')  # validate_op offers it only when each has its copy
            for sentence, _, copy, new in copies:
                if new:
                    sentence.positions.update(copy)
            positions = set().union(*(s.positions for s in found[2].sentences if s.kind == DICTATED))
            self.kept_stretches[found[2].id] = (op.get('text'), frozenset(positions))
        elif kind == LABELS:  # D828 (1): which read labels this draft - the loop's record, never his act (validate_op)
            self.label_records.append(dict(op, edit=edit_id))
        elif kind == ANSWER:  # D828 (3): his answer to a question or a run (validate_op's ANSWER)
            choice, key = op.get('choice'), op.get('key')
            if not isinstance(key, str):
                raise Unreadable('replay')
            if choice == PUT_BACK:
                found = self.find_sentence(op.get('sentence'))
                positions = op.get('positions')
                if found is None or found[2].kind != DICTATED or not isinstance(positions, list) \
                        or any(type(position) is not int for position in positions):
                    raise Unreadable('replay')
                printed = self.printed_map()
                missing = {position for position in positions if position not in printed}
                found[2].positions.update(missing)
                found[2].kept.update(missing)
                self.placed.update(missing)
            elif choice in (KEEP_PRINTED, KEEP_TABLE, LEAVE_OUT):
                marks = [mark for mark in op.get('marks') or () if isinstance(mark, str)]
                self.answers[key] = (edit_id, frozenset(marks))
                self.answer_marks.update(mark for mark in marks if mark.startswith('content:'))
            else:
                raise Unreadable('replay')
        elif kind == KEEP_PRINTED:  # D811 (2): his Keep the row as printed of a row item (validate_op's KEEP_PRINTED)
            if 'asked' not in op and 'left_out' in op:
                # the lead's D818 (A): a Keep stored before it, tied to every left-out word and to marks by a check's id, is
                # read as NOT MADE - its item is asked again (fail-closed: one more press), never answered by a tie that
                # let another row's act close it (ACTS-R4-1)
                return
            part, text, asked, carried, marks = (op.get('part'), op.get('text'), op.get('asked'), op.get('carried'),
                                                 op.get('marks'))
            if part not in self.parts or not isinstance(text, str) or any(
                    not isinstance(each, list) or any(type(position) is not int for position in each)
                    for each in (asked, carried)) or not isinstance(marks, list) \
                    or any(not isinstance(mark, str) for mark in marks):
                raise Unreadable('replay')
            self.kept_parts[part] = (edit_id, text, tuple(asked), tuple(carried), frozenset(marks))
            self.kept_marks.setdefault(part, set()).update(marks)
        elif kind == KEEP_ASIDE:  # lane B's B6p (the lead's D912 P1): his answer to a set-aside entry's card - nothing changes
            entry = op.get('entry')
            if not isinstance(entry, str) or entry not in {each['id'] for each in self.aside_failed}:
                raise Unreadable('replay')  # only an entry asked so (its labels fail, as its stored answer says for good)
            self.kept_asides[entry] = edit_id
        elif kind == REMOVE_LINE:
            # Remove it: the one-click answer that made the line is taken back - its question is asked again, or its
            # section's gap is open again - and nothing else changes
            line = op.get('line')
            if isinstance(line, str) and line.startswith('gap:'):
                self.gap_answers.pop(line[len('gap:'):], None)
            elif isinstance(line, str) and line.startswith('fact:'):
                key, _, item = line[len('fact:'):].partition(':')
                self.doctor_answers.pop((key, item), None)
            else:
                raise Unreadable('replay')
        else:
            raise Unreadable('replay')

    def _apply_decision(self, decision_id, key, choice, data):
        if choice == CLAIMED:  # the lead's D862 (R): his own choice is in the data, made under NOTE_CLAIM
            if not isinstance(data, Mapping) or data.get('claim') != NOTE_CLAIM or data.get('act') not in (
                    PUT_BACK, LEAVE_OUT):
                raise Unreadable('replay')
            choice = data['act']
        entry = self.entry_by_key.get(key)
        if entry is None and key in self.split_of and isinstance(data, Mapping) and choice != RETIRED_KEEP_THIS_ONE:
            # D828: a decision he made on an entry while the draft had no valid read (one run) decides every run its
            # labels - read at Sign - split it into, exactly as he chose
            for sub in self.split_of[key]:
                if sub in self.decisions:
                    raise Unreadable('replay')
                self._apply_decision(decision_id, sub, choice, data)
            return
        if entry is None or key in self.decisions or not isinstance(data, Mapping):
            raise Unreadable('replay')
        if choice == RETIRED_KEEP_THIS_ONE:
            # D800 (1): a Keep this one stored before the lead's D800 is read as NOT MADE - not replayed (its link may
            # name another copy than the one it named when he chose it, and the act is the defect SELFCORR-1 to -3
            # found), not recorded: its entry stays undecided, a must-act item with its two choices, and the note prints
            # as it did before that decision; he decides the entry again before Sign
            return
        self.decisions[key] = (decision_id, choice, dict(data))
        printed = self.printed_map()
        own = set(entry.positions)
        taken = set().union(*self.removed.values())
        missing = [p for p in entry.positions if p not in printed and p not in taken]  # its listed words now
        if choice == PUT_BACK:
            if missing:
                found = self.find_sentence(data.get('sentence'))
                if found is None or found[2].kind != DICTATED:
                    raise Unreadable('replay')
                found[2].positions.update(missing)
                found[2].kept.update(missing)
                if self.label_mode is not None:
                    self.placed.update(missing)  # D828 (2): words he put back make no trace edge
        elif choice == LEAVE_OUT:
            if entry.used_entry:  # "used and set aside": his Leave it out takes those words out of every sentence and
                # cell printing them - every place its label names (the lead's D885 (3)): release 4.2's act
                for sentence in self.dictated():
                    sentence.positions -= own
                    sentence.kept -= own
        else:  # B6i's 'leave_out_of' among them (the lead's D885 (3)): offered by no released code, read as replay
            raise Unreadable('replay')

    # --- the derived state
    def _derive(self):
        words = self.transcript.words
        self.printed = printed = self.printed_map()
        self.taken = set().union(*self.removed.values())
        owner = {}
        # the LATEST act that took a word out owns it - release 4.2's owner (an ascending loop that overwrites), restored
        # for every note the labels do not govern by the lead's D838 (D) after round 6's IDEN-R6-1 (B6b's loop gave the
        # first): deciding it; D828 (3), with labels, decided only when that act decided it (_edit_decides), else asked
        # again (REASKED)
        for edit_id in sorted(self.removed, reverse=True):
            for position in self.removed[edit_id]:
                if position not in printed and position not in owner:
                    decided = self.label_mode is None or position in self.edit_decides.get(edit_id, ())
                    owner[position] = (EDITED if decided else REASKED, edit_id)
        for entry in self.entries:
            for position in entry.positions:
                if position not in printed and position not in owner:
                    owner[position] = ('entry', entry.key)
        if any(position not in printed and position not in owner for position in range(len(words))):
            raise Unreadable('unowned')  # every position is printed or on the list, in exactly one entry
        owned = defaultdict(list)
        for position in sorted(owner):
            owned[owner[position]].append(position)
        self.owner = owner
        # the lead's D805 (d) and D811 (1): the rows marked now, and the words each marked item carries - a broken row's
        # values said where its cell claims nothing (a part's row item never carries them too). D828: not with labels -
        # the trace is restated on segments (_group), and no position stretch is used
        if self.by_eye:  # D833 (B): no row is marked - no stretch, no trace, no question, no run
            self.stretches, self.traced = {}, {}
        elif self.label_mode is None:
            self.stretches = self._stretches()
            self.traced = {position: row for row, state in self.stretches.items()
                           for _sentence, _index, copy, new in state['copies'] if copy is not None and new
                           for position in copy}
        else:
            self.stretches, self.traced = {}, {}
            self.starts_read, self.starts_unread, self.content_judged = self._reads()
            self.questions, self.runs, self.label_rows = self._group()
            asking = {position: question['id'] for question in self.questions for position in question['asked']}
        ordered = sorted(printed)
        holds = defaultdict(list)
        self.absorbed = {}
        for entry in self.entries:
            entry.listed = owned.get(('entry', entry.key), [])
            entry.used = [p for p in entry.positions if p in printed] if entry.kind == SET_ASIDE else []
            entry.decision = self.decisions.get(entry.key)
            entry.offers = []
            if self.label_mode is None and entry.listed and not entry.used \
                    and all(position in self.part_of for position in entry.listed):
                # D811 (2): words inside a row's part (or before a table's first row) are its row item's - no one-by-one
                # answer, and so no hold on a sentence beside them
                self.absorbed[entry.key] = self.part_of[entry.listed[0]]
            elif self.label_mode == LABELLED and entry.listed and not entry.used \
                    and all(asking.get(position) == asking.get(entry.listed[0]) for position in entry.listed) \
                    and entry.listed[0] in asking:
                self.absorbed[entry.key] = asking[entry.listed[0]]  # D828 (2): a segment's words are its question's
            if entry.listed and self.by_eye:  # D833 (B): Put it back into a sentence beside it - never a table cell
                entry.offers = self._offers_of(entry.listed, '')
            elif entry.listed and self.label_mode is not None:  # D828 (3): never a table cell; an opener, its rows' head
                klass = self._klass(entry.listed[0])
                entry.offers = self._offers_of(entry.listed, OPENER_CLASS if klass == OPENER_CLASS else '')
            elif entry.listed:
                low, high = entry.listed[0], entry.listed[-1]
                at = bisect.bisect_left(ordered, low)
                before = ordered[at - 1] if at > 0 else None
                after_at = bisect.bisect_right(ordered, high)
                after = ordered[after_at] if after_at < len(ordered) else None
                for position in (before, after):
                    if position is not None:
                        for sentence_id in printed[position]:
                            if sentence_id not in entry.offers:
                                entry.offers.append(sentence_id)
            if entry.decision is None and (entry.listed or entry.used) and entry.key not in self.absorbed:
                for sentence_id in entry.offers + [s for p in entry.used for s in printed[p]]:
                    if entry.id not in holds[sentence_id]:
                        holds[sentence_id].append(entry.id)
        if self.label_mode is not None:  # D828 (3): an open run holds the sentences its Put it back offers, as an entry
            for run in self.runs:
                if run['open']:
                    for sentence_id in run['offers']:
                        if run['id'] not in holds[sentence_id]:
                            holds[sentence_id].append(run['id'])
        self.holds = dict(holds)
        if self.label_mode is None and not self.by_eye:  # D833 (B): by eye, no read is expected and no row item made
            self.starts_read, self.starts_unread, self.content_judged = self._reads()
            self.part_states = self._part_states()
        else:
            self.part_states = {}
        lists = []
        for entry in self.entries:
            if entry.listed:
                lists.append({'entry': entry, 'key': entry.key, 'positions': entry.listed})
        for act_id in sorted({act for (owner_kind, act) in owned if owner_kind == EDITED}):
            positions = owned[(EDITED, act_id)]
            lists.append({'entry': None, 'kind': EDITED, 'act': act_id, 'key': (positions[0], positions[-1] + 1),
                          'positions': positions})
        for act_id in sorted({act for (owner_kind, act) in owned if owner_kind == REASKED}):
            positions = owned[(REASKED, act_id)]  # D828 (3): taken out by his act and asked again
            lists.append({'entry': None, 'kind': REASKED, 'act': act_id, 'key': (positions[0], positions[-1] + 1),
                          'positions': positions})
        lists.sort(key=lambda listed: listed['positions'][0])
        self.list_entries = lists
        self._same_cache = None  # D854 (V1): the same-words groups are read from this state when the review asks
        self._facts_and_slots()
        self._compose()
        self._open_items()

    def _live(self, item) -> bool:
        return any(self.sentence_text(sentence) for sentence in item.sentences)

    def _facts_and_slots(self):
        by_slot = defaultdict(list)
        for answer in self.writer_facts:
            if answer['item'] is not None:
                by_slot[(answer['fact'], answer['item'])].append(answer)
        self.slots = []
        for fact in self.template.facts:
            if fact['scope'] == 'note':
                items = ['']
            else:  # every live item is a finding, but an item made for a note fact's answer (it holds his answer only:
                # D622 took `move` out of the note's acts, the one way another sentence could enter it)
                items = [item.id for item in self.sections.get(fact['section'], ())
                         if self._live(item) and item.origin != 'answer']
            for item_id in items:
                slot = (fact['key'], item_id)
                answers = by_slot.get(slot, [])
                state = self._slot_state(fact, item_id, answers)
                self.slots.append({'slot': slot, 'fact': fact, 'item': item_id, 'answers': answers, **state})

    def _slot_state(self, fact, item_id, answers) -> dict:
        doctor = self.doctor_answers.get((fact['key'], item_id))
        choices = [ANSWER_TYPED]
        if fact['label']:
            # FID2R-1 and FID2R-2 of round 2: a fixed line is offered only where it can read true, and which can is the
            # template's data (@3's answers, its reviewer's judgment); a @1 or @2 record names none and takes both
            offered = fact['answers']
            choices += [answer for answer in (ANSWER_NOT_DONE, ANSWER_NOT_APPLICABLE)
                        if offered is None or answer in offered]
        if (fact['key'] == SEDATION_TIME and self.template.sedation_line and len(answers) == 1
                and answers[0]['status'] == 'not_dictated'):
            choices.append(ANSWER_ELSEWHERE)
        if doctor is not None and doctor[1] == ANSWER_TYPED and self.find_sentence(f't{doctor[0]}') is None:
            doctor = None  # his typed answer was deleted: the question is asked again
        if doctor is not None:
            return {'state': 'answered', 'reason': doctor[1], 'choices': choices, 'doctor': doctor}
        if not answers:
            return {'state': 'open', 'reason': 'not_checked', 'choices': choices}
        if len(answers) > 1:
            return {'state': 'open', 'reason': 'answered_twice', 'choices': choices}
        answer = answers[0]
        if answer['status'] in ('dictated', 'not_applicable'):
            if not answer['runs'] or any(run is None for run in answer['runs']):
                # lane B's B6o (D906 (2)): in a labelled answer a source located nowhere is one whose labels failed - its
                # words may well have been said: its flag names both readings, never 'Not found in your dictation'
                reason = 'fact_labels' if self.labelled and answer['runs'] else 'fact_not_found'
                return {'state': 'open', 'reason': reason, 'choices': choices}
            if answer['status'] == 'not_applicable':
                if not fact['applies']:
                    return {'state': 'open', 'reason': 'not_applicable_refused', 'choices': choices}
                return {'state': 'resolved', 'reason': 'not_applicable', 'choices': choices}
            positions = set().union(*answer['runs'])
            if any(p not in self.printed for p in positions):
                return {'state': 'open', 'reason': 'fact_not_in_note', 'choices': choices}
            scope = self._scope_sentences(fact, item_id)
            if any(not scope.intersection(self.printed[p]) for p in positions):
                return {'state': 'open', 'reason': 'found_elsewhere', 'choices': choices}
            return {'state': 'resolved', 'reason': 'dictated', 'choices': choices}
        return {'state': 'open', 'reason': answer['status'], 'choices': choices}

    def _scope_sentences(self, fact, item_id) -> set:
        if fact['scope'] == 'note':
            return {s.id for item in self.sections.get(fact['section'], ()) for s in item.sentences}
        found = self.find_item(item_id)
        return {s.id for s in found[2].sentences} if found else set()

    def _fixed_line(self, fact, answer) -> str:
        if answer == ANSWER_NOT_DONE:
            return f"{fact['label']}: not done."
        if answer == ANSWER_NOT_APPLICABLE:
            return f"{fact['label']}: not applicable."
        if answer == ANSWER_ELSEWHERE:
            return self.template.sedation_line
        return ''

    def _compose(self):
        template = self.template
        lines_of_item = defaultdict(list)    # finding facts' fixed lines, in the order he answered
        lines_of_section = defaultdict(list)  # note facts' fixed lines
        for slot in sorted((s for s in self.slots if s['state'] == 'answered'), key=lambda s: s['doctor'][0]):
            line = self._fixed_line(slot['fact'], slot['doctor'][1])
            if not line:
                continue
            if slot['item']:
                lines_of_item[slot['item']].append((slot['slot'], line))
            else:
                lines_of_section[slot['fact']['section']].append((slot['slot'], line))
        sections, self.section_printed, self.row_number = [], {}, {}
        self.fixed_lines, self.fixed_line_of, context = [], {}, []
        self.table_rows = []
        strong_count = 0
        for section in template.sections:
            key, blocks, columns = section['key'], [], section['columns']
            for item in self.sections[key]:
                # a row's cells name their column (lane R reads a row's cells by it, note_document.row_cells); a cell
                # printing a bold run names it (D958: cell_strong, the one place that decides it - note_document STRONG)
                parts = []
                for sentence in item.sentences:
                    part = {'kind': sentence.kind, 'id': sentence.id, 'text': self.sentence_text(sentence),
                            **({'column': sentence.column} if item.row else {})}
                    strong = self.cell_strong(sentence, item) if item.row else None
                    if strong is not None and part['text']:
                        part['strong'] = list(strong)
                        strong_count += 1
                    parts.append(part)
                parts = [part for part in parts if part['text']]
                if parts:
                    parts += [{'kind': 'fixed', 'id': f'{slot[0]}:{slot[1]}', 'text': line}
                              for slot, line in lines_of_item.get(item.id, ())]
                    block = {'item': item.id, 'parts': parts}
                    if item.row:  # BP-11: one line of its cells, each column's text in column order, with its title
                        given = [part['column'] for part in parts]
                        if len(given) != len(set(given)):
                            # one cell a column (Evaluation._one_cell_a_column): what prints as one cell is one sentence
                            # to every check, so a row whose column two sentences print in is never composed
                            raise Unreadable('composition')
                        texts = note_document.row_cells([column for column, _ in columns], parts)
                        runs = {part['column']: part['strong'] for part in parts if 'strong' in part}
                        block.update(row=True, cells=[{'column': column, 'title': title, 'text': cell,
                                                       'strong': list(runs.get(column, []))}
                                                      for (column, title), cell in zip(columns, texts)])
                        self.row_number[item.id] = 1 + sum(1 for each in blocks if each.get('row'))
                        # BP-10: the row as the check reads it and the note prints it - its one line; and its cells,
                        # (title, words) in column order as its table holds them, which the check is sent (CELL-4)
                        self.table_rows.append({'id': item.id, 'text': printed_sentences(block), 'section': key,
                                                'cells': [(cell['title'], cell['text']) for cell in block['cells']]})
                    blocks.append(block)
            for slot, line in lines_of_section.get(key, ()):
                blocks.append({'item': '', 'parts': [{'kind': 'fixed', 'id': f'{slot[0]}:', 'text': line}]})
            self.section_printed[key] = bool(blocks)
            if not blocks and section['required'] and (self.gap_answers.get(key) or (None, None))[1] == LEAVE_OUT:
                blocks.append({'item': '', 'parts': [{'kind': 'not_documented', 'id': key, 'text': NOT_DOCUMENTED}]})
            # D609: every fixed line he chose (a question's one-click answer, V1-D-26's line, a gap's "Not documented."),
            # by the id of the act that made it, and the note's own text without them - what a check is of
            for block in blocks:
                # the words as the check reads them - never whether a sentence was dictated or typed (LCA-4 of repair 4's
                # attack: an Edit that changes no word asks for no second check)
                words = [part['text'] for part in block['parts'] if part['kind'] in (DICTATED, TYPED)]
                if words:  # LC4-3 (round 4): a block of fixed lines alone is no text of the note - a line taken out or
                    context.append([key, words])  # put back changes the lines, never the text they are checked against
                # LC1-A (repair 3's attack): where a line stands is part of what was checked - the sentences of its
                # item (a finding's line) or its section alone (a note question's line, "Not documented.")
                anchor = hashlib.sha256(json.dumps([key, words], separators=(',', ':'), ensure_ascii=False)
                                        .encode('utf-8')).hexdigest()[:32]
                for part in block['parts']:
                    if part['kind'] == 'fixed':
                        line_id = f"fact:{part['id']}"
                    elif part['kind'] == 'not_documented':
                        line_id = f'gap:{key}'
                    else:
                        continue
                    self.fixed_line_of[part['id']] = line_id
                    # `item`: the finding a finding's line stands under ('' for a section's line), which its must-act
                    # item names (D619 (2): two items on one line text are told apart by their finding)
                    self.fixed_lines.append({'id': line_id, 'text': part['text'], 'section': key, 'anchor': anchor,
                                             'item': block['item']})
            # a numbered section numbers its items that hold a sentence; a fixed line alone (a note question's one-click
            # answer, "Not documented.") prints as the line its button showed, with no number (the attack's F1)
            counted = 0
            for block in blocks:
                if section['shape'] == 'numbered' and any(part['kind'] in (DICTATED, TYPED) for part in block['parts']):
                    counted += 1
                    block['number'] = counted
                else:
                    block['number'] = None
            if blocks:
                composed = {
                    'key': key, 'title': section['title'], 'heading': section['title'].upper(),
                    'shape': section['shape'], 'blocks': blocks,
                    # lane R's composition contract (note_document; DICT-R-1): each block above is one printed item,
                    # its parts that item's blocks - a sentence (dictated or typed) or a fixed line - with their ids,
                    # which lane R never prints and the review's lines name; a table's row says so, and each of its
                    # blocks names its column
                    'items': [{'item': block['item'], **({'row': True} if block.get('row') else {}), 'blocks': [
                        {'kind': note_document.SENTENCE if part['kind'] in (DICTATED, TYPED) else note_document.FIXED,
                         'text': part['text'], 'id': part['id'],
                         **({'column': part['column']} if 'column' in part else {}),
                         **({'strong': list(part['strong'])} if 'strong' in part else {})} for part in block['parts']],
                        **({'numbered': False} if section['shape'] == 'numbered' and block['number'] is None else {})}
                        for block in blocks]}
                if section['shape'] == TABLE:  # lane R's table: its columns (its rows are its first items, above)
                    composed['columns'] = [{'key': column, 'title': title} for column, title in columns]
                sections.append(composed)
        self.line_context = hashlib.sha256(json.dumps(context, separators=(',', ':'), ensure_ascii=False)
                                           .encode('utf-8')).hexdigest()
        # DICT-R-1: the lines as lane R reads them - `text` is the value a line prints after its label. Both identity
        # lines and the required header lines are always there, an unset value shown empty (a must-act item until it is
        # set: the page shows it with its [Edit]); an optional line with no value is left out, as lane R requires
        identity = [{'key': key, 'label': label, 'text': self._field_shown(key)} for key, label in IDENTITY_FIELDS]
        header = [{'key': key, 'label': label, 'text': self._field_shown(key)} for key, label in HEADER_FIELDS
                  if key in REQUIRED_FIELDS or self._field_shown(key)]
        # the clinician line (lane R's key 'endoscopist': the name to print, V1-D-3) under the template's own label
        header.append({'key': 'endoscopist', 'label': template.clinician_label, 'text': self.name_to_print})
        if self._field_shown(REFERRING_FIELD[0]):
            header.append({'key': REFERRING_FIELD[0], 'label': REFERRING_FIELD[1],
                           'text': self._field_shown(REFERRING_FIELD[0])})
        service = self.typed.get('date_of_service', '')
        composition = {
            'schema': 'note-composition@1',
            'template': {'id': template.id, 'version': template.version, 'title': template.title,
                         'print_title': template.print_title},
            'print_title': template.print_title, 'practice_name': self.practice_name,
            'identity_lines': identity, 'header_lines': header, 'sections': sections,
            'service_date': service if not field_problem('date_of_service', service) else '',
            'insurance': self.typed.get('insurance', ''), 'name_to_print': self.name_to_print,
        }
        # DICT-R-2 and DICT-R-3: the shown text is lane R's own lines - the identity lines, then exactly the coding
        # text's lines above its signature line - laid out by the function the coding text is printed by; laid out
        # here without the printable rule, so a draft holding a must-act item is still shown as it would print
        try:
            self.shown_lines = note_text.shown_lines(composition, strict=False)
        except note_document.NotPrintable:
            raise Unreadable('composition') from None
        self.text = '\n'.join(line.text for line in self.shown_lines)
        # D958: what is signed - the shown text, and its bold runs when a cell prints one (note_text.digest, the ONE
        # digest the page and Sign compare); the shown text's own sha256 for a note with none, as before
        self.sha256 = note_text.digest(self.shown_lines)
        self.strong_count = strong_count
        composition.update({'lines': [line.text for line in self.shown_lines if line.kind != note_text.IDENTITY],
                            'text': self.text, 'sha256': self.sha256})
        self.composition = composition

    def _field_shown(self, key) -> str:
        value = self.typed.get(key, '')
        if key in DATE_FIELDS and not field_problem(key, value):
            return date_text(value)
        return value if isinstance(value, str) else ''

    def _open_items(self):
        template, opened = self.template, []
        fit = self.answer['template_fit']
        better = better_template(fit, template.id)
        if better and better in self.other_templates:
            self.fit = {'fits': False, 'better_template': better, 'misfit': True, 'kind': 'other',
                        'sentence': MISFIT_OTHER.format(other=self.other_templates[better], title=template.print_title)}
        elif misfit(fit, template.id):
            self.fit = {'fits': False, 'better_template': '', 'misfit': True, 'kind': 'none',
                        'sentence': MISFIT_NONE.format(title=template.print_title)}
        else:
            self.fit = {'fits': True, 'better_template': '', 'misfit': False, 'kind': '', 'sentence': ''}
        if self.fit['misfit']:
            opened.append({'id': 'fit', 'kind': 'fit', 'reason': self.fit['kind']})
        problem = name_to_print_problem(self.name_to_print, self.username)
        if problem:
            opened.append({'id': 'name_to_print', 'kind': 'name_to_print', 'reason': problem})
        for key in FIELDS:
            problem = field_problem(key, self.typed.get(key, ''))
            if problem:
                opened.append({'id': f'field:{key}', 'kind': 'typed_field', 'field': key, 'reason': problem})
        letterhead = self.practice_name
        if not isinstance(letterhead, str) or not letterhead.strip() or unprintable(letterhead) or \
                physician_pdf.blank(letterhead) or note_document.printable_problem(letterhead) is not None:
            opened.append({'id': 'practice_name', 'kind': 'practice_name', 'reason': 'unprintable'})
        if not self.composition['sections']:  # lane R prints no note without a section: a must-act, never a 503 at Sign
            opened.append({'id': 'empty_note', 'kind': 'empty_note'})
        template_texts = [template.print_title] + [s['heading'] for s in self.composition['sections']]
        template_texts += [p['text'] for s in self.composition['sections'] for b in s['blocks']
                           for p in b['parts'] if p['kind'] in ('fixed', 'not_documented')]
        # each column title a table prints over its rows (its header)
        template_texts += [column['title'] for s in self.composition['sections']
                           if any(b.get('row') for b in s['blocks']) for column in s['columns']]
        bad = next((name for name in (unprintable(text) for text in template_texts) if name), '')
        if bad:
            opened.append({'id': 'template_text', 'kind': 'template_text', 'character': bad})
        for key in template.section_keys:
            for item in self.sections[key]:
                for sentence in item.sentences:
                    text = self.sentence_text(sentence)
                    if sentence.kind == DICTATED:
                        if any(run is None for run in sentence.sources):
                            # the lead's D885 (2): a sentence whose every unlocated source is NOT PINNED says so
                            # lane B's B6m (D896 Q3, R14-WORDS-2): one whose words were said where another row's were
                            mark = self._unpinned(sentence)
                            opened.append({'id': f'n2:{sentence.id}', 'kind': 'not_found', 'sentence': sentence.id,
                                           **({mark: True} if mark else {})})
                        if self._joined(sentence):
                            opened.append({'id': f'n15:{sentence.id}', 'kind': 'joined', 'sentence': sentence.id})
                    name = unprintable(text) if text else ''
                    if name:
                        opened.append({'id': f'n11:{sentence.id}', 'kind': 'unprintable', 'sentence': sentence.id,
                                       'character': name})
                    elif text and item.row and sentence.column:  # LOSS-3: a word its column cannot hold
                        columns = [column for column, _ in template.section[key]['columns']]
                        word = note_pdf.too_wide(text, len(columns), columns.index(sentence.column))
                        if word:
                            opened.append({'id': f'wide:{sentence.id}', 'kind': 'too_wide', 'sentence': sentence.id,
                                           'word': word})
        twice = [p for p in sorted(self.printed) if len(self.printed[p]) > 1]
        group = []
        for position in twice + [None]:
            if group and (position is None or position != group[-1] + 1
                          or self.printed[position] != self.printed[group[-1]]):
                opened.append({'id': f'n6:{group[0]}:{group[-1] + 1}', 'kind': 'used_twice', 'start': group[0],
                               'end': group[-1] + 1, 'sentences': list(self.printed[group[0]])})
                group = []
            if position is not None:
                group.append(position)
        for question in self.questions:  # D828 (2): a segment question, while he has not answered it as it reads
            if question['open']:
                spoken = sorted(position for k in question['segments'] for position in question['words'][k])
                opened.append({'id': question['id'], 'kind': QUESTION, 'question': question['question'],
                               'rows': list(question['rows']), 'segments': list(question['segments']),
                               'positions': list(question['asked']), 'reasons': list(question['reasons']),
                               # the page draws its segments' words, the left-out ones marked (as a row item's part)
                               'start': spoken[0] if spoken else 0, 'end': spoken[-1] + 1 if spoken else 0,
                               'left_out': list(question['asked']), 'text': '\n'.join(question['lines']),
                               'marks': [f'flag:{reason}' for reason in question['reasons']] + list(question['marks']),
                               'not_checked': question['not_checked'], 'key': question['key'],
                               'sentences': [sentence.id for row in question['rows'] for sentence in
                                             (self.find_item(row) or (None, None, Item('', '', [])))[2].sentences
                                             if sentence.kind == DICTATED]})
        for run in self.runs:  # D828 (3): words his act took out and did not decide, asked again
            if run['open']:
                opened.append({'id': run['id'], 'kind': RUN, 'klass': run['klass'], 'positions': list(run['positions']),
                               'offers': list(run['offers']), 'key': run['key'], 'not_checked': run['not_checked'],
                               'sentences': []})
        for rows_ in self._stretch_groups():  # D805 (e), D811 (1): one item a marked row, its group's rows one item
            opened.append({'id': f"{STRETCH}:{'+'.join(rows_)}", 'kind': STRETCH, 'rows': list(rows_),
                           'sentences': [sentence.id for row in rows_ for sentence in self.stretches[row]['item'].sentences
                                         if sentence.kind == DICTATED],
                           # the words it carries: its rows' values said where their cells claim nothing (D811 (2))
                           'positions': sorted(position for position, row in self.traced.items() if row in rows_)})
        for part, state in self.part_states.items():  # D811 (2): a row item, while he has not answered it as it reads
            if state['open']:
                opened.append({'id': part, 'kind': LEFT_OUT, 'part': part, 'row': state['row'],
                               'section': state['section'], 'start': state['start'], 'end': state['end'],
                               'positions': list(state['undecided']), 'left_out': list(state['left']),
                               'carried': list(state['carried']), 'marks': list(state['marks']),
                               'text': state['text'], 'sentences': list(state['sentences']),
                               'delete_says': self._delete_says(state)})
        for section in template.sections:
            key = section['key']
            if section['required'] and not self.section_printed[key] and \
                    (self.gap_answers.get(key) or (None, None))[1] != LEAVE_OUT:
                opened.append({'id': f'gap:{key}', 'kind': 'gap', 'section': key})
        for entry in sorted(self.entries, key=lambda each: each.key):
            # D811 (2): words a row item answers are no item of their own
            if entry.decision is None and (entry.listed or entry.used) and entry.key not in self.absorbed:
                opened.append({'id': f'entry:{entry.id}', 'kind': 'entry', 'entry': entry.id,
                               'used': bool(entry.used)})
                kept = self._kept_readings(entry)  # lane B's B6p (the lead's D912 P1, B6o's Left (a)): its card names them
                if kept:
                    opened[-1]['kept_readings'] = kept
        for writer in self.aside_failed:  # lane B's B6p (the lead's D912 P1): each asked until his answer to it
            if writer['id'] not in self.kept_asides:
                opened.append({'id': f"{ASIDE}:{writer['id']}", 'kind': ASIDE, 'entry': writer['id']})
        for slot in self.slots:
            if slot['state'] == 'open':
                opened.append({'id': f"fact:{slot['fact']['key']}:{slot['item']}", 'kind': 'flag',
                               'fact': slot['fact']['key'], 'item': slot['item'], 'reason': slot['reason']})
        self.line_check = self._line_check()
        opened += self.line_check['open']
        opened += self._table_check_items()
        self.open = opened

    @property
    def table_checking(self) -> bool:
        """Lane B's B6k: whether the table check of this table note is still out - its job queued or running, no record
        yet: Sign and every act of his wait for it (dictation.views_note; lane B's B6l, D893 P2)."""
        return self.by_eye and self.table_check is None and self.table_check_job == 'checking'

    def _table_check_items(self) -> list:
        """Lane B's B6k (the owner's D889): the table check's must-act items (see TABLE_CHECK) - the check still out (one
        item, no answer: Sign waits); a check not made, or whose job ended with no record (`table_check_job` 'ended'):
        one row item for each row of the writer's the note prints, until his Keep the row of it; a check made: one row item
        for each row holding a cell whose dispute would change what prints (other words, or none) and that no referee
        answer gave the writer's copy - until his Keep the row of it, his Edit, Delete or Type it of THAT cell, or his
        Delete of THAT row. Lane B's B6m (the lead's D896 Q1, round 14's R14-WORDS-1): an item is answered ONLY by an act
        that names it, read by the act's own kind and address (named_cells, deleted_rows, kept_check_rows) - never
        inferred from a cell's words changing: a used entry's Leave it out, a used-twice item's Keep it in another place,
        a Keep as your own of the cell's not-found item change them too, each answering its own card's item. A row the
        note does not print (every word of it taken out) has no item - none of it can be signed; nothing answered it, so
        it is asked again the moment the row prints. A draft with no check (written before B6k) has none."""
        if not self.by_eye or not any(section['shape'] == TABLE for section in self.template.sections):
            return []
        check = self.table_check
        if check is None and self.table_check_job == 'checking':
            return [{'id': TABLE_CHECKING, 'kind': TABLE_CHECKING}]
        if check is None and self.table_check_job != 'ended':
            return []
        edit = self.table_check_edit if check is not None else 0
        writers = {item_id for ids in self.original_items.values() for item_id in ids}
        rows = [row for row in self.table_rows if row['id'] in writers]
        out = []

        def item(row, state, disputes):
            return {'id': f"row:{row['id']}", 'kind': 'row', 'row': row['id'], 'text': row['text'],
                    'section': row['section'], 'check': edit, 'table_check': state, 'disputes': disputes,
                    'verdict': UNCHECKED, 'quote': '', 'source': '', 'quote_in_note': True}
        if check is None or check['state'] == TABLE_NOT_CHECKED or not self.table_check_first:
            # lane B's B6l (the lead's D893 P2): a record an act of his precedes (an older log, or one written by hand:
            # his acts wait for the check since B6l) is read FAIL-CLOSED - every printed row his to check, no pin applied
            return [item(row, TABLE_NOT_CHECKED, []) for row in rows if (row['id'], edit) not in self.kept_check_rows]
        by_row = defaultdict(list)
        for dispute in check['disputes']:
            if dispute['answer'] == WRITER_COPY:
                continue  # the writer's copy: nothing changes
            if self._same_words(dispute) and (dispute['answer'] != CHECKER_COPY
                                              or self.repinned.get(dispute['sentence']) == tuple(dispute['heard'])):
                continue  # the same words (loose_surface): unsure or no answer changes nothing printed; the checker's
                #           copy pinned - only the marks move. One the pin could not take is asked (B6l, D893 P2)
            if self.named_cells.get(dispute['sentence'], 0) > edit or self.deleted_rows.get(dispute['item'], 0) > edit:
                continue  # B6m (D896 Q1): his Edit, Delete or Type it of THAT cell, or his Delete of THAT row, answered it
            by_row[dispute['item']].append(dispute)
        return [item(row, DISPUTED, by_row[row['id']]) for row in rows
                if by_row.get(row['id']) and (row['id'], edit) not in self.kept_check_rows]

    def _line_check(self) -> dict:
        """D609: where the check of the fixed lines stands. `none`: the note holds no fixed line. `done`: the latest
        check of this note's own text (the line_context it recorded) covers every fixed line it holds now, each line
        known for that by its id, its exact text and where it stands (its anchor: its item's sentences, or its section;
        LC1-A of repair 3's attack); else `checking` while a check is out, or `needed` (Sign asks for one first: a line
        added, changed or moved since, or an edit of the note's text, is not covered).

        Open, whatever the state - D619 (1), the lead's decision after round 4 (LC4-1 = SIGN4-1): a contradiction a
        check found belongs to the LINE, its id and exact text, never to its surroundings. Once any check of this draft
        found a line contradicted it is a must-act item, the latest such finding quoted, whenever the line is in the note
        - until he answers that latest finding Keep the line, or takes the line out (Remove it). No edit anywhere (the
        line's own item included: an Edit, a Delete, Type it on another of its questions, Put it back, Leave it out,
        Keep it in, any one-click answer), no later check that agrees, and no return to an earlier text clears it: none
        of them is his answer to the finding. And, once covered, each line that latest check could not judge.

        D619 (2) (SIGN4-2, SIGN4-3, LC4-2): each open entry names the finding its line stands under (`item`), and a
        contradiction quoted from the note says whether that quote is still in the note as it stands (`quote_in_note`).

        BP-10 (the lead's D777; BUILD-PLAN 3.6): the check reads each table row too, and is `done` only when that latest
        check covers every line and every row the note prints now - a row known for that by its id and its exact text
        (its one line), so an edit of the row asks for the check again. A finding of a row (`doubted`) belongs to that id
        and exact text: a must-act item whenever the row reads so, until his Keep the row of that finding - an edit of
        the row is an answer to it, a return to that text asks it again - and, once covered, each row that latest check
        could not judge (a Keep of an older finding never answers it). `lines` counts every line the check reads: each
        fixed line and each table row."""
        lines, rows = self.fixed_lines, self.checked_rows  # D833 (B): by eye, no row - the fixed lines alone
        if not lines and not rows:
            return {'state': 'none', 'lines': 0, 'checked': 0, 'open': []}

        def current(line):  # what makes a check CURRENT for Sign: the line's id, its exact text and where it stands
            return line['id'], line['text'], line['anchor']

        def own(line):  # what a found contradiction belongs to: the line itself, its id and exact text
            return line['id'], line['text']
        result = next((check for check in reversed(self.line_checks) if check['context'] == self.line_context), None)
        verdicts = {current(verdict): verdict for verdict in result['lines']} if result else {}
        row_verdicts = {own(verdict): verdict for verdict in result['rows']} if result else {}  # a row: its id and text
        found, found_rows = {}, {}
        for check in self.line_checks:  # in the order appended: a later finding of a line replaces an earlier one
            for verdict in check['lines']:
                if verdict['verdict'] == CONTRADICTED:
                    found[own(verdict)] = (check, verdict)
            for verdict in check['rows']:
                if verdict['verdict'] == DOUBTED:
                    found_rows[own(verdict)] = (check, verdict)
        checked = sum(1 for line in lines if current(line) in verdicts) + sum(1 for row in rows
                                                                               if own(row) in row_verdicts)
        total = len(lines) + len(rows)
        if self.label_mode is not None:
            # R5-READS-2, D828 (4): the content question of every segment question asking words is part of what a
            # check covers - its rows' lines and its words as asked - so a question that changed since (an act of his
            # that changed what it asks) makes Sign's first step a check again
            asked_now = [(question['said'], tuple(question['asked'])) for question in self.questions if question['asked']]
            covered = {(verdict['text'], tuple(verdict['left_out'])) for verdict in result['parts']} if result else set()
            total += len(asked_now)
            checked += sum(1 for each in asked_now if each in covered)
        # each item's line as the note prints it - the one reader of "in the note" (printed_lines; LCA-3, R5-LC-2)
        printed = printed_lines(self.composition)
        opened = []
        for line in lines:
            # the latest contradiction found, then the latest check's own "could not be checked": the first of the two his
            # Keep has not answered is the item (LCA-1 of repair 4's attack: a Keep of an older finding never answers a
            # later check that could not judge the line - D609: every line such a check leaves is his to confirm)
            asked = [found[own(line)]] if own(line) in found else []
            if current(line) in verdicts and verdicts[current(line)]['verdict'] == UNCHECKED and checked == total:
                asked.append((result, verdicts[current(line)]))
            check, verdict = next(((check, verdict) for check, verdict in asked
                                   if (line['id'], line['text'], check['edit']) not in self.kept_lines), (None, None))
            if check is None:
                continue
            in_note = verdict['source'] != 'note' or any(verdict['quote'] in text for text in printed)
            opened.append({'id': f"line:{line['id']}", 'kind': 'line', 'line': line['id'], 'text': line['text'],
                           'section': line['section'], 'item': line['item'], 'verdict': verdict['verdict'],
                           'quote': verdict['quote'], 'source': verdict['source'], 'quote_in_note': in_note,
                           'check': check['edit']})
        for row in rows:  # BP-10: the latest finding of the row as it reads, then the latest check's "could not check"
            asked = [found_rows[own(row)]] if own(row) in found_rows else []
            if own(row) in row_verdicts and row_verdicts[own(row)]['verdict'] == UNCHECKED and checked == total:
                asked.append((result, row_verdicts[own(row)]))
            check, verdict = next(((check, verdict) for check, verdict in asked
                                   if (row['id'], row['text'], check['edit']) not in self.kept_rows), (None, None))
            if check is None:
                continue
            in_note = verdict['source'] != 'note' or any(verdict['quote'] in text for text in printed)
            opened.append({'id': f"row:{row['id']}", 'kind': 'row', 'row': row['id'], 'text': row['text'],
                           'section': row['section'], 'verdict': verdict['verdict'], 'quote': verdict['quote'],
                           'source': verdict['source'], 'quote_in_note': in_note, 'check': check['edit']})
        state = 'done' if checked == total else 'checking' if self.checking else 'needed'
        return {'state': state, 'lines': total, 'checked': checked, 'open': opened}

    def _unpinned(self, sentence) -> str:
        """The N2 item's true words for a sentence a source of which prints nothing: lane B's B6o (the lead's D906 (2)) -
        'labels' in a labelled table answer read by eye, where a source prints nothing ONLY when its tags are not valid
        (_claim: never a copy chosen by its surface), the card naming every such source's two readings (_readings) - a
        merged cell's every one, whatever else was said of it (R15-WORDS-2's class: never 'Not found in your dictation'
        for words that were said); the lead's D885 (2) - 'not_pinned' in an untagged table draft (note-answer@2) whose
        every such source is said more than once (_not_pinned); else '' (N2's own words: a source said nowhere)."""
        if self.labelled:
            return 'labels'
        if self._not_pinned(sentence):
            return 'not_pinned'
        return ''

    def _not_pinned(self, sentence) -> bool:
        """The lead's D885 (2) (lane B's B6j): whether every source of ``sentence`` that prints nothing is NOT PINNED -
        its words said more than once in the segment it names - while a table note's rows are checked by eye; its N2
        item then says so (SENTENCE_MARKS['not_pinned']), which is true of every input that makes it. A source said
        nowhere keeps N2's own words."""
        unlocated = [source for source, run in zip(sentence.raw_sources, sentence.sources) if run is None]
        # lane B's B6l (the lead's D893 P1, R13-WORDS-5): counted by the surface, as the claim located them
        return self.by_eye and bool(unlocated) and all(len(self._occurrences(source)) > 1 for source in unlocated)

    def _joined(self, sentence) -> bool:
        """N15: the sentence's printed words, in transcript order, are one run, skipping only words on the list; and its
        located sources come in transcript order. A table's cell (D792 (2), the lead's, after B1's second refutation):
        the words it prints are ONE run of the transcript - every word between its first and its last is one it prints,
        or (D796 (2), the lead's) a word the writer SET ASIDE that no other sentence claims or claimed and no act took
        out (_set_aside_between: its own must-act entry until he decides it); any other (another sentence's word, now
        or once, one an edit took out, one no sentence and no set-aside entry claims) breaks the run, so no act on
        another sentence can release it. A cell prints in transcript order, so the order of its sources is no test
        (_one_cell_a_column merges a column's cells in the writer's order)."""
        positions = sorted(sentence.positions)
        if sentence.column:
            own = set(positions)
            # D828 (3): words he put back himself - an opener at the head of the rows it opens - stand where his answer
            # put them, named by its button; the run is the rest of the cell's words
            core = sorted(own - self.placed) if self.label_mode is not None else positions
            return any(not self._set_aside_between(position, sentence)
                       for position in range(core[0], core[-1] + 1) if position not in own) \
                if core else False
        for low, high in zip(positions, positions[1:]):
            if any(between in self.printed for between in range(low + 1, high)):
                return True
        last = -1
        for run in sentence.sources:
            if run is None:
                continue
            if min(run) <= last:
                return True
            last = max(run)
        return False

    def _set_aside_between(self, position, cell) -> bool:
        """D796 (2): whether a word between ``cell``'s words leaves its run whole - a word the writer set aside (a
        set-aside entry holds it: his to decide, a must-act entry until he does), that no sentence prints now, that no
        edit took out of a sentence, and that no sentence but this cell claimed in the draft. Any other
        word between breaks the run (MERGE-1's rule). Positions only."""
        if position in self.printed or position in self.taken:
            return False
        claims = self.claims.get(position, ())
        own = sum(1 for run in cell.sources if run is not None and position in run)
        return 'a' in claims and claims.count('s') <= own

    # --- what the page and the sign check read
    def choices(self, entry) -> list:
        """The choices of an undecided entry, in the page's order (V1-D-20 point 2); none for words a row item answers
        (the lead's D811 (2): no one-by-one answer inside it)."""
        if entry.decision is not None or not (entry.listed or entry.used) or entry.key in self.absorbed:
            return []
        out = []
        if entry.offers or not entry.listed:
            out.append(PUT_BACK)
        # the lead's D885 (3) (lane B's B6j, after round 12's R12-VIEW-1): ONE Leave it out however many places a used
        # entry's words print in - its label names every one of them (choice_labels), its press takes the words out of
        # each (_apply_decision: release 4.2's act); B6i's Leave it out of each place is never offered
        out.append(LEAVE_OUT)  # D800 (1): no Keep this one, whatever the entry links
        return out

    def _used_places(self, entry) -> list:
        """The sentences and cells that print a used entry's words now, in the note's order - the places its Leave it out
        names (the lead's D885 (3))."""
        own = set(entry.used)
        return [sentence.id for sentence in self.dictated() if own & sentence.positions]

    def _numbering(self) -> dict:
        """Each printed item's number, by its id, as the composition numbers it (_where's "item N")."""
        return {block['item']: block['number'] for section in self.composition['sections']
                for block in section['blocks'] if block['item'] and block['number']}

    def _places(self, sentence_ids) -> list:
        """[(where, its text as it prints now)] of each sentence or cell, as the page's labels name it."""
        numbering, out = self._numbering(), []
        for sentence_id in sentence_ids:
            item, _, sentence = self.find_sentence(sentence_id)
            out.append((self._where(item.section, item.id, numbering, sentence.column if item.row else ''),
                        self.sentence_text(sentence)))
        return out



    def choice_labels(self, entry) -> dict:
        # the lead's D859 (N3) (lane B's B6g, after round 9's R9-WORDS-1, R9-IDEN-1, R9-VIEW-2, R9-GATE-1 - live since
        # release 4.2; D854's W2 made it so while a table note's rows are checked by eye): in EVERY note an entry whose
        # words a sentence or a cell prints never offers 'Keep both' / 'Keep the printed one' - its Leave it out takes
        # those printed words out (_apply_decision), so it is labelled by what its acts do: Keep it in the note, Leave it
        # out (USED_LABELS) - an identifier's keeping its own two, whose keep says whose words they are not (the lead's
        # D862 (L), R10-VIEW-4: its 'Leave out' takes them out as Leave it out does). NO ANSWER IS EVER LABELLED TO KEEP
        # WORDS IT DELETES
        if self.valid_link(entry) and not entry.used:
            return CORRECTION_LABELS
        labels = IDENTIFIER_LABELS if entry.reason == IDENTIFIER else \
            USED_LABELS if entry.used and not entry.listed else CHOICE_LABELS
        # the lead's D885 (3) (lane B's B6j): a used entry's ONE Leave it out names EVERY place it takes the words out of
        # ('Leave it out of Findings, item 1 and Impression, item 1'; an identifier's 'Leave out of Indication and
        # Additional comments'; 'Leave it out of all 3 places: A; B; C'), places named alike told apart by their
        # sentences' words as a used-twice item's choices are (leave_out_label)
        places = self._used_places(entry) if entry.used else []
        if places:
            labels = dict(labels)
            labels[LEAVE_OUT] = leave_out_label(self._places(places), labels[LEAVE_OUT])
        return labels

    @property
    def checked_rows(self) -> list:
        """BP-10's rows a check reads: every printed table row (table_rows) - none while a table note's rows are
        checked by eye (the lead's D833 (B)): its check is then its fixed lines', release 4.2's."""
        return [] if self.by_eye else self.table_rows

    def can_sign(self) -> bool:
        return self.readable and not self.open

    def note_too_long(self):
        """LOSS-2 of B1's refutation: the note would print on more than the PDF's 30 pages (lane R's cap, SPEC 3.8) - a
        must-act item before Sign (OTHER_MARKS' sentence), never a refusal at Sign. Lane N's checks lay out no PDF:
        compose.load counts a table note's pages through lane R (note_pdf.over_cap) and calls this."""
        if self.readable and not any(item['id'] == 'too_long' for item in self.open):
            self.open.append({'id': 'too_long', 'kind': 'too_long'})

    def review(self, *, choose_mode=CHOSEN_BY_DOCTOR, chosen_by=CHOSEN_BY_DOCTOR) -> dict:
        """Everything the review screen draws (lane P), from this state alone; no database id but the sentence, item
        and entry ids the acts name. Lane B's B2 (BUILD-PLAN 4.4): `note_type` names the type the note is written in
        and how it was chosen - ``choose_mode``, the dictation's (doctor or auto), and
        ``chosen_by``, auto only while it is the type Auto's two reads agreed on (dictation.note.compose.chosen_by) -
        and the Sign box names the type of an Auto pick, so nothing is signed before he has seen it ('' for a type he
        chose). B2's repair WT-2 (the lead's D795): the type is named by its PICKER title - the template's own title, as
        the Dictate screen's picker lists it - note_type's `title` and the Sign box's `note_type`, and its printed title
        after it when they differ (the Sign box's `printed_as`, '' when they do not) - compared without case (the lead's
        D800 (3), WT2-CASE-1: "Procedure note" is not "printed as Procedure Note"). A pure evaluation's default is a
        note chosen by hand."""
        if not self.readable:
            return {'readable': False, 'reason': self.reason, 'refusal': REFUSALS['unreadable'], 'open_count': 1,
                    'can_sign': False}
        marks = defaultdict(list)
        for item in self.open:
            for key in ('sentence',):
                if item.get(key):
                    marks[item[key]].append(item['id'])
            for sentence_id in item.get('sentences', ()):
                marks[sentence_id].append(item['id'])
        entry_of = {}
        for listed in self.list_entries:
            listed_id = f"{listed['key'][0]}:{listed['key'][1]}"
            for position in listed['positions']:
                entry_of[position] = listed_id
        transcript = [{'label': label, 'words': [
            {'position': word.position, 'text': word.text, 'printed': word.position in self.printed,
             'entry': entry_of.get(word.position, '')} for word in words]}
            for label, words in zip(self.transcript.labels, self.transcript.segment_words)]
        sections, numbering = [], {}
        for section in self.composition['sections']:
            for block in section['blocks']:
                if block['item'] and block['number']:
                    numbering[block['item']] = block['number']
        location = {}
        printed_blocks = {section['key']: section['blocks'] for section in self.composition['sections']}
        for section in self.template.sections:
            items = []
            for item in self.sections[section['key']]:
                sentences = []
                for sentence in item.sentences:
                    text = self.sentence_text(sentence)
                    location[sentence.id] = (section, item.id, text)
                    shown = {'id': sentence.id, 'kind': sentence.kind, 'origin': sentence.origin, 'text': text,
                             'positions': sorted(sentence.positions), 'kept': sorted(sentence.kept),
                             'held': bool(self.holds.get(sentence.id)), 'held_by': list(self.holds.get(sentence.id, ())),
                             'marks': marks.get(sentence.id, [])}
                    if f'n2:{sentence.id}' in marks.get(sentence.id, []):
                        shown['keep_own_text'] = ' '.join(canonical_text(sentence.writer_text).split())
                    if self.by_eye and sentence.column:
                        # D843 (A) (3)'s key, kept for the page: since the lead's D885 (2) no copy is chosen among, so the
                        # view beside the table tags a row on the copies its cells print and nothing else
                        shown['same_words'] = []
                    sentences.append(shown)
                items.append({'id': item.id, 'origin': item.origin, 'number': numbering.get(item.id),
                              'sentences': sentences})
            sections.append({'key': section['key'], 'title': section['title'], 'required': section['required'],
                             'shape': section['shape'], 'printed': self.section_printed[section['key']],
                             'items': items, 'blocks': printed_blocks.get(section['key'], []),
                             'gap': f"gap:{section['key']}" if any(o['id'] == f"gap:{section['key']}"
                                                                  for o in self.open) else '',
                             'not_documented': not self.section_printed[section['key']] and section['required'] and
                             (self.gap_answers.get(section['key']) or (None, None))[1] == LEAVE_OUT,
                             # D796 (1): a table section names its columns, which his Add a row types into; the
                             # lead's D818 (D): and whether the row-start read of a note holding a row item was not made
                             **({'columns': [{'key': key, 'title': title} for key, title in section['columns']],
                                 'starts_unread': (STARTS_UNREAD_NOTE if self.starts_unread and self.part_states else '')
                                 if self.label_mode is None else
                                 LABELS_UNREAD_NOTE if self.label_mode == UNLABELLED else ''}
                                if section['shape'] == TABLE else {})})
        not_in_note = []
        for listed in self.list_entries:
            entry = listed['entry']
            listed_id = f"{listed['key'][0]}:{listed['key'][1]}"
            # the lead's D811 (2): `within` names the row item whose part holds the words ('' none; B4's naming of the row
            # an entry sat inside is superseded by the row item)
            # the lead's D818 (F), ACTS-R4-5: an entry names the row item it is answered with - the one it is absorbed
            # by (the part of its first word), whatever other part holds its other words; a list entry of his edit, the
            # part holding all of it, or none
            shown = {'id': listed_id, 'start': listed['key'][0], 'end': listed['key'][1],
                     'positions': list(listed['positions']), 'words': self.words_of(listed['positions']),
                     'within': self.absorbed.get(entry.key, '') if entry is not None
                     else self._within(listed['positions'])}
            if entry is None and listed['kind'] == REASKED:  # D828 (3): his act took them out; asked again by an item
                holder = self._asker(listed['positions'])
                shown.update({'kind': EDITED, 'reason': EDITED, 'reason_label': REASON_LABELS[EDITED],
                              'decided': holder is None, 'decision': EDITED if holder is None else '', 'choices': [],
                              'offers': [], 'kept_as': [], 'kept_as_words': '', 'used_positions': [],
                              'within': holder or ''})
            elif entry is None:  # words his own edit took out: decided by that edit
                shown.update({'kind': listed['kind'], 'reason': listed['kind'],
                              'reason_label': REASON_LABELS[listed['kind']], 'decided': True,
                              'decision': listed['kind'], 'choices': [], 'offers': [], 'kept_as': [],
                              'kept_as_words': '', 'used_positions': []})
            else:
                shown.update(self._entry_shown(entry, location))
                part = self.absorbed.get(entry.key)
                if part is not None and entry.decision is None and self.label_mode is not None:
                    # D828 (2): his question's to answer - answered while that question is answered as it reads
                    kept = not any(question['id'] == part and question['open'] for question in self.questions)
                    shown.update(decided=kept, decision=LEAVE_OUT if kept else '', choices=[], offers=[])
                elif part is not None and entry.decision is None:  # D811 (2): his row item's to answer, never his one by one
                    # D818 (F), ACTS-R4-5: answered when every row item holding one of its words is kept
                    holding = {self.part_of[position] for position in entry.listed if position in self.part_of}
                    kept = all(self.part_states.get(each) is not None and not self.part_states[each]['open']
                               for each in holding)
                    shown.update(decided=kept, decision=LEAVE_OUT if kept else '', choices=[], offers=[])
                if self.label_mode == LABELLED and entry.decision is None and self._klass(entry.listed[0]
                                                                                         if entry.listed else -1) \
                        == OPENER_CLASS and part is None:
                    shown['reason_label'] = REASON_LABELS_LABELLED[OPENER_REASON]
            not_in_note.append(shown)
        used_only = [self._entry_shown(entry, location) | {'id': entry.id, 'start': entry.key[0], 'end': entry.key[1],
                                                           'positions': list(entry.used),
                                                           'words': self.words_of(entry.used), 'within': ''}
                     for entry in self.entries if entry.used and not entry.listed and entry.decision is None]
        facts = []
        for slot in self.slots:
            words = ''
            if slot['answers'] and len(slot['answers']) == 1:
                runs = [run for run in slot['answers'][0]['runs'] if run]
                words = self.words_of(set().union(*runs)) if runs else ''
            facts.append({'id': f"fact:{slot['fact']['key']}:{slot['item']}", 'fact': slot['fact']['key'],
                          'item': slot['item'], 'label': slot['fact']['label'], 'question': slot['fact']['ask'],
                          # FID2R-3 of round 2: a finding's fact names its finding ("Findings, item 2"), as its flag does
                          'where': self._where(slot['fact']['section'], slot['item'], numbering) if slot['item'] else '',
                          'state': slot['state'], 'reason': slot['reason'], 'words': words,
                          'missing': missing_shown(slot),  # the model-words item: the writer's words, filtered
                          # FID-2 (the review repair; SPEC 3.6: facts judged dictated are listed with their words,
                          # so a wrong one can be seen): a judged fact offers the question's own answers too, and
                          # the doctor's answer is the one printed
                          'choices': slot['choices'],
                          # D609: the exact line each one-click answer adds, which its button shows
                          'lines': {answer: self._fixed_line(slot['fact'], answer) for answer in slot['choices']
                                    if answer != ANSWER_TYPED},
                          'elsewhere_choice': self.template.sedation_choice
                          if ANSWER_ELSEWHERE in slot['choices'] else '',
                          'elsewhere_line': self.template.sedation_line
                          if ANSWER_ELSEWHERE in slot['choices'] else ''})
        identity = {line['key']: line['text'] for line in self.composition['identity_lines']}
        printed = self.composition['template']['print_title']
        title = self.composition['template']['title'] or printed  # WT-2: the picker's title of the type
        auto = chosen_by == CHOSEN_BY_AUTO
        return {
            'readable': True, 'reason': '',
            'template': dict(self.composition['template']),
            'identity_lines': [line.text for line in self.shown_lines if line.kind == note_text.IDENTITY],
            'header_lines': [line.text for line in self.shown_lines if line.kind in (note_text.TITLE, note_text.HEADER)],
            'lines': self._review_lines(), 'items': self._review_items(numbering),
            'sections': sections, 'transcript': transcript,
            'not_in_note': not_in_note, 'not_in_note_count': len(not_in_note), 'used_and_set_aside': used_only,
            'facts': facts, 'fit': dict(self.fit), 'open': list(self.open), 'open_count': len(self.open),
            # D609: Sign's first step - `needed`, Sign asks for the check of the fixed lines; `checking`, it is out
            'line_check': {key: self.line_check[key] for key in ('state', 'lines', 'checked')},
            'can_sign': self.can_sign(), 'shown_text': self.text, 'shown_sha256': self.sha256,
            'sign_box': {'patient': identity.get('patient', ''), 'date_of_birth': identity.get('date_of_birth', ''),
                         'name_to_print': self.name_to_print, 'note_type': title if auto else '',
                         'printed_as': printed if auto and printed.lower() != title.lower() else ''},
            'note_type': {'title': title, 'print_title': printed,
                          'choose_mode': CHOSEN_BY_AUTO if choose_mode == CHOSEN_BY_AUTO else CHOSEN_BY_DOCTOR,
                          'chosen_by': CHOSEN_BY_AUTO if chosen_by == CHOSEN_BY_AUTO else CHOSEN_BY_DOCTOR},
        }

    def _review_lines(self) -> list:
        """The shown text, line by line, as the page draws it (DICT-R-4): each {kind, text}, the texts joined by LF
        being exactly `shown_text` (N12's text), with what the page's acts need - an identity or typed header line's
        `field` and the typed `value` its [Edit] box starts from; a heading's `section`; a body line's `section` and
        `item`, and on a line of sentences each sentence's `id`, its own `text` and the entries holding it (`held_by`,
        V1-D-20 point 4); on a table's row line (kind `row`, BP-11) its `cells`, one per column in column order, each
        {column, title, text ('' for a cell he said nothing in), sentences: [{id, text, held_by}]} - the grid the page
        draws, whose cells' line note_document.printed_row prints. Nothing on a line is drawn but its text."""
        lines = []
        for line in self.shown_lines:
            # every line carries every key ('' or [] where it has none), so lane A's contract holds the shape strictly
            shown = {'kind': line.kind, 'text': line.text, 'field': '', 'value': '', 'section': '', 'item': '',
                     'sentences': [], 'fixed': '', 'cells': []}
            if line.kind in (note_text.IDENTITY, note_text.HEADER) and line.key in FIELDS:
                value = self.typed.get(line.key, '')
                shown.update({'field': line.key, 'value': value if isinstance(value, str) else ''})
            elif line.kind == note_text.HEADING:
                shown['section'] = line.key
            elif line.section >= 0:
                section = self.composition['sections'][line.section]
                item = section['items'][line.item]
                shown.update({'section': section['key'], 'item': item['item']})
                if line.kind == note_document.SENTENCE:
                    shown['sentences'] = [{'id': item['blocks'][index]['id'], 'text': item['blocks'][index]['text'],
                                           'held_by': list(self.holds.get(item['blocks'][index]['id'], ()))}
                                          for index in line.blocks]
                elif line.kind == note_document.FIXED and line.blocks:
                    # D609: a fixed line he chose is marked, by the id of the act that made it
                    shown['fixed'] = self.fixed_line_of.get(item['blocks'][line.blocks[0]]['id'], '')
                elif line.kind == note_text.ROW:
                    block = section['blocks'][line.item]  # the row's block: composition items are its blocks, in order
                    shown['cells'] = [{'column': cell['column'], 'title': cell['title'], 'text': cell['text'],
                                       'strong': list(cell.get('strong', [])),  # D958: [] or [i, j], what is drawn bold
                                       'sentences': [{'id': part['id'], 'text': part['text'],
                                                      'held_by': list(self.holds.get(part['id'], ()))}
                                                     for part in block['parts']
                                                     if part.get('column') == cell['column']]}
                                      for cell in block['cells']]
            lines.append(shown)
        return lines

    # --- D805, the anchored row rule after the acts
    def _row_line(self, section, item, extra=None) -> str:
        """The row's one line (BP-11: note_document.printed_row, as _compose prints it) from its cells as they print now;
        with ``extra`` ({sentence id: positions}), as they would print with those words claimed too."""
        parts = []
        for sentence in item.sentences:
            if sentence.kind == DICTATED:
                positions = sentence.positions | set((extra or {}).get(sentence.id, ()))
                text = print_cell(self.transcript.words[p].text for p in sorted(positions))
            else:
                text = sentence.text
            if text:
                parts.append({'column': sentence.column, 'text': text})
        columns = section['columns']
        cells = note_document.row_cells([column for column, _ in columns], parts)
        return note_document.printed_row(zip((title for _, title in columns), cells))

    def _said_copies(self, item) -> list:
        """D805 (c), (e): for each source of ``item``'s dictated cells that claimed nothing (OUTSIDE), in the row's order,
        (sentence, index, copy, new): where its words were said - the copy that cell prints already (``new`` False: a Keep
        made before), else the first copy no sentence prints now, preferring one said in the row's own part (its anchor
        to the next anchor; for a row that could not be placed, the part its item quotes - so his Keep never claims an
        identical copy said for another row, which may be that row's word left on the list for him to decide: B4's
        attack), then one his edits took nothing out of, then one the draft claimed for nothing - each copy one source's;
        ``copy`` None when every copy prints elsewhere. What his Keep the row claims, and what the item says of each."""
        printed_by = self.printed_map()
        taken = set().union(*self.removed.values())
        span = self.territories.get(item.id) or self.loose.get(item.id)
        pending, out = set(), []
        for sentence in item.sentences:
            if sentence.kind != DICTATED:
                continue
            for index, run in enumerate(sentence.sources):
                if run is not OUTSIDE:
                    continue
                found = said_anywhere(self.transcript, sentence.raw_sources[index])
                mine = next((each for each in found if all(sentence.id in printed_by.get(p, ()) for p in each)), None)
                if mine is not None:
                    out.append((sentence, index, mine, False))
                    continue
                free = [each for each in found if not any(printed_by.get(p) or p in pending for p in each)]
                own = [each for each in free if span is not None and span[0] <= each[0] < span[1]]
                if own:
                    copy = min(own, key=lambda each: (bool(taken.intersection(each)),
                                                      any(self.claims.get(p) for p in each)))
                else:
                    # the lead's D818 (C), ROWS-R4-6: said elsewhere - the copy of the row it was taken from by the rows'
                    # order: a copy no claim and no edit of his ever touched first, then the row nearest this one, then
                    # the earliest; a copy printed already is a candidate too, and when it wins the row copied words
                    # the note prints (`copy` None: only the copying row is marked, its Keep not offered)
                    elsewhere = [each for each in found if not pending.intersection(each)]
                    best = self._nearest(item, elsewhere, taken, printed_by) if elsewhere else None
                    copy = best if best is not None and best in free else None
                if copy is not None:
                    pending.update(copy)
                out.append((sentence, index, copy, copy is not None))
        return out

    def _nearest(self, item, copies, taken, printed):
        """The lead's D818 (C): of ``copies`` of one value said outside ``item``'s own part, the one of the row it was
        taken from by the rows' order - first a copy no sentence, cell or set-aside entry claims, nor prints now
        (``printed``: the positions printed now, as the caller reads them - the words the writer left out), and none his
        edit took out (``taken``); then the copy in the row nearest ``item`` in its table's order (a copy in no row's part,
        or in another table's, after every row of this table); then the earliest."""
        order = [each.id for each in self.sections[item.section] if each.row]
        at = order.index(item.id) if item.id in order else 0

        def rank(copy):
            home = self._home(copy)
            distance = abs(order.index(home) - at) if home in order else len(order) + 1
            return (bool(taken.intersection(copy)),
                    any(self.claims.get(position) or position in printed for position in copy), distance, copy)
        return min(copies, key=rank)

    def _stretches(self) -> dict:
        """D805 (d): each table row the anchored row rule breaks now, by its id - a row the writer made whose dictated
        cells hold a source that claimed nothing (OUTSIDE: said outside its window, or its row outside the chain), or
        whose stretch (its first printed word to its last) holds a word another sentence prints now or claimed in the
        draft; never a row he added, a row of typed cells only, nor a row his Keep the row holds as it now reads (its line
        and its positions). A set-aside or unclaimed word inside a stretch breaks nothing: it is its own entry."""
        out = {}
        for section in self.template.sections:
            if section['shape'] != TABLE:
                continue
            for item in self.sections[section['key']]:
                if not item.row or item.origin != 'writer':
                    continue
                cells = [sentence for sentence in item.sentences if sentence.kind == DICTATED]
                outside = [sentence for sentence in cells if any(run is OUTSIDE for run in sentence.sources)]
                positions = set().union(*(sentence.positions for sentence in cells))
                own = self.row_cells.get(item.id, frozenset()) | {sentence.id for sentence in item.sentences}
                inside = [position for position in range(min(positions), max(positions) + 1) if position not in positions
                          and (set(self.printed.get(position, ())) - own or self.claimed_ids.get(position, set()) - own)
                          ] if positions else []
                if not outside and not inside:
                    continue
                line = self._row_line(section, item)
                if self.kept_stretches.get(item.id) == (line, frozenset(positions)):
                    continue
                copies = self._said_copies(item)
                keep = None
                if all(copy is not None for _, _, copy, _ in copies):
                    extra = defaultdict(set)
                    for sentence, _, copy, new in copies:
                        if new:
                            extra[sentence.id].update(copy)
                    keep = self._row_line(section, item, extra)
                out[item.id] = {'section': section, 'item': item, 'outside': outside, 'inside': inside,
                                'copies': copies, 'line': line, 'keep': keep, 'taken': []}
        # the lead's D811 (1), BOTH ROWS MARKED: a chained row whose window holds words another PLACED row's cell was given
        # is marked too - that row's value said there, unprinted (the copy its item says was said with this row), or
        # words a placed row's cell prints there now (his Keep of that row claimed them where they were said) - never
        # words this row prints itself (a copy marks only the copying row: no free copy), nor an unplaced row's words
        # (B4's attack: a row the chain could not place was said in its own part - its item quotes it, its Keep prints
        # it - and with a name said in both legs the chain's tie may locate that part on the other leg's copy, so where
        # its words fall is no value another row lost), nor words already its (d) "inside" words
        taken = defaultdict(list)
        for row_id, state in out.items():
            for sentence, _index, copy, new in state['copies']:
                if copy is None or not new:
                    continue
                if row_id not in self.windows and self._own_part(row_id, copy[0]):
                    continue  # D818 (B): an unplaced row's own words, said in its own part (its item quotes them)
                home = self._window_home(copy)
                if home is not None and home != row_id and not any(self._decided_for(position, home)
                                                                   for position in copy):
                    taken[home].append({'positions': tuple(copy), 'column': sentence.column, 'by': row_id,
                                        'printed': False})
        for row_id, (start, end) in self.windows.items():
            found = self.find_item(row_id)
            if found is None:
                continue
            mine = self.row_cells.get(row_id, frozenset()) | {sentence.id for sentence in found[2].sentences}
            inside = set(out[row_id]['inside']) if row_id in out else set()
            run, holder = [], None
            for position in list(range(start, end)) + [None]:
                printer = None
                if position is not None and position not in inside:
                    printer = next((self.find_sentence(sentence_id) for sentence_id in self.printed.get(position, ())
                                    if sentence_id not in mine), None)
                    if printer is not None and (not printer[0].row or printer[0].id == row_id
                                                or (printer[0].id not in self.windows
                                                    and self._own_part(printer[0].id, position))):
                        printer = None  # a sentence, this row's own cell, or an unplaced row's own words (D818 (B))
                key = (printer[0].id, printer[2].id) if printer is not None else None
                if run and key != holder:
                    taken[row_id].append({'positions': tuple(run), 'column': self.find_sentence(holder[1])[2].column,
                                          'by': holder[0], 'printed': True})
                    run = []
                if key is not None:
                    run.append(position)
                holder = key
        for row_id, entries in taken.items():
            if row_id in out:
                out[row_id]['taken'] = entries
                continue
            found = self.find_item(row_id)
            if found is None:
                continue  # a row his Delete took out: its part's words are that delete's
            section, item = self.template.section[found[0]], found[2]
            positions = set().union(*(sentence.positions for sentence in item.sentences if sentence.kind == DICTATED))
            line = self._row_line(section, item)
            if self.kept_stretches.get(row_id) == (line, frozenset(positions)):
                continue  # his Keep the row holds it as it now reads
            out[row_id] = {'section': section, 'item': item, 'outside': [], 'inside': [], 'copies': [], 'line': line,
                           'keep': line, 'taken': entries}
        order = [item.id for key in self.template.section_keys for item in self.sections[key]]
        return {row_id: out[row_id] for row_id in order if row_id in out}

    def _own_part(self, row_id, position) -> bool:
        """The lead's D818 (B): whether ``position`` stands in the own part of a row the chain could not place."""
        own = self.loose.get(row_id)
        return own is not None and own[0] <= position < own[1]

    def _window_home(self, copy):
        """D811 (1): the chained row whose window - its anchor to the next anchor, or a word printed elsewhere, or the
        end - holds ``copy``'s first word."""
        return next((item_id for item_id, (start, end) in self.windows.items() if start <= copy[0] < end), None)

    def _reads(self):
        """D811 (3): what the two reads recorded in this draft's check results, in the order appended - (every row-start
        read that was READ, [(its check's act id, its start positions)], or None when none was; whether none was read but
        one was not made - a read recorded not read, or (the lead's D818 (D), R4-READS-3) a check that asked of row items
        and could not be made or read, so that no read was made beside it: the items, the table sections and so the Sign
        box say so; and every content judgement that marks - (its check's act id, the part, the row line and the asked
        words it was given for), in order: D818 (A) keys a content mark by that content, never by the check's id). A
        later answer never removes a mark: each read marks on its own."""
        starts, unread, judged = [], False, []
        for check in self.line_checks:
            read = check.get('starts')
            if read is not None:
                if read['state'] == STARTS_READ:
                    starts.append((check['edit'], frozenset(read['positions'])))
                    unread = False
                elif not starts:
                    unread = True
            elif check['state'] == 'not_checked' and check.get('parts') and not starts:
                unread = True
            for verdict in check.get('parts', ()):
                if verdict['answer'] in MARKING_SAYS:
                    judged.append((check['edit'], verdict['id'], verdict['text'], tuple(verdict['left_out'])))
        return starts or None, unread, judged

    def _decided_for(self, position, row) -> bool:
        """D811 (1): whether a left-out word of ``row``'s part was decided there - his act on one of this row's own cells
        took it out, or a decision of his on its entry - so no value traced to it marks the row."""
        owner = self.owner.get(position, ('',))
        if owner[0] == EDITED:
            return self.removed_row.get(owner[1], '') == row
        return owner[0] == 'entry' and owner[1] in self.decisions

    def _asks(self, position, row) -> bool:
        """D811 (2): whether a left-out word of the part of ``row`` ('' a part before a table's first row) is its row
        item's to ask about - an entry's it answers, undecided; or a word an act of his on ANOTHER row took out of the
        note (his Edit or Delete of a cell that had claimed it by his Keep of that row: never this row's decision). A word
        his act on this row's own cells took out is decided, shown only."""
        owner = self.owner.get(position, ('',))
        if owner[0] == 'entry':
            return owner[1] in self.absorbed and self.entry_by_key[owner[1]].decision is None
        return owner[0] == EDITED and self.removed_row.get(owner[1], '') != row

    def _part_states(self) -> dict:
        """The lead's D811 (2), (3), D818 (A): each part's row item now, by its id - the part's left-out words (`left`:
        every word of it nothing prints), of them the words it asks about (`undecided`: an entry's it answers, undecided,
        that no marked item carries) and the words a marked item carries (`carried`: a value said here that another row
        was given), its marks BY THEIR CONTENT (a row-start read's start in the part, after its row's anchor, its word
        left out - `start:<its position>`; a content judgement yes or unsure given for this part - `content:<a digest of
        the row line and the words it was given for>` - which stays on the part until his own act on that row: a Keep
        made after it, his edit of that row - the row then reads otherwise - or Delete the row; never another row's act,
        never a later read), what the row prints (a part before a table's first row: the table's row lines - it keeps
        the table as printed), and whether it is `open` - not answered by his Keep the row as printed of exactly this
        line, these asked words, these carried words and at least these marks. A part whose row is gone (his Delete
        decided its words) or that asks about nothing has none."""
        out = {}
        for part, info in self.parts.items():
            item = None
            if info['row']:
                found = self.find_item(info['row'])
                if found is None:
                    continue
                item = found[2]
            left = [position for position in info['positions'] if position not in self.printed]
            undecided = [position for position in left if position not in self.traced and self._asks(position, info['row'])]
            if not undecided:
                continue
            carried = [position for position in left if position in self.traced]
            section = self.template.section[info['section']]
            text = self._row_line(section, item) if item is not None else self._table_text(section)
            marks = []
            after = self.anchor_end.get(info['row'], info['positions'][0]) if info['row'] else info['positions'][0]
            for _read, starts in self.starts_read or ():  # each read that was read marks on its own, by position
                for start in sorted(starts):
                    if start in left and start >= after and self.part_of.get(start) == part \
                            and f'start:{start}' not in marks:
                        marks.append(f'start:{start}')
            kept = self.kept_parts.get(part)
            # R5-ACTS-1, R5-READS-4 (round 5): a judgement is drawn whenever the row reads as it was judged - whatever
            # Keeps of his came between - and his Keep answers only the marks it showed (so the same judgement given
            # again never reopens a Keep made while it showed, and a Keep made while the row read otherwise answers
            # nothing it never showed)
            shown = self.kept_marks.get(part, set())  # a mark a Keep of his showed is answered: never drawn again
            for _judged, judged_part, said, asked in self.content_judged:
                mark = f'content:{_judgement(said, asked)}'
                if judged_part == part and said == text and mark not in marks and mark not in shown:
                    marks.append(mark)
            answered = kept is not None and kept[1:4] == (text, tuple(undecided), tuple(carried)) \
                and set(marks) <= kept[4]
            out[part] = {'row': info['row'], 'section': info['section'], 'start': info['positions'][0],
                         'end': info['positions'][-1] + 1, 'left': left, 'undecided': undecided, 'carried': carried,
                         'marks': marks, 'text': text, 'open': not answered,
                         'sentences': [sentence.id for sentence in item.sentences if sentence.kind == DICTATED]
                         if item is not None else []}
        return out

    def _table_text(self, section) -> str:
        """The lead's D818 (F) (ROWS-R4-9, ACTS-R4-3): a table as it prints - its rows' lines, one a line, in order -
        what Keep the table as printed of its part before the first row is tied to."""
        lines = (self._row_line(section, item) for item in self.sections[section['key']] if item.row)
        return '\n'.join(line for line in lines if line)

    def _home(self, copy):
        """The chained row whose part of the dictation (its anchor to the next anchor) holds ``copy``'s first word."""
        return next((item_id for item_id, (start, end) in self.territories.items() if start <= copy[0] < end), None)

    def _stretch_groups(self) -> list:
        """D805 (e) and the lead's D811 (1): the rows marked now, one item each group - a row with every row whose part
        holds a value it was given (and so each row of a swap, each holding a value said in the other's part) - each
        group's rows and the groups in the note's order."""
        parent = {row: row for row in self.stretches}

        def root(row):
            while parent[row] != row:
                row = parent[row]
            return row
        homes = {row: {self._home(copy) for _, _, copy, _ in state['copies'] if copy is not None}
                 for row, state in self.stretches.items()}
        for row, state in self.stretches.items():
            linked = {taken['by'] for taken in state['taken']} | {other for other in homes[row]
                                                                  if other in homes and row in homes[other]}
            for other in linked:
                if other in parent and other != row:
                    parent[root(other)] = root(row)
        groups = defaultdict(list)
        for row in self.stretches:  # the note's order
            groups[root(row)].append(row)
        return sorted((tuple(rows_) for rows_ in groups.values()), key=lambda rows_: list(self.stretches).index(rows_[0]))

    def _mutual_pair(self, rows_) -> bool:
        """D805's swap: two rows each breaking, each holding a value said in the other's part."""
        if len(rows_) != 2:
            return False
        first, second = (self.stretches[row] for row in rows_)
        broken = all(state['outside'] or state['inside'] for state in (first, second))
        homes = [{self._home(copy) for _, _, copy, _ in state['copies'] if copy is not None} for state in (first, second)]
        return broken and rows_[1] in homes[0] and rows_[0] in homes[1]

    def _row_place(self, item_id, numbering) -> str:
        found = self.find_item(item_id)
        if found is None:
            return GONE_ROW
        if item_id in self.row_number:
            return self._where(found[0], item_id, numbering)
        return UNPRINTED_ROW.format(section=self.template.section[found[0]]['title'])

    def _printer_place(self, positions, numbering) -> str:
        """Where the note prints the first of ``positions`` now: a cell by its row and column, a sentence by its item."""
        holder = next((sentence_id for position in positions for sentence_id in self.printed.get(position, ())), None)
        found = self.find_sentence(holder) if holder else None
        if found is None:
            return ''
        if found[0].row:
            return self._cell_where(found[0], found[2], numbering)
        return self._where(found[0].section, found[0].id, numbering)

    def _stretch_row(self, row_id, group, numbering) -> tuple:
        """The words and the choices of one row of a D805 item: the row named, the dictation quoted from its anchor to the
        next, where each cell's words were said, what prints now, what Keep the row prints, what Delete the row takes
        out; then Keep the row (only when every word it claims is free), Type and Delete each broken cell, Delete the
        row - no answer pre-selected. A row that could not be placed was said in its own part, which the item quotes:
        a word of it said there gets no line (it is not "said with" the placed row whose part it falls in, nor "outside
        any row"); a word of it said elsewhere does (B4's attack). The lead's D811 (1): a row whose part holds words
        another row was given says so, each by where they are now, and offers Keep (the row as it prints), Type each
        such column, and Delete the row."""
        state = self.stretches[row_id]
        section, item = state['section'], state['item']
        titles = dict(section['columns'])
        place = self._row_place(row_id, numbering)
        words = self.transcript.words

        def quoted(span):
            return ' '.join(words[p].text for p in range(*span))
        said = []
        if row_id in self.windows:
            said.append(STRETCH_WORDS['quote'].format(place=place, quote=quoted(self.windows[row_id])))
        elif row_id in self.out_of_order:  # D818 (B): its own part quoted - or none, when it has none
            said.append(STRETCH_WORDS['order'].format(place=place, column=titles[section['columns'][0][0]]))
            if row_id in self.loose:
                said.append(STRETCH_WORDS['loose'].format(quote=quoted(self.loose[row_id])))
        else:
            said.append(STRETCH_WORDS['no_anchor'].format(place=place, column=titles[section['columns'][0][0]]))
        own = self.loose.get(row_id) if row_id not in self.windows else None
        for sentence, index, copy, _ in state['copies']:
            column = titles.get(sentence.column, '')
            if copy is None:
                found = said_anywhere(self.transcript, sentence.raw_sources[index])
                # D818 (C): the copy it was taken from, by the rows' order - printed where the line says
                shown = self._nearest(item, [each for each in found if any(position in self.printed for position in each)],
                                      set(), self.printed) \
                    if any(position in self.printed for each in found for position in each) else found[0]
                printed_of = [position for position in shown if position in self.printed]
                if len(printed_of) == len(shown):
                    said.append(STRETCH_WORDS['printed'].format(column=column, words=self.words_of(shown),
                                                                other=self._printer_place(shown, numbering)))
                else:  # R5-ROWS-5: only part of it prints - never said to print where it does not
                    said.append(STRETCH_WORDS['partly'].format(column=column, words=self.words_of(shown),
                                                               part=self.words_of(printed_of),
                                                               other=self._printer_place(printed_of, numbering)))
                continue
            if own is not None and own[0] <= copy[0] < own[1]:
                continue  # said in this unplaced row's own part, quoted above
            home = self._home(copy)
            if home == row_id:
                said.append(STRETCH_WORDS['after'].format(column=column, words=self.words_of(copy)))
            elif home is not None:
                said.append(STRETCH_WORDS['with_row'].format(column=column, words=self.words_of(copy),
                                                             other=self._row_place(home, numbering)))
            else:
                said.append(STRETCH_WORDS['outside'].format(column=column, words=self.words_of(copy)))
        for taken in state['taken']:  # D811 (1): words of this row's part another row was given
            words_ = self.words_of(taken['positions'])
            said.append(STRETCH_WORDS['taken'].format(words=words_, other=self._printer_place(taken['positions'], numbering))
                        if taken['printed'] else
                        STRETCH_WORDS['given'].format(words=words_, other=self._row_place(taken['by'], numbering)))
        if state['inside']:
            runs, run = [], [state['inside'][0]]
            for position in state['inside'][1:]:
                if position == run[-1] + 1:
                    run.append(position)
                else:
                    runs.append(run)
                    run = [position]
            runs.append(run)
            said.append(STRETCH_WORDS['inside'].format(words=', '.join(f"'{self.words_of(each)}'" for each in runs)))
        said.append(STRETCH_WORDS['now'].format(row=state['line']) if state['line'] else STRETCH_WORDS['nothing'])
        if state['keep'] is not None:
            said.append(STRETCH_WORDS['keep'].format(row=state['keep']))
        said.append(STRETCH_WORDS['delete'].format(row=state['line']) if state['line']
                    else STRETCH_WORDS['delete_nothing'])
        labels = STRETCH_PAIR_CHOICES if group else STRETCH_CHOICES
        choices = []
        if state['keep'] is not None:
            choices.append({'choice': f'{KEEP_STRETCH}:{row_id}', 'label': labels['keep'].format(place=place),
                            'text': '', 'op': {'op': KEEP_STRETCH, 'row': row_id, 'text': state['keep']}})
        for sentence in state['outside']:
            column = titles.get(sentence.column, '')
            cell = self._cell_where(item, sentence, numbering) if group else ''
            op = ({'op': 'edit', 'sentence': sentence.id} if self.sentence_text(sentence)
                  else {'op': TYPE_CELL, 'item': row_id, 'column': sentence.column})
            choices.append({'choice': f'type:{sentence.id}', 'label': labels['type'].format(column=column, cell=cell),
                            'text': 'text', 'op': op})
            choices.append({'choice': f'delete:{sentence.id}', 'label': labels['delete'].format(column=column, cell=cell),
                            'text': '', 'op': {'op': 'delete', 'sentence': sentence.id}})
        typed = {sentence.column for sentence in state['outside']}
        for column in dict.fromkeys(taken['column'] for taken in state['taken']):  # D811 (1): each column it lost, once
            if column in typed:
                continue
            title = titles.get(column, '')
            cell_ = next((sentence for sentence in item.sentences if sentence.column == column), None)
            where = (self._cell_where(item, cell_, numbering) if cell_ is not None
                     else self._where(item.section, row_id, numbering, column)) if group else ''
            op = ({'op': 'edit', 'sentence': cell_.id} if cell_ is not None and self.sentence_text(cell_)
                  else {'op': TYPE_CELL, 'item': row_id, 'column': column})
            choices.append({'choice': f"type:{op.get('sentence') or f'{row_id}:{column}'}",
                            'label': labels['type'].format(column=title, cell=where), 'text': 'text', 'op': op})
        choices.append({'choice': f'delete_item:{row_id}', 'label': labels['delete_row'].format(place=place), 'text': '',
                        'op': {'op': 'delete_item', 'item': row_id}})
        return said, choices

    def _cell_where(self, item, sentence, numbering) -> str:
        """Where a cell prints (CELL-3): its row's place and its column's title, as _where names a cell. Lane B's B6l (the
        lead's D893 P5, round 13's R13-VIEW-3): a row that prints nothing is named too - "Superficial veins, unprinted row
        2, Diameter", its place among its table's rows that print nothing, in the note's order - so 'Before you sign',
        which lists labels alone, tells two such rows apart."""
        if item.id in self.row_number:
            return self._where(item.section, item.id, numbering, sentence.column)
        section = self.template.section.get(item.section) or {}
        unprinted = [each.id for each in self.sections.get(item.section, ()) if each.row and each.id not in self.row_number]
        row = f'unprinted row {unprinted.index(item.id) + 1}' if item.row and item.id in unprinted else ''
        return ', '.join(part for part in (section.get('title', ''), row,
                                           dict(section.get('columns', ())).get(sentence.column, '')) if part)

    def _where(self, section_key, item_id, numbering, column='') -> str:
        """"Findings, item 2" (or the section's title alone) for the page's labels; a table's cell "Superficial veins,
        row 2, Diameter" - its row's place among the rows its table prints, and ``column``'s title (none: its row
        alone)."""
        section = self.template.section.get(section_key) or {}
        title = section.get('title', '')
        row = self.row_number.get(item_id)
        if row:
            return ', '.join(part for part in (title, f'row {row}', dict(section.get('columns', ())).get(column, ''))
                             if part)
        number = numbering.get(item_id)
        return f'{title}, item {number}' if number else title

    def _review_items(self, numbering) -> list:
        """The must-act items the page lists under the note (DICT-R-4): every open item but the list's entries (drawn
        in "Not in the note") and the fit (its banner), in N16's order, each {id, kind, label, detail, decided: '',
        choices}; each choice {choice, label, op} - `op` exactly the act POST /api/dictations/<id>/note carries for it
        (validate_op's shape), and `text` the key of `op` a box the doctor types into fills. A mark of a sentence names
        it (`sentence`): its Edit and Delete on the sentence's line resolve it too. Fixed words; the only note text in
        a label is a dictated word's own, quoted where it is used twice - and, in a used-twice choice that would read
        like another, the words its sentence prints (the lead's D859 (B))."""
        items = []
        slots = {slot['slot']: slot for slot in self.slots}

        def choice(name, label, op, text=''):
            return {'choice': name, 'label': label, 'text': text, 'op': op}
        for opened in self.open:
            kind = opened['kind']
            if kind in ('entry', 'fit'):
                continue
            # every item and choice carries every key ('' or [] where it has none): lane A's contract holds it strictly
            shown = {'id': opened['id'], 'kind': kind, 'label': '', 'detail': '', 'decided': '', 'sentence': '',
                     'sentences': [], 'choices': []}
            if kind == 'flag':
                slot = slots[(opened['fact'], opened['item'])]
                fact = slot['fact']
                missing = missing_shown(slot)  # the model-words item: the writer's words, filtered
                where = self._where(fact['section'], opened['item'], numbering) if opened['item'] else ''
                shown['label'] = fact['ask'] or fact['label']
                said = FLAG_REASONS.get(opened['reason'], '')
                if opened['reason'] == 'fact_labels' and len(slot['answers']) == 1:  # lane B's B6o (D906 (2))
                    answer = slot['answers'][0]
                    said += ': ' + self._readings([raw for raw, run in zip(answer['sources'], answer['runs'])
                                                   if run is None], filtered=True)  # D1171 L3: never printed
                shown['detail'] = ' - '.join(part for part in (where, said, missing) if part)
                # D609: a one-click answer's button is the exact line it adds ("Add: Fusion: not done.")
                shown['choices'] = [choice(answer, FACT_CHOICE_LABELS[ANSWER_TYPED] if answer == ANSWER_TYPED
                                           else ADD.format(line=self._fixed_line(fact, answer)),
                                           {'op': 'fact', 'fact': fact['key'], 'item': opened['item'], 'answer': answer},
                                           'text' if answer == ANSWER_TYPED else '')
                                    for answer in slot['choices']]
            elif kind == 'gap':
                shown['label'] = f"Nothing dictated for {self._where(opened['section'], '', numbering)}"
                shown['choices'] = [
                    choice(ANSWER_TYPED, 'Type it', {'op': 'gap', 'section': opened['section'], 'answer': ANSWER_TYPED},
                           'text'),
                    choice(LEAVE_OUT, ADD.format(line=NOT_DOCUMENTED),
                           {'op': 'gap', 'section': opened['section'], 'answer': LEAVE_OUT})]
            elif kind in ('not_found', 'joined', 'unprintable', 'too_wide'):
                shown['sentence'] = opened['sentence']
                found = self.find_sentence(opened['sentence'])
                # CELL-3 of B1's refutation: a cell's item names where it prints - its row and column ("Superficial
                # veins, row 1, Reflux"; its column alone when its row prints nothing); a sentence's is as before
                place = self._cell_where(found[0], found[2], numbering) if found is not None and found[0].row else ''
                # the lead's D885 (2): a NOT PINNED item's label names its place first - 'Before you sign' lists labels
                # alone, and its rows are told apart there (round 12's R12-VIEW-3)
                pinned = next((mark for mark in ('not_pinned', 'labels') if opened.get(mark)), '')
                if pinned == 'labels':
                    # lane B's B6o (the lead's D906 (2)): both readings of each source printing nothing, and what the cell
                    # or sentence prints meanwhile - dictated words passed as values, never as format. Lane B's B6p (the
                    # lead's D912 P2 (i), R17-WORDS-2): read from what it prints NOW - its own other sources' words, and
                    # the words he put back himself (`kept`), said as his, with what an answer here does to them. The
                    # model-words repair's refutation (the lead's D1212, LEAK-1): the words a source QUOTED pass the
                    # filter here too - his Keep prints the writer's text (the detail below, N1), never them
                    sentence = found[2]
                    yours = sentence.positions & sentence.kept
                    tail = ('labels_rest' if sentence.positions - sentence.kept else 'labels') + ('_yours' if yours else '')
                    shown['label'] = SENTENCE_MARKS[tail].format(
                        place=place or self._where(found[0].section, found[0].id, numbering),
                        readings=self._readings([raw for raw, run in zip(sentence.raw_sources, sentence.sources)
                                                 if run is None], filtered=True), yours=self.words_of(yours))
                else:
                    shown['label'] = SENTENCE_MARKS[pinned].format(
                        place=place or self._where(found[0].section, found[0].id, numbering)) if pinned \
                        else SENTENCE_MARKS[kind].format(name=opened.get('character', ''), word=opened.get('word', ''))
                if kind == 'not_found':
                    if found is not None:
                        shown['detail'] = 'The writer wrote: ' + ' '.join(canonical_text(found[2].writer_text).split())
                    # FID-1 (the review repair): every must-act item resolvable with its own buttons - a sentence
                    # with no located word has no line to carry Edit and Delete, so its item carries them (the acts
                    # its line would send), beside keeping the writer's words as his own
                    # lane B's B6o (D906 (2)): for a source whose labels failed, the keep says what it keeps
                    shown['choices'] = [choice('keep_own', KEEP_WRITERS_TEXT if pinned == 'labels' else 'Keep as your own',
                                               {'op': 'keep_own', 'sentence': opened['sentence']}),
                                        choice('edit', 'Type it as it should read',
                                               {'op': 'edit', 'sentence': opened['sentence']}, 'text'),
                                        choice('delete', 'Delete it', {'op': 'delete', 'sentence': opened['sentence']})]
                shown['detail'] = ' - '.join(part for part in (place, shown['detail']) if part)
            elif kind == 'used_twice':
                shown['label'] = f"Used twice: {self.words_of(range(opened['start'], opened['end']))}"
                shown['sentences'] = list(opened['sentences'])
                places = []
                for sentence_id in opened['sentences']:
                    found = self.find_sentence(sentence_id)
                    if found is not None:
                        where = self._where(found[0].section, found[0].id, numbering, found[2].column)
                        places.append((sentence_id, where, self.sentence_text(found[2])))
                # the lead's D859 (B) (lane B's B6g, after round 9's R9-VIEW-1 - live since release 4.2): two choices that
                # would read alike - two sentences of a section that numbers no item, or of one item - are labelled apart
                # by each sentence's own words as it prints now (and, words alike too, by their order), so the doctor and
                # a screen reader can tell them apart; a label already apart is kept - since the lead's D862 (B) (lane B's
                # B6h, after round 10's R10-VIEW-1) with the words that tell them apart FIRST (apart_labels)
                labels = apart_labels([(where, text) for _, where, text in places])
                for (sentence_id, _, _), label in zip(places, labels):
                    # the lead's D854 (B6f, R8-VIEW-2 - live since release 4.2): each choice its OWN id, bound to the
                    # sentence its act keeps the words in, in notes with and without a table - the page sends the choice
                    # its button names, and every choice named 'place' sent the first one's act
                    shown['choices'].append(choice(
                        f'place:{sentence_id}', label,
                        {'op': 'place', 'start': opened['start'], 'end': opened['end'], 'sentence': sentence_id}))
            elif kind == 'line':
                # D609: the check's finding quoting both, and the doctor's two answers. D619 (2): only what is true of
                # the note as it stands - a quote of the note's that is no longer in it is said as such (the finding
                # still stands until Keep or Remove) - and the finding the line stands under named ("Findings, item 2"),
                # so two items on one line text are told apart (SIGN4-3, LC4-2), as their flags are (FID2R-3)
                if opened['verdict'] == CONTRADICTED and opened['source'] == 'note':
                    words = LINE_IN_NOTE if opened['quote_in_note'] else LINE_WAS_IN_NOTE
                    shown['label'] = words.format(quote=opened['quote'], line=opened['text'])
                elif opened['verdict'] == CONTRADICTED:
                    shown['label'] = LINE_CONTRADICTED.format(quote=opened['quote'], line=opened['text'])
                else:
                    shown['label'] = LINE_NOT_CHECKED.format(line=opened['text'])
                shown['detail'] = self._where(opened['section'], opened['item'], numbering)
                shown['choices'] = [
                    choice(KEEP_LINE, LINE_CHOICE_LABELS[KEEP_LINE], {'op': KEEP_LINE, 'line': opened['line'],
                                                                      'text': opened['text'], 'check': opened['check']}),
                    choice(REMOVE_LINE, LINE_CHOICE_LABELS[REMOVE_LINE], {'op': REMOVE_LINE, 'line': opened['line']})]
            elif kind == 'row' and opened.get('table_check'):
                # lane B's B6k (the owner's D889): the table check's item of a row - its place first ('Before you sign'
                # lists labels alone), what the second reading heard against what the row prints (each disputed cell),
                # or the row as it prints when the check was not made; answered Keep the row (this record's) or Delete
                # the row - his Edit or Delete of a cell on the row's line answers a disputed cell too
                place = self._where(opened['section'], opened['row'], numbering)
                shown['label'] = CHECK_ROW_LABELS[opened['table_check']].format(place=place)
                said = []
                for dispute in opened['disputes']:
                    found = self.find_sentence(dispute['sentence'])
                    column = dict(self.template.section[opened['section']]['columns']).get(dispute['column'], '')
                    printed = self.sentence_text(found[2]) if found is not None else ''
                    heard = print_cell(self.transcript.words[at].text for at in dispute['heard'])
                    said.append(CHECK_ROW_WORDS[('heard' if heard else 'none') + ('' if printed else '_nothing')].format(
                        column=column, printed=printed, heard=heard))
                said.append(CHECK_ROW_WORDS['row'].format(row=opened['text']))
                shown['detail'] = ' '.join(said)
                shown['sentences'] = [dispute['sentence'] for dispute in opened['disputes']]
                shown['choices'] = [
                    choice(KEEP_ROW, ROW_CHOICE_LABELS[KEEP_ROW], {'op': KEEP_ROW, 'row': opened['row'],
                                                                   'text': opened['text'], 'check': opened['check']}),
                    choice(DELETE_ROW, ROW_CHOICE_LABELS[DELETE_ROW], {'op': 'delete_item', 'item': opened['row']})]
            elif kind == 'row':
                # BP-10 (PARKED with the check over each row: no row is checked or doubted while rows are checked by
                # eye, as it ships, so no such item opens): the check's finding on a table row, quoting the dictated
                # words (or saying it could not check the row), the row named by its place in its table ("Superficial
                # veins, row 2"); answered Keep the row (that check's finding of that exact text), Delete the row, or an
                # edit of a cell on the row's line, after which the row as it then reads is checked again
                if opened['verdict'] == DOUBTED:  # its quote is his dictation's (ROW_SOURCES)
                    shown['label'] = ROW_DOUBTED.format(quote=opened['quote'], row=opened['text'])
                else:
                    shown['label'] = ROW_NOT_CHECKED.format(row=opened['text'])
                shown['detail'] = self._where(opened['section'], opened['row'], numbering)
                shown['choices'] = [
                    choice(KEEP_ROW, ROW_CHOICE_LABELS[KEEP_ROW], {'op': KEEP_ROW, 'row': opened['row'],
                                                                   'text': opened['text'], 'check': opened['check']}),
                    choice(DELETE_ROW, ROW_CHOICE_LABELS[DELETE_ROW], {'op': 'delete_item', 'item': opened['row']})]
            elif kind == STRETCH:
                # D805 (e): the anchored row rule's item - a row whose values are not one stretch of his dictation, or a
                # swap's two rows - each row named, quoted, its cells' words placed, what prints said, and its answers
                group = len(opened['rows']) > 1
                lone = self.stretches[opened['rows'][0]]
                shown['label'] = (STRETCH_PAIR_LABEL if self._mutual_pair(opened['rows']) else STRETCH_GROUP_LABEL) \
                    if group else STRETCH_LABEL if lone['outside'] or lone['inside'] else STRETCH_TAKEN_LABEL
                shown['sentences'] = list(opened['sentences'])
                said = []
                for row_id in opened['rows']:
                    words, choices = self._stretch_row(row_id, group, numbering)
                    said += words
                    shown['choices'] += choices
                shown['detail'] = ' '.join(said)
            elif kind == LEFT_OUT:
                # the lead's D811 (2): a row's left-out words, one item - its part of the dictation quoted, each word
                # group with its reason, what the row prints, its marks (D811 (3)), and its four answers
                shown['label'] = LEFT_OUT_LABEL if opened['row'] else LEFT_OUT_BEFORE_LABEL
                shown['sentences'] = list(opened['sentences'])
                shown['detail'] = ' '.join(self._left_out_words(opened, numbering))
                shown['choices'] = self._left_out_choices(opened)
            elif kind == QUESTION:
                question = next(each for each in self.questions if each['id'] == opened['id'])
                shown['label'] = QUESTION_LABELS[question['question']]
                shown['sentences'] = list(opened['sentences'])
                shown['detail'] = ' '.join(self._question_words(question, numbering))
                shown['choices'] = self._question_choices(question, numbering)
            elif kind == RUN:
                run = next(each for each in self.runs if each['id'] == opened['id'])
                shown['label'] = RUN_LABELS[run['klass']]
                shown['detail'] = ' '.join(self._run_words(run, numbering))
                shown['choices'] = self._run_choices(run, numbering)
            elif kind == 'typed_field':
                shown['label'] = f"{FIELD_LABELS.get(opened['field'], opened['field'])}: " \
                                 f"{FIELD_REASONS.get(opened['reason'], 'cannot be used')}"
                shown['choices'] = [choice(ANSWER_TYPED, 'Type it', {'op': 'field', 'field': opened['field']},
                                           'value')]
            elif kind == ASIDE:
                # lane B's B6p (the lead's D912 P1, R17-WORDS-1): a set-aside entry whose labels fail - the writer's reason
                # and its two readings (a correction's words kept instead), its one answer keeping the note as it prints
                writer = self._writer_entry(opened['entry'])
                shown['label'] = ASIDE_LABEL.format(reason=REASON_LABELS.get(writer['why'], REASON_LABELS['other']),
                                                    readings=self._readings([writer], filtered=True))  # D1171 L3
                kept = self._kept_said(writer)
                shown['detail'] = ASIDE_DETAIL + (' ' + ASIDE_KEPT.format(kept=kept) if kept else '')
                shown['choices'] = [choice(KEEP_ASIDE, KEEP_ASIDE_LABEL, {'op': KEEP_ASIDE, 'entry': writer['id']})]
            else:  # name_to_print, practice_name, template_text: not the note's to change here
                shown['label'] = OTHER_MARKS.get(kind, 'This note cannot be signed yet.').format(
                    name=opened.get('character', ''))
            items.append(shown)
        return items

    # --- the lead's D828 (B6b): the grouping by the labels of one read ----------------------------------------------
    def _klass(self, position) -> str:
        """The label class of ``position`` (D828 (1)): a valid read's; UNLABELED_CLASS without one."""
        if self.label_mode != LABELLED:
            return UNLABELED_CLASS
        return self.cover.get(position, (UNLABELED_CLASS, None))[0]

    def _segment(self, position):
        """The segment number ``position`` is labelled for, or None."""
        found = self.cover.get(position) if self.label_mode == LABELLED else None
        return found[1] if found and found[0] == SEGMENT_CLASS else None

    def _segments_of(self, positions) -> set:
        return {self._segment(position) for position in positions} - {None}

    def _free(self, run) -> bool:
        """Whether no sentence or cell claimed any word of ``run`` in the draft (the claim's own map)."""
        return not any('s' in self.claims.get(position, ()) for position in run)

    def _is_cell(self, sentence_id) -> bool:
        found = self.find_sentence(sentence_id)
        return found is not None and found[0].row and bool(found[2].column)

    def _split_entries(self):
        """D828 (2): each entry of the list split into the runs of one label - a segment's words, an opener's, words
        about no row, uncertain words - so a segment's left-out words are its question's and every other run asked by
        itself: positions only, the labels fixed per dictation (an entry of one label is kept whole, its key as it
        was)."""
        if self.label_mode != LABELLED:
            return
        made, self.split_of = [], {}
        for entry in self.entries:
            runs = []
            for position in entry.positions:
                tag = self.cover.get(position, (UNLABELED_CLASS, None))
                if runs and runs[-1][0] == tag:
                    runs[-1][1].append(position)
                else:
                    runs.append((tag, [position]))
            if len(runs) == 1:
                made.append(entry)
                continue
            self.split_of[entry.key] = []
            for _tag, positions in runs:
                made.append(Entry(key=(positions[0], positions[-1] + 1), kind=entry.kind, reason=entry.reason,
                                  positions=tuple(positions), writer_id=entry.writer_id,
                                  raw_kept_as=list(entry.raw_kept_as), used_entry=entry.used_entry))
                self.split_of[entry.key].append(made[-1].key)
        self.entries = made
        self.entry_by_key = {entry.key: entry for entry in made}

    def _own_segments(self, item) -> set:
        """D828 (2): a writer row's OWN segments - those its anchor cell prints now, else printed in the draft, else
        those where its anchor's words are said and the draft claimed nothing (the prototype's rule)."""
        first = self.template.section[item.section]['columns'][0][0]
        anchor = set().union(*(sentence.positions for sentence in item.sentences
                               if sentence.kind == DICTATED and sentence.column == first)) - self.placed
        own = self._segments_of(anchor) or self._segments_of(self.draft_anchor.get(item.id, ()))
        if own:
            return own
        for sentence in item.sentences:
            if sentence.kind != DICTATED or sentence.column != first:
                continue
            for index, run in enumerate(sentence.sources):
                if run is OUTSIDE:
                    for copy in said_anywhere(self.transcript, sentence.raw_sources[index]):
                        if self._free(copy):
                            own |= self._segments_of(copy)
        return own

    def _segment_printers(self, *, but=None) -> dict:
        """{segment: {writer row ids printing a word of it now}}, ``but`` one row left out."""
        out = defaultdict(set)
        for key in self.template.section_keys:
            for item in self.sections[key]:
                if not item.row or item.origin != 'writer' or item.id == but:
                    continue
                for sentence in item.sentences:
                    if sentence.kind == DICTATED:
                        for k in self._segments_of(sentence.positions - self.placed):
                            out[k].add(item.id)
        return out

    def _edit_decides(self, item, removed) -> set:
        """The lead's D828 (3) and D823's principle, by labels: of ``removed`` - the words an act of his on ``item`` takes
        out of the note - the words the act decides. A sentence that is no cell: all of them (release 4.2's). A table
        row's Delete or a cell's Edit or Delete: only words labelled for the row's OWN segment that no other row prints
        - never an opener's, never words about no row, never another segment's or an uncertain word: each of those is
        asked again where it now falls (B3: 'left leg.' asked by itself after the delete). Without a valid read, none:
        every word it took out is asked again (Q3-BRK-3)."""
        if self.label_mode is None or not item.row:
            return set(removed)
        if self.label_mode != LABELLED:
            return set()
        own = self._own_segments(item)
        printers = self._segment_printers(but=item.id)
        return {position for position in removed if self._segment(position) in own
                and self._segment(position) not in printers}

    def _head_cell(self, positions):
        """D828 (3): where an opener puts back - the first cell of the row its words open: the first writer row, in its
        table's order, whose anchor (now, or in the draft) begins after the opener's words; the row's first cell when it
        prints dictated words, else None."""
        last = max(positions)
        best = None
        for section in self.template.sections:
            if section['shape'] != TABLE:
                continue
            first = section['columns'][0][0]
            for item in self.sections[section['key']]:
                if not item.row or item.origin != 'writer':
                    continue
                cell = next((sentence for sentence in item.sentences if sentence.column == first), None)
                if cell is None or cell.kind != DICTATED or not cell.positions:
                    continue
                begins = min(cell.positions - set(positions)) if cell.positions - set(positions) else None
                begins = begins if begins is not None else min(self.draft_anchor.get(item.id, ()) or (len(
                    self.transcript.words),))
                if begins > last and (best is None or begins < best[0]):
                    best = (begins, cell.id)
        return best[1] if best else None

    def _offers_of(self, positions, klass) -> list:
        """The sentences a run's Put it back offers (D828 (3)): an opener's, the head of the rows it opens and the
        sentence that printed it in the draft, when the note still holds it; any other run's, the sentence printing the
        nearest printed word before it and the one after it, as release 4.2 offered - but never a table cell (a put
        back there printed a word in a neighbour's row: its own sentence only)."""
        if klass == OPENER_CLASS:
            out = []
            head = self._head_cell(positions)
            if head is not None:
                out.append(head)
            for position in positions:
                for sentence_id in self.draft_printed.get(position, ()):
                    found = self.find_sentence(sentence_id)
                    if found is not None and found[2].kind == DICTATED and sentence_id not in out:
                        out.append(sentence_id)
            return out
        ordered = sorted(self.printed)
        low, high = min(positions), max(positions)
        at = bisect.bisect_left(ordered, low)
        before = ordered[at - 1] if at > 0 else None
        after_at = bisect.bisect_right(ordered, high)
        after = ordered[after_at] if after_at < len(ordered) else None
        out = []
        for position in (before, after):
            if position is not None:
                for sentence_id in self.printed[position]:
                    if sentence_id not in out and not self._is_cell(sentence_id):
                        out.append(sentence_id)
        return out

    def _key(self, parts) -> str:
        """A question's content (D818 (A)'s binding, by content): the sha256 of its canonical JSON, 32 hex digits."""
        return hashlib.sha256(json.dumps(parts, separators=(',', ':'), ensure_ascii=False, sort_keys=False)
                              .encode('utf-8')).hexdigest()[:32]

    def _group(self):
        """The lead's D828 (2), THE GROUPING AS THE PROTOTYPE BUILT IT (fable9-check/proto/f9p_proto.group), on the note
        as it stands: (questions, runs). See the module (The grouping by labels)."""
        words = self.transcript.words
        printed, placed = self.printed, self.placed
        rows, order = [], {}
        for section in self.template.sections:
            if section['shape'] != TABLE:
                continue
            first = section['columns'][0][0]
            for item in self.sections[section['key']]:
                if not item.row:
                    continue
                dictated = [sentence for sentence in item.sentences if sentence.kind == DICTATED]
                order[item.id] = len(rows)
                rows.append({'id': item.id, 'section': section, 'item': item, 'origin': item.origin, 'first': first,
                             'printed': set().union(*(s.positions for s in dictated)) - placed if dictated else set(),
                             'anchor': set().union(*(s.positions for s in dictated if s.column == first))
                             if dictated else set(),
                             'outside': [(s, index) for s in dictated for index, run in enumerate(s.sources)
                                         if run is OUTSIDE],
                             'line': self._row_line(section, item)})
        by_id = {row['id']: row for row in rows}
        questions, runs = [], []
        if self.label_mode == LABELLED:
            questions = self._segment_questions(rows, by_id, order)
        runs = self._runs()
        return questions, runs, rows

    def _segment_questions(self, rows, by_id, order) -> list:
        printed, placed = self.printed, self.placed
        seg_pos = defaultdict(set)
        for position, (klass, k) in self.cover.items():
            if klass == SEGMENT_CLASS:
                seg_pos[k].add(position)
        cell_ids = {s.id for row in rows for s in row['item'].sentences}
        for row in rows:
            row['own'] = self._own_segments(row['item']) if row['origin'] == 'writer' else set()
        parent = {}

        def root(node):
            parent.setdefault(node, node)
            while parent[node] != node:
                parent[node] = parent[parent[node]]
                node = parent[node]
            return node

        def join(a, b):
            ra, rb = root(a), root(b)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)
        for k in seg_pos:
            root(('s', k))
        p_edges, g_edges, row_flags = defaultdict(set), defaultdict(set), defaultdict(set)
        for row in rows:
            root(('r', order[row['id']], row['id']))
            if row['origin'] != 'writer':
                continue
            mine = row['printed']
            p_edges[row['id']] |= self._segments_of(mine)
            if mine and not self._segments_of(mine) and any(self._klass(p) in (NEITHER_CLASS, OPENER_CLASS)
                                                            for p in mine):
                row_flags[row['id']].add('no_segment')
            if any(self._klass(p) == NEITHER_CLASS for p in mine):
                row_flags[row['id']].add('prints_neither')
            if any(self._klass(p) == OPENER_CLASS for p in mine - row['anchor']):
                row_flags[row['id']].add('opener_outside_first_cell')  # BP-7: a spoken opener opens the first cell
            for sentence, index in row['outside']:
                copies = said_anywhere(self.transcript, sentence.raw_sources[index])
                free = [copy for copy in copies if self._free(copy)]
                if not copies:
                    continue
                if not free:
                    row_flags[row['id']].add('copied')
                    continue
                own_free = [copy for copy in free if self._segments_of(copy) & row['own']]
                for copy in own_free or free:
                    g_edges[row['id']] |= self._segments_of(copy)
        for row in rows:
            for k in p_edges[row['id']] | g_edges[row['id']]:
                join(('r', order[row['id']], row['id']), ('s', k))
        seg_flags = defaultdict(set)
        for position, holders in printed.items():
            k = self._segment(position)
            if k is not None and position not in placed and any(holder not in cell_ids for holder in holders):
                seg_flags[k].add('segment_in_sentence')
        uncertain = [p for p in range(len(self.transcript.words)) if self._klass(p) in UNCERTAIN_CLASSES]
        seg_positions = sorted(p for p in self.cover if self.cover[p][0] == SEGMENT_CLASS)
        touched_rows, touched_segs = set(), set()
        for position in uncertain:
            touched_rows |= {row['id'] for row in rows if position in row['printed']}
            at = bisect.bisect_left(seg_positions, position)
            if at > 0:
                touched_segs.add(self._segment(seg_positions[at - 1]))
            if at < len(seg_positions):
                touched_segs.add(self._segment(seg_positions[at]))
        components = defaultdict(lambda: {'rows': [], 'segments': []})
        for row in rows:
            components[root(('r', order[row['id']], row['id']))]['rows'].append(row['id'])
        for k in sorted(seg_pos):
            components[root(('s', k))]['segments'].append(k)
        table_text = '\n'.join(self._table_text(section) for section in self.template.sections
                               if section['shape'] == TABLE)
        judged = [(said, tuple(asked)) for _check, _id, said, asked in self.content_judged]
        out = []
        for component in components.values():
            segments = sorted(component['segments'])
            comp_rows = sorted(component['rows'], key=order.get)
            writer_rows = [r for r in comp_rows if by_id[r]['origin'] == 'writer']
            reasons = set()
            for r in writer_rows:
                reasons |= row_flags[r]
            for k in segments:
                reasons |= seg_flags[k]
            if not segments:
                if not writer_rows or not any(row_flags[r] for r in writer_rows):
                    continue
                kind = QUESTION_ROW
            elif not writer_rows:
                kind = QUESTION_UNPRINTED
                reasons.add('unprinted_segment')
            else:
                printers = {k: [r for r in writer_rows if k in p_edges[r]] for k in segments}
                two_rows = any(len(found) > 1 for found in printers.values())
                two_segments = any(len(p_edges[r]) > 1 for r in writer_rows)
                other_given = any(g_edges[r] - p_edges[r] for r in writer_rows)
                not_printed = any(not found for found in printers.values())
                for flag, on in (('segment_two_rows', two_rows), ('row_two_segments', two_segments),
                                 ('given_other_segment', other_given), ('not_printed', not_printed)):
                    if on:
                        reasons.add(flag)
                kind = QUESTION_ROW if len(segments) == 1 and len(writer_rows) == 1 and not (
                    two_rows or two_segments or other_given or not_printed) else QUESTION_CONFLICT
            wanted = set(segments)
            asked = [p for p in range(len(self.transcript.words)) if p not in printed and self._segment(p) in wanted
                     and self._asked_again(p)]
            not_checked = bool(wanted & touched_segs) or bool(set(comp_rows) & touched_rows)
            if kind == QUESTION_ROW and not asked and not reasons and not not_checked:
                continue
            if kind == QUESTION_UNPRINTED and not asked and reasons == {'unprinted_segment'} and not not_checked:
                continue  # every word of it decided or printed: nothing to ask
            lines = [by_id[r]['line'] for r in comp_rows]
            said = '' if kind == QUESTION_UNPRINTED else '\n'.join(lines)
            mark = f'content:{_judgement(said, asked)}'
            marks = [mark] if (said, tuple(asked)) in judged and asked and mark not in self.answer_marks else []
            identity = (f"{QUESTION}:{kind}:{'+'.join(comp_rows)}|{'+'.join(f's{k}' for k in segments)}" if comp_rows
                        else f"{QUESTION}:{kind}:{'+'.join(f's{k}' for k in segments)}")
            bound = lines if kind != QUESTION_UNPRINTED else [table_text]
            # his Keep is tied to the question's whole content (D818 (A)) and answers only the marks it showed
            key = self._key([QUESTION, kind, comp_rows, segments, bound, asked, sorted(reasons), not_checked])
            answered = self.answers.get(key)
            out.append({'id': identity, 'question': kind, 'rows': comp_rows, 'segments': segments, 'asked': asked,
                        'reasons': sorted(reasons), 'not_checked': not_checked, 'marks': marks, 'lines': lines,
                        'said': said, 'key': key,
                        'open': answered is None or not set(marks) <= set(answered[1]),
                        'sections': sorted({by_id[r]['section']['key'] for r in comp_rows})
                        or [section['key'] for section in self.template.sections if section['shape'] == TABLE],
                        'words': {k: sorted(self.cover_positions(k)) for k in segments},
                        'given': {r: sorted(g_edges[r]) for r in comp_rows if g_edges[r]}})
        return out

    def cover_positions(self, k):
        return [p for p, (klass, kk) in self.cover.items() if klass == SEGMENT_CLASS and kk == k]

    def _asked_again(self, position) -> bool:
        """Whether a left-out word is asked (D828 (2)): it is no word an act of his decided (an Edit or Delete of its
        own row's words, by labels) and no entry decision of his decided it."""
        owner = self.owner.get(position, ('',))
        if owner[0] == EDITED:
            return False
        if owner[0] == 'entry':
            return owner[1] not in self.decisions
        return owner[0] == REASKED

    def _runs(self) -> list:
        """D828 (3), (5): the words an act of his took out of the note and did not decide - asked again one run at a
        time: with a valid read every one that is no segment's (a segment's is its question's), without one every one.
        Each run one label (with a valid read), one transcript segment and one act; its answers Put it back into its
        own sentence (_offers_of) or Leave it out."""
        out, run, tag = [], [], None
        positions = [p for p in sorted(self.owner) if self.owner[p][0] == REASKED and p not in self.printed
                     and (self.label_mode != LABELLED or self._segment(p) is None)]
        for position in positions + [None]:
            here = None if position is None else (self._klass(position), self.transcript.words[position].segment,
                                                  self.owner[position][1])
            if run and (position is None or here != tag or position != run[-1] + 1):
                klass = tag[0]
                key = self._key([RUN, klass, run, tag[2]])
                out.append({'id': f'{RUN}:{run[0]}:{run[-1] + 1}', 'klass': klass, 'positions': list(run),
                            'edit': tag[2], 'offers': self._offers_of(run, klass), 'key': key,
                            'open': key not in self.answers, 'not_checked': klass in UNCERTAIN_CLASSES})
                run = []
            if position is not None:
                run.append(position)
                tag = here
        return out

    def _asker(self, positions):
        """The open question or run that asks a word of ``positions`` now (D828), or None."""
        wanted = set(positions)
        for question in self.questions:
            if question['open'] and wanted & set(question['asked']):
                return question['id']
        for run in self.runs:
            if run['open'] and wanted & set(run['positions']):
                return run['id']
        return None

    def _question_words(self, question, numbering) -> list:
        """The fixed words of a segment question (D828 (2)): each segment's dictated words quoted, its left-out word
        groups and their reasons, what each of its rows prints, each flag's words, and what could not be read."""
        said = []
        for k in question['segments']:
            words = question['words'][k]
            said.append(QUESTION_WORDS['said'].format(quote=self.words_of(words)))
        groups = self._left_groups(question['asked'])
        said.append(QUESTION_WORDS['out'].format(groups=', '.join(QUESTION_WORDS['group'].format(
            words=self.words_of(run), reason=label) for run, label in groups)) if groups else QUESTION_WORDS['none_out'])
        said.append(QUESTION_WORDS['elsewhere'])
        for row_id, line in zip(question['rows'], question['lines']):
            place = self._row_place(row_id, numbering)
            said.append(QUESTION_WORDS['prints'].format(place=place, row=line) if line
                        else QUESTION_WORDS['prints_nothing'].format(place=place))
        said += [FLAG_WORDS[reason] for reason in question['reasons'] if reason in FLAG_WORDS]
        if question['marks']:
            said.append(QUESTION_WORDS['content_table' if question['question'] == QUESTION_UNPRINTED else 'content'])
        if question['not_checked']:
            said.append(QUESTION_WORDS['not_checked'])
        covering = next((check for check in reversed(self.line_checks) if check['context'] == self.line_context), None)
        if covering is not None and any(verdict['text'] == question['said']
                                        and tuple(verdict['left_out']) == tuple(question['asked'])
                                        and verdict['answer'] == PART_UNCHECKED for verdict in covering.get('parts', ())):
            said.append(QUESTION_WORDS['content_unread'])
        return said

    def _question_choices(self, question, numbering) -> list:
        """A segment question's answers (D828 (3)), none pre-selected: Keep the row(s) as printed (decides exactly the
        words it asks; tied to its whole content), each row's Edit of a cell (typed, never matched) and Delete the row
        (decides only the words of its own segment it prints), Add a row; a segment the table does not print: Keep the
        table as printed, Add a row."""
        out = []
        many = len(question['rows']) > 1
        if question['question'] == QUESTION_UNPRINTED:
            out.append({'choice': f"{KEEP_TABLE}:{question['id']}", 'label': QUESTION_CHOICES['keep_table'], 'text': '',
                        'op': {'op': ANSWER, 'question': question['id'], 'choice': KEEP_TABLE, 'key': question['key']}})
        else:
            out.append({'choice': f"{KEEP_PRINTED}:{question['id']}",
                        'label': QUESTION_CHOICES['keep_rows' if many else 'keep'], 'text': '',
                        'op': {'op': ANSWER, 'question': question['id'], 'choice': KEEP_PRINTED,
                               'key': question['key']}})
            for row_id in question['rows']:
                found = self.find_item(row_id)
                if found is None:
                    continue
                key, _index, item = found
                place = self._row_place(row_id, numbering)
                for column, title in self.template.section[key]['columns']:
                    cell = next((sentence for sentence in item.sentences if sentence.column == column), None)
                    label = QUESTION_CHOICES['edit_in'].format(cell=self._where(key, row_id, numbering, column)) \
                        if many else QUESTION_CHOICES['edit'].format(column=title)
                    if cell is not None and self.sentence_text(cell):
                        out.append({'choice': f'edit:{cell.id}', 'label': label, 'text': 'text',
                                    'op': {'op': 'edit', 'sentence': cell.id}})
                    else:
                        out.append({'choice': f'type:{row_id}:{column}', 'label': label, 'text': 'text',
                                    'op': {'op': TYPE_CELL, 'item': row_id, 'column': column}})
                out.append({'choice': f'delete_item:{row_id}', 'label': QUESTION_CHOICES['delete_row_in'].format(
                    place=place) if many else QUESTION_CHOICES['delete_row'], 'text': '',
                            'op': {'op': 'delete_item', 'item': row_id}})
        for section in question['sections']:
            title = self.template.section[section]['title']
            out.append({'choice': f'add_row:{section}', 'label': QUESTION_CHOICES['add_row_in'].format(section=title)
                        if len(question['sections']) > 1 else QUESTION_CHOICES['add_row'], 'text': '',
                        'op': {'op': ADD_ROW, 'section': section}})
        return out

    def _run_words(self, run, numbering) -> list:
        """A run's fixed words: the words quoted, and why it is asked."""
        said = [QUESTION_WORDS['said'].format(quote=self.words_of(run['positions']))]
        if run['not_checked']:
            said.append(QUESTION_WORDS['not_checked'])
        said.append(QUESTION_WORDS['elsewhere'])
        return said

    def _run_choices(self, run, numbering) -> list:
        """A run's answers (D828 (3)): Put it back into each sentence it offers (an opener's: the head of the rows it
        opens, or where it printed), Leave it out."""
        out = []
        head = self._head_cell(run['positions']) if run['klass'] == OPENER_CLASS else None
        for sentence_id in run['offers']:
            found = self.find_sentence(sentence_id)
            if found is None:
                continue
            place = self._cell_where(found[0], found[2], numbering) if found[0].row else self._where(
                found[0].section, found[0].id, numbering)
            label = (RUN_CHOICES['head'] if sentence_id == head else RUN_CHOICES['put_back']).format(place=place)
            out.append({'choice': f'{PUT_BACK}:{sentence_id}', 'label': label, 'text': '',
                        'op': {'op': ANSWER, 'question': run['id'], 'choice': PUT_BACK, 'sentence': sentence_id,
                               'key': run['key']}})
        out.append({'choice': LEAVE_OUT, 'label': RUN_CHOICES['leave_out'], 'text': '',
                    'op': {'op': ANSWER, 'question': run['id'], 'choice': LEAVE_OUT, 'key': run['key']}})
        return out

    def _left_groups(self, positions) -> list:
        """D811 (2): ``positions`` (a part's left-out words) in runs, each one owner's - his edit's or one entry's - with
        its reason's label: [(run, label)] in transcript order."""
        out = []
        for position in positions:
            owner = self.owner.get(position)
            if owner is None:
                continue
            label = REASON_LABELS[EDITED] if owner[0] in (EDITED, REASKED) \
                else REASON_LABELS.get(self.entry_by_key[owner[1]].reason, '')
            if out and out[-1][2] == owner and position == out[-1][0][-1] + 1:
                out[-1][0].append(position)
            else:
                out.append(([position], label, owner))
        return [(run, label) for run, label, _owner in out]

    def _left_out_words(self, opened, numbering) -> list:
        """The fixed words of a row item (D811 (2), (3)): the part quoted, its left-out word groups and their reasons,
        what the row prints; each mark's words; and, while a read could not be made, that it could not."""
        info = self.parts[opened['part']]
        section = self.template.section[info['section']]
        quote = self.words_of(info['positions'])
        said = [LEFT_OUT_WORDS['row'].format(place=self._row_place(opened['row'], numbering), quote=quote)
                if opened['row'] else LEFT_OUT_WORDS['before'].format(section=section['title'], quote=quote)]
        said.append(LEFT_OUT_WORDS['out'].format(groups=', '.join(
            LEFT_OUT_WORDS['group'].format(words=self.words_of(run), reason=label)
            for run, label in self._left_groups(opened['left_out']))))
        said.append(LEFT_OUT_WORDS['elsewhere'])
        if opened['row']:
            said.append(LEFT_OUT_WORDS['prints'].format(row=opened['text']) if opened['text']
                        else LEFT_OUT_WORDS['prints_nothing'])
        kinds = [mark.split(':')[0] for mark in opened['marks']]
        if 'start' in kinds:
            said.append(LEFT_OUT_WORDS['start'])
        if 'content' in kinds:
            said.append(LEFT_OUT_WORDS['content_row'] if opened['row'] else LEFT_OUT_WORDS['content_before'])
        if self.starts_unread:
            said.append(LEFT_OUT_WORDS['starts_unread'])
        covering = next((check for check in reversed(self.line_checks) if check['context'] == self.line_context), None)
        if covering is not None and any(verdict['id'] == opened['part'] and verdict['answer'] == PART_UNCHECKED
                                        for verdict in covering.get('parts', ())):
            said.append(LEFT_OUT_WORDS['content_unread'])
        if opened['delete_says']:
            said.append(opened['delete_says'])
        return said

    def _delete_says(self, state) -> str:
        """The lead's D818 (E): what a row item's own Delete the row takes out and leaves out - the row's line, and every
        word of its part it asks or carries as marked, quoted run by run ('' for a part before a table's first row,
        which has no Delete)."""
        if not state['row']:
            return ''
        runs, run = [], []
        for position in sorted(set(state['undecided']) | set(state['carried'])):
            if run and position != run[-1] + 1:
                runs.append(run)
                run = []
            run.append(position)
        if run:
            runs.append(run)
        words = ', '.join(f"'{self.words_of(each)}'" for each in runs)
        return LEFT_OUT_WORDS['delete'].format(row=state['text'], words=words) if state['text'] \
            else LEFT_OUT_WORDS['delete_nothing'].format(words=words)

    def _left_out_choices(self, opened) -> list:
        """A row item's answers (D811 (2)), none pre-selected: Keep the row as printed (his override of this exact line,
        its left-out words and the marks shown), Edit each cell (an Edit of the words it prints, or Type it in an empty
        one: typed, never matched), Delete the row, Add a row (the table's own, of his typed words); a part before a
        table's first row: Keep the table as printed, Add a row."""
        part, section_key = opened['part'], opened['section']
        add = {'choice': f'add_row:{section_key}', 'label': LEFT_OUT_CHOICES['add_row'], 'text': '',
               'op': {'op': ADD_ROW, 'section': section_key}}
        if not opened['row']:  # D818 (F): Keep the table as printed is tied to the table as it prints (its row lines)
            return [{'choice': f'{KEEP_PRINTED}:{part}', 'label': LEFT_OUT_BEFORE_CHOICES['keep'], 'text': '',
                     'op': {'op': KEEP_PRINTED, 'part': part, 'text': opened['text']}}, add]
        _key, _index, item = self.find_item(opened['row'])
        out = [{'choice': f'{KEEP_PRINTED}:{part}', 'label': LEFT_OUT_CHOICES['keep'], 'text': '',
                'op': {'op': KEEP_PRINTED, 'part': part, 'text': opened['text']}}]
        for column, title in self.template.section[section_key]['columns']:
            cell = next((sentence for sentence in item.sentences if sentence.column == column), None)
            if cell is not None and self.sentence_text(cell):
                out.append({'choice': f'edit:{cell.id}', 'label': LEFT_OUT_CHOICES['edit'].format(column=title),
                            'text': 'text', 'op': {'op': 'edit', 'sentence': cell.id}})
            else:
                out.append({'choice': f'type:{item.id}:{column}', 'label': LEFT_OUT_CHOICES['edit'].format(column=title),
                            'text': 'text', 'op': {'op': TYPE_CELL, 'item': item.id, 'column': column}})
        # D818 (E): its own Delete the row names its part - the only Delete of the row while the item asks words
        out.append({'choice': f'delete_item:{item.id}', 'label': LEFT_OUT_CHOICES['delete_row'], 'text': '',
                    'op': {'op': 'delete_item', 'item': item.id, 'part': part}})
        out.append(add)
        return out

    def _within(self, positions) -> str:
        """D811 (2): the part - its row item's id - holding ``positions`` (a list entry's), when every one of them stands
        in a part; else '' (every entry of a note without a table)."""
        if self.label_mode is not None:
            return ''  # D828: no part names an item
        parts = {self.part_of.get(position) for position in positions}
        return parts.pop() if len(parts) == 1 and None not in parts else ''

    def _entry_shown(self, entry, location) -> dict:
        labels = self.choice_labels(entry)
        offers = []
        for sentence_id in entry.offers:
            section, item_id, text = location.get(sentence_id, (None, '', ''))
            found = self.find_item(item_id)
            number = None
            if found is not None:
                for block in next((s['blocks'] for s in self.composition['sections'] if s['key'] == found[0]), ()):
                    if block['item'] == item_id:
                        number = block['number']
            offers.append({'sentence': sentence_id, 'section': section['key'] if section else '',
                           'section_title': section['title'] if section else '', 'item': item_id,
                           'item_number': number, 'text': text})
        decision = entry.decision
        return {'kind': entry.kind, 'reason': entry.reason, 'reason_label': REASON_LABELS.get(entry.reason, ''),
                'decided': decision is not None, 'decision': decision[1] if decision else '',
                # the lead's D885 (3): a used entry's one Leave it out names every place it takes its words out of
                'choices': [{'choice': choice, 'label': labels.get(choice, CHOICE_LABELS.get(choice, ''))}
                            for choice in self.choices(entry)],
                'offers': offers if decision is None else [],
                # D859 (N3): the kept copy shown only beside Keep both / Keep the printed one - a used entry's card names
                # no copy as kept (another row's or sentence's copy says nothing of what its Leave it out takes out); the
                # lead's D862 (L), R10-VIEW-2: nor once it is decided - after its Leave it out took its words out of the
                # note, a kept copy elsewhere read as if they still printed
                'kept_as': list(entry.kept_as) if entry.kept_as and self.valid_link(entry) and not entry.used
                and not entry.used_entry else [],
                'kept_as_words': self.words_of(entry.kept_as)
                if entry.kept_as and self.valid_link(entry) and not entry.used and not entry.used_entry else '',
                'used_positions': list(entry.used)}


def _stored_answer(answer, template: TemplateView) -> dict:
    """The stored answer checked against its own shape and the draft's template; Unreadable('answer') otherwise. A
    note-answer@1 (or a record naming no schema) is read as it always was. A note-answer@2 - or, since lane B's B6j, a
    note-answer@3, every source and set-aside entry of which carries its `tags` (a list of strings; neither @1 nor @2 ever
    holds the key: one that does is refused) - is a table template's answer
    (dictation.note.schema; the lead's D777), and only a table template's, as the reader stores one: each item says
    whether it is a row (`row`, true or false); a row stands only in a table section, before that section's other items,
    and holds at least one cell; each sentence names its `column` - a row's one of its section's columns, every other
    sentence's NOT_A_CELL. A row may give one column more than one cell, as the writer gave them (the reader stores them
    so); Evaluation._one_cell_a_column holds them as one, after they claimed their words. No other schema is read."""
    def need(condition):
        if not condition:
            raise Unreadable('answer')
    need(isinstance(answer, Mapping))
    for key in ('template_fit', 'sections', 'facts', 'set_aside'):
        need(key in answer)
    stored_as = answer.get('schema', STORED_SCHEMA)
    need(stored_as == STORED_SCHEMA or table_answer(stored_as))
    tabled = table_answer(stored_as)
    labelled = labelled_answer(stored_as)  # lane B's B6j: @3 carries the writer's tags on every source and entry
    need(tabled == any(section['columns'] for section in template.sections))  # as the reader: exactly a table's
    fit = answer['template_fit']
    need(isinstance(fit, Mapping) and type(fit.get('fits')) is bool and isinstance(fit.get('better_template'), str))
    seen_sections, seen_ids = set(), set()

    def source_ok(source):
        # @3: tags, a list of strings, on every source; @1 and @2 never carry the key (as the reader stores them)
        return isinstance(source, Mapping) and isinstance(source.get('segment'), str) and \
            isinstance(source.get('words'), str) and (
                isinstance(source.get(TAGS), list) and all(isinstance(tag, str) for tag in source[TAGS])
                if labelled else TAGS not in source)
    need(isinstance(answer['sections'], list))
    for section in answer['sections']:
        need(isinstance(section, Mapping) and section.get('section') in template.section)
        need(section['section'] not in seen_sections)
        seen_sections.add(section['section'])
        need(isinstance(section.get('items'), list))
        columns = {column for column, _ in template.section[section['section']]['columns']}
        sentences_begun = False  # a table's rows come before its section's other items
        for item in section['items']:
            need(isinstance(item, Mapping) and isinstance(item.get('id'), str) and item['id'] not in seen_ids)
            seen_ids.add(item['id'])
            need(isinstance(item.get('sentences'), list))
            row = False
            if tabled:  # a row outside a table section fails its cells' check below: that section has no column
                row = item.get('row')
                need(type(row) is bool)
                need(not row or (not sentences_begun and bool(item['sentences'])))
                sentences_begun = sentences_begun or not row
            for sentence in item['sentences']:
                need(isinstance(sentence, Mapping) and isinstance(sentence.get('id'), str))
                need(sentence['id'] not in seen_ids and isinstance(sentence.get('text'), str))
                seen_ids.add(sentence['id'])
                need(isinstance(sentence.get('sources'), list) and sentence['sources'])
                need(all(source_ok(source) for source in sentence['sources']))
                if tabled:
                    column = sentence.get('column')
                    need(isinstance(column, str) and (column in columns if row else column == NOT_A_CELL))
    need(isinstance(answer['facts'], list))
    for fact in answer['facts']:
        need(isinstance(fact, Mapping) and fact.get('fact') in template.fact and fact.get('status') in STATUS)
        need(type(fact.get('item_number')) is int and fact['item_number'] >= 0)
        need(isinstance(fact.get('sources'), list) and all(source_ok(source) for source in fact['sources']))
        need(isinstance(fact.get('missing'), str))
    need(isinstance(answer['set_aside'], list))
    for entry in answer['set_aside']:
        need(isinstance(entry, Mapping) and isinstance(entry.get('id'), str) and entry['id'] not in seen_ids)
        seen_ids.add(entry['id'])
        need(entry.get('why') in WHY and source_ok(entry))
        need(isinstance(entry.get('kept_as'), list) and all(source_ok(source) for source in entry['kept_as']))
    return answer


def _line_result(op):
    """One line check's result as the dictation loop appends it ({op, state, kind, context, run, job, lines: [{id, text,
    anchor, verdict, quote, source}], and `rows`: [{id, text, verdict, quote, source}] when it read table rows - BP-10; a
    record without `rows` read none), or None when it is not of that shape."""
    if not isinstance(op.get('context'), str) or not isinstance(op.get('lines'), list) \
            or op.get('state') not in ('checked', 'not_checked') or not isinstance(op.get('rows', []), list):
        return None
    lines = []
    for line in op['lines']:
        if not isinstance(line, Mapping) or not isinstance(line.get('id'), str) or not isinstance(line.get('text'), str) \
                or not isinstance(line.get('anchor'), str) or line.get('verdict') not in (AGREES, CONTRADICTED, UNCHECKED) \
                or not isinstance(line.get('quote'), str) or line.get('source') not in LINE_SOURCES:
            return None
        if line['verdict'] == CONTRADICTED and not line['quote']:
            return None
        lines.append({key: line[key] for key in ('id', 'text', 'anchor', 'verdict', 'quote', 'source')})
    rows = []
    for row in op.get('rows', []):
        if not isinstance(row, Mapping) or not isinstance(row.get('id'), str) or not isinstance(row.get('text'), str) \
                or row.get('verdict') not in (AGREES, DOUBTED, UNCHECKED) or not isinstance(row.get('quote'), str) \
                or row.get('source') not in ROW_SOURCES:
            return None
        if row['verdict'] == DOUBTED and not row['quote']:
            return None
        rows.append({key: row[key] for key in ('id', 'text', 'verdict', 'quote', 'source')})
    # the lead's D811 (3): `parts`, each row item's answer to the content question ({id, text, left_out, answer}), and
    # `starts`, the row-start read ({state, kind, positions}) - a record without them read neither
    parts = []
    if not isinstance(op.get('parts', []), list):
        return None
    for part in op.get('parts', []):
        if not isinstance(part, Mapping) or not isinstance(part.get('id'), str) or not isinstance(part.get('text'), str) \
                or not isinstance(part.get('left_out'), list) \
                or any(type(position) is not int for position in part['left_out']) \
                or part.get('answer') not in SAYS + (PART_UNCHECKED,):
            return None
        parts.append({key: part[key] for key in ('id', 'text', 'left_out', 'answer')})
    starts = op.get('starts')
    if starts is not None:
        if not isinstance(starts, Mapping) or starts.get('state') not in (STARTS_READ, STARTS_NOT_READ) \
                or not isinstance(starts.get('kind'), str) or not isinstance(starts.get('positions'), list) \
                or any(type(position) is not int for position in starts['positions']):
            return None
        starts = {key: starts[key] for key in ('state', 'kind', 'positions')}
    return {'state': op['state'], 'kind': op.get('kind') or '', 'context': op['context'], 'lines': lines, 'rows': rows,
            'parts': parts, 'starts': starts}


def _table_check_result(op, size):
    """Lane B's B6k: one table check record as the dictation loop appends it (dictation.note.labels.check_record) -
    {state, disputes: [{sentence, table, item, column, printed, heard, answer}]}, positions within the transcript's
    ``size`` words, `printed` never empty, an answer of CHECK_ANSWERS - or None when it is not of that shape (passed over:
    the draft then reads as one whose check ended with no record)."""
    disputes = op.get('disputes')
    if op.get('state') not in (TABLE_CHECKED, TABLE_NOT_CHECKED) or not isinstance(disputes, list):
        return None
    read = []
    for dispute in disputes:
        if not isinstance(dispute, Mapping) or any(not isinstance(dispute.get(key), str)
                                                   for key in ('sentence', 'table', 'item', 'column')) \
                or dispute.get('answer') not in CHECK_ANSWERS:
            return None
        printed, heard = dispute.get('printed'), dispute.get('heard')
        if not isinstance(printed, list) or not isinstance(heard, list) or not printed \
                or any(type(at) is not int or not 0 <= at < size for at in printed + heard):
            return None
        read.append({key: dispute[key] for key in ('sentence', 'table', 'item', 'column', 'answer')}
                    | {'printed': list(printed), 'heard': list(heard)})
    return {'state': op['state'], 'kind': op.get('kind') or '', 'disputes': read, 'runs': _check_runs(op.get('runs'), size)}


def _check_runs(raw, size) -> dict:
    """The lead's D958 (release 4.5): a table check record's `runs` - for each value cell the checker agreed with, the
    first and last transcript positions of the checker's own words for that value ({sentence id: [first, last]},
    dictation.note.labels.value_runs) - as {sentence id: (first, last)}. A record without it (release 4.4's) has none;
    a malformed one (not that shape, a position outside the transcript's ``size`` words, first after last) gives none
    at all: it drops the bold runs only, never the record, which a refusal would leave every row asked."""
    if not isinstance(raw, Mapping):
        return {}
    runs = {}
    for sentence_id, run in raw.items():
        if not isinstance(sentence_id, str) or not isinstance(run, list) or len(run) != 2 \
                or any(type(at) is not int for at in run) or not 0 <= run[0] <= run[1] < size:
            return {}
        runs[sentence_id] = (run[0], run[1])
    return runs


def _stored_run(raw):
    """A stored mark (D958: a cell's `value_run`, a row's `opener_run` - dictation.note.schema's two labels, first and
    last) as (first, last), or None for none or for anything else: a mark never makes a draft unreadable, and an
    invalid one prints its cell plain."""
    if isinstance(raw, (list, tuple)) and len(raw) == 2 and all(isinstance(label, str) and label for label in raw):
        return raw[0], raw[1]
    return None


def _to_last_kept(run, ordered, kept):
    """D957 on both sides of the bold comparison (the Dictation refutation's refute:false-green, LOW): ``run`` (first,
    last) with its last position moved back to the cell's last word the trim leaves - ``ordered`` the cell's printed
    positions, ``kept`` how many of them trim_end leaves - when every transcript position after that word up to
    ``last`` is one of the cell's words the trim drops (nothing but END_MARKS, D957/D958); any other run as it is: a
    run past the cell, over a word the cell does not print, or over a mark word inside the cell (one the trim keeps)."""
    if run is None or not kept or kept >= len(ordered):
        return run
    first, last = run
    tail, dropped = ordered[kept - 1], set(ordered[kept:])
    if first <= tail < last and all(position in dropped for position in range(tail + 1, last + 1)):
        return first, tail
    return run


def _same_run(one, other, ordered, kept) -> bool:
    """cell_strong's agreement of the checker's run ``one`` and the writer's mark ``other`` (each (first, last) or None)
    in a cell of printed positions ``ordered``, ``kept`` of which the trim leaves: both given and equal once each is
    moved back over the cell's trailing words the trim drops (_to_last_kept), so two runs that print the same words
    agree, and nothing else does."""
    return one is not None and other is not None \
        and _to_last_kept(tuple(one), ordered, kept) == _to_last_kept(tuple(other), ordered, kept)


def _could_agree(one, other, words) -> bool:
    """_record_could_bold's rule (read before the claim, so with no cell's positions): ``one`` and ``other`` (each
    (first, last) or None) given, the same first position, and every transcript word strictly after the smaller last
    up to the larger one nothing but END_MARKS - WIDER than _same_run (every pair it finds agreeing is such a pair), so
    a record that could make a cell bold is never counted silent."""
    if one is None or other is None or one[0] != other[0]:
        return False
    low, high = sorted((one[1], other[1]))
    return all(0 <= position < len(words) and not words[position].text.rstrip(END_MARKS)
               for position in range(low + 1, high + 1))


def _judgement(text, asked) -> str:
    """The lead's D818 (A): a content judgement's content - the row line and the words it was given for - as the 16 hex
    digits that name its mark (`content:<them>`), never the id of the check that gave it."""
    return hashlib.sha256(json.dumps([text, list(asked)], separators=(',', ':'), ensure_ascii=False)
                          .encode('utf-8')).hexdigest()[:16]


def evaluate(template, answer, segments, *, acts=(), typed=None, name_to_print='', username='', other_templates=None,
             practice_name='', checking=False, labels=None, table_check=None) -> Evaluation:
    """One draft checked from scratch: ``template`` (lane T's record of the draft's own version), ``answer`` (the stored
    answer, schema.read_answer's), ``segments`` (the confirmed transcript's), ``acts`` (('edit', id, op) and
    ('decision', id, start, end, choice, data), any order), ``typed`` (the six fields as started), the name to print
    in force and the account's username, ``other_templates`` ({id: print title} of the other enabled templates) and the
    letterhead. Never raises for the draft's own shape: an Evaluation with readable False instead."""
    evaluation = Evaluation()
    try:
        evaluation.build(template, answer, segments, acts, typed, name_to_print, username, other_templates,
                         practice_name, checking=checking, labels=labels, table_check=table_check)
    except Unreadable as refused:
        evaluation.readable, evaluation.reason = False, refused.reason
        evaluation.open = [{'id': 'unreadable', 'kind': 'unreadable', 'reason': refused.reason}]
    return evaluation


# --- the acts, validated on the state they would change ---------------------------------------------------------------

def _exact(raw, required, optional=()):
    keys = set(raw)
    if not set(required) <= keys or not keys <= set(required) | set(optional):
        raise OpRefused('shape')


def _sentence(evaluation, sentence_id):
    found = evaluation.find_sentence(sentence_id) if isinstance(sentence_id, str) else None
    if found is None:
        raise OpRefused('missing')
    return found


def _not_held(evaluation, sentence_id):
    if evaluation.holds.get(sentence_id):
        raise OpRefused('held')


def _position_span(evaluation, raw):
    start, end = raw.get('start'), raw.get('end')
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(evaluation.transcript.words):
        raise OpRefused('shape')
    return start, end


def validate_op(evaluation: Evaluation, raw) -> tuple:
    """(kind, stored) for one act the doctor sent - ('edit', the NoteEdit op) or ('decision', its fields) - checked on
    the current state; OpRefused when it may not be made (see the module and V1-D-20 point 4). The lead's D838 (C): on a
    table note whose rows are checked by eye ``stored`` also records the claim rule the act is made under (TABLE_CLAIM;
    the page never sends one: an act naming it is refused 'shape'); the lead's D859 (N) and D862 (R): on a note without a
    table read under NOTE_CLAIM (`note_rule`) every act of his but a typed field's [Edit] records it, stored under CLAIMED
    - an edit as {op: CLAIMED, claim, act: the edit}, a decision {start, end, choice: CLAIMED, claim, act: his choice,
    sentence} - a kind release 4.2's and 4.3's replay refuses, so after a switch-back their code reads the draft
    unreadable and never signs it on other copies of the words; a typed field's [Edit], and every act on any other note
    without a table (one read under release 4.2's claim), is stored exactly as release 4.2 stores it - a used entry's
    one Leave it out among them, however many places it names (the lead's D885 (3); B6i's 'leave_out_of:<sentence>' is
    no choice: refused 'choice'). The page never sends CLAIMED: an edit naming it is refused 'shape', a decision
    'choice'."""
    kind, stored = _validated(evaluation, raw)
    if evaluation.by_eye:
        stored = dict(stored, claim=TABLE_CLAIM)
    elif evaluation.note_rule and not (kind == 'edit' and stored['op'] == FIELD_EDIT):
        # D859 (N), D862 (R): a note without a table whose claim the set-asides chosen first change - stored under CLAIMED
        stored = ({'op': CLAIMED, 'claim': evaluation.note_rule, 'act': stored} if kind == 'edit'
                  else dict(stored, choice=CLAIMED, claim=evaluation.note_rule, act=stored['choice']))
    return kind, stored


def decision_data(evaluation: Evaluation, stored) -> dict:
    """What a NoteDecision stores in `data` for validate_op's decision ``stored``: the last edit's id when it was made
    (`after_edit`), the sentence its Put it back names, and - the lead's D838 (C) - the claim rule it was made under (a
    table note checked by eye; since the lead's D859 (N), a note without a table read under NOTE_CLAIM, whose decision is
    stored under CLAIMED with his own choice here, `act` - the lead's D862 (R); any other note without a table stores
    exactly what release 4.2 stores)."""
    data = {'after_edit': evaluation.last_edit}
    for key in ('sentence', 'claim', 'act'):
        if key in stored:
            data[key] = stored[key]
    return data


# --- the answer guard: an answer changes only what it names (the lead's D885 (4), lane B's B6j) --------------------------
# Admission only: the note route (dictation.views_note.note_edit) reads the state the act makes and refuses it, 409
# 'unnamed', when it changed a place the pressed answer does not name (G1), when a used entry's Leave it out left its words
# in a place it named (G2), or when the note is unreadable after it (G3). Never at replay; nothing filters the offers.

def _unwrapped(kind, stored) -> tuple:
    """(the act's own op or choice, its own fields): an act stored under CLAIMED (the lead's D862 (R)) read as the one it
    records."""
    if kind == 'edit':
        act = stored['act'] if stored.get('op') == CLAIMED and isinstance(stored.get('act'), Mapping) else stored
        return act.get('op'), act
    return (stored['act'] if stored.get('choice') == CLAIMED else stored.get('choice')), stored


def answer_names(evaluation: Evaluation, kind, stored) -> frozenset:
    """The places the PRESSED answer names, read from the state it was pressed on - the state its label was drawn from:
    each an atom - ('s', id) a sentence or cell; ('item', id) an item or row with all it holds; ('slot', item, column) a
    row's cell, printed or not; ('line', id) a fixed line; ('field', name) a typed field; ('fact', key, item) a fact's
    slot; ('gap', section) a section's gap answer; ('new', section) what the act itself adds to that section. Edit, Delete
    and Keep as your own: its sentence; Delete the row: its row; a used-twice item's Keep it in: every place the item
    shows; Put it back: the sentence it names (a used entry's Keep it in the note: nothing printed); a used entry's Leave
    it out: every place printing its words now - the places its label names (Evaluation._used_places, as choice_labels
    reads them); Keep the line, Remove it: its line and the answer it prints (a gap's or a fact's); a gap's answer: its
    section's line; a fact's answer: its slot and line; a field's [Edit]: the field; Type it: its cell; Add a row: its table's new row; the parked acts (as it ships no
    item offers one): their own row, or the sentence they put words back into."""
    act, fields = _unwrapped(kind, stored)
    names = set()
    if kind == 'decision':
        if act == PUT_BACK and fields.get('sentence'):
            names.add(('s', fields['sentence']))
        elif act == LEAVE_OUT:
            entry = evaluation.entry_by_key.get((fields.get('start'), fields.get('end')))
            if entry is not None and entry.used:
                names.update(('s', sentence_id) for sentence_id in evaluation._used_places(entry))
        return frozenset(names)
    if act in ('edit', 'delete', 'keep_own'):
        names.add(('s', fields.get('sentence')))
    elif act == 'delete_item':
        names.add(('item', fields.get('item')))
    elif act == 'place':
        twice = next((item for item in evaluation.open if item['kind'] == 'used_twice'
                      and (item['start'], item['end']) == (fields.get('start'), fields.get('end'))), None)
        names.update(('s', sentence_id) for sentence_id in (twice['sentences'] if twice else [fields.get('sentence')]))
    elif act == 'fact':
        section = (evaluation.template.fact.get(fields.get('fact')) or {}).get('section', '')
        names.update({('fact', fields.get('fact'), fields.get('item')),
                      ('line', f"fact:{fields.get('fact')}:{fields.get('item')}"), ('new', section)})
    elif act == 'gap':
        names.update({('gap', fields.get('section')), ('line', f"gap:{fields.get('section')}"),
                      ('new', fields.get('section'))})
    elif act == 'field':
        names.add(('field', fields.get('field')))
    elif act in (KEEP_LINE, REMOVE_LINE):
        line = fields.get('line') or ''
        names.add(('line', line))
        if line.startswith('gap:'):  # a fixed line is an answer's printed form: Remove it takes that answer out with it
            names.add(('gap', line[len('gap:'):]))
        elif line.startswith('fact:'):
            fact, _, item = line[len('fact:'):].partition(':')
            names.add(('fact', fact, item))
    elif act == TYPE_CELL:
        names.add(('slot', fields.get('item'), fields.get('column')))
    elif act == ADD_ROW:
        names.add(('new', fields.get('section')))
    elif act in (KEEP_STRETCH, KEEP_ROW):
        names.add(('item', fields.get('row')))
    elif act == KEEP_PRINTED:
        names.add(('item', (evaluation.parts.get(fields.get('part')) or {}).get('row')))
    elif act == ANSWER:
        if fields.get('sentence'):
            names.add(('s', fields['sentence']))
        asked = next((item for item in evaluation.open if item['id'] == fields.get('question')), None) or {}
        names.update(('item', row) for row in asked.get('rows') or ())
    return frozenset(names)


def _places_of(evaluation: Evaluation) -> dict:
    """{atom: (its value, (section, item, column))} of every place an act can change (answer_names' atoms)."""
    out = {}
    for key in evaluation.template.section_keys:
        for item in evaluation.sections[key]:
            out[('item', item.id)] = (True, (key, item.id, ''))
            for sentence in item.sentences:
                out[('s', sentence.id)] = ((sentence.kind, evaluation.sentence_text(sentence),
                                            tuple(sorted(sentence.positions))),
                                           (key, item.id, sentence.column if item.row else ''))
    for line in evaluation.fixed_lines:
        out[('line', line['id'])] = ((line['text'],), (line['section'], line['item'], ''))
    for name, value in evaluation.typed.items():
        out[('field', name)] = (value, ('', '', ''))
    for (fact, item), (_act, answer) in evaluation.doctor_answers.items():
        out[('fact', fact, item)] = (answer, ((evaluation.template.fact.get(fact) or {}).get('section', ''), item, ''))
    for key, (_act, answer) in evaluation.gap_answers.items():
        out[('gap', key)] = (answer, (key, '', ''))
    return out


def changed_places(before: Evaluation, after: Evaluation) -> dict:
    """{atom: (section, item, column)} of every place whose value changed, appeared or vanished from ``before`` to
    ``after``: a sentence or cell by its kind, text and positions (positions alone count), an item or row added or
    removed, a fixed line's text, a typed field, a fact's or a gap's answer."""
    old, new = _places_of(before), _places_of(after)
    return {atom: (new.get(atom) or old.get(atom))[1] for atom in set(old) | set(new)
            if old.get(atom, (None,))[0] != new.get(atom, (None,))[0]}


def answer_guard(before: Evaluation, after, kind, stored) -> str:
    """'' when the act ``stored`` (validate_op's, made on ``before``) changed only what its answer names in ``after``,
    the state it makes; else the first code found - 'G3' the note unreadable after it, 'G1' a changed place it does not
    name (a place covered by its item's, its section's or its cell's name; a fixed line by its finding's sentence named;
    a sentence or item the act itself adds by its section's ('new', section); a section's 'Not documented.' line - which
    prints only while the section prints nothing else - by any place the act names in that section or adds to it), 'G2'
    a used entry's Leave it out leaving its words in a place it named."""
    if after is None or not after.readable:
        return 'G3'
    names = answer_names(before, kind, stored)
    act, fields = _unwrapped(kind, stored)
    old = _places_of(before)
    named_items = {old[atom][1][1] for atom in names if atom[0] == 's' and atom in old}
    named_sections = ({old[atom][1][0] for atom in names if atom in old}
                      | {atom[1] for atom in names if atom[0] in ('new', 'gap', 'section')}
                      | {old[('item', atom[1])][1][0] for atom in names if atom[0] == 'slot' and ('item', atom[1]) in old})
    for atom, (section, item, column) in changed_places(before, after).items():
        if atom in names or ('section', section) in names or (item and ('item', item) in names) \
                or (column and ('slot', item, column) in names):
            continue
        if atom[0] == 'line' and item and item in named_items:  # a finding's fixed line prints with its item
            continue
        if atom[0] == 'line' and atom[1] == f'gap:{section}' and section in named_sections:
            continue  # a section's 'Not documented.' line: the section's emptiness, changed by what changes the section
        if atom not in old and ('new', section) in names:  # what the act itself adds to its section
            continue
        return 'G1'
    if kind == 'decision' and act == LEAVE_OUT:
        entry = before.entry_by_key.get((fields.get('start'), fields.get('end')))
        if entry is not None and entry.used:
            for sentence in after.dictated():
                if ('s', sentence.id) in names and set(entry.used) & sentence.positions:
                    return 'G2'
    return ''


def act_name(kind, stored) -> str:
    """The act's own name for the note route's audit row: an edit's op, a decision's choice - for an act stored under
    CLAIMED (the lead's D862 (R)), the one it wraps, so the audit names what he did as it always has."""
    if kind == 'edit':
        return stored['act']['op'] if stored.get('op') == CLAIMED else stored['op']
    return stored['act'] if stored.get('choice') == CLAIMED else stored['choice']


def _validated(evaluation: Evaluation, raw) -> tuple:
    """validate_op's checks of one act on the current state, before the claim rule is recorded."""
    if not evaluation.readable:
        raise OpRefused('unreadable')
    if not isinstance(raw, Mapping):
        raise OpRefused('shape')
    kind = raw.get('op')
    if kind in (KEEP_PRINTED, KEEP_STRETCH, KEEP_ROW, TYPE_CELL, ADD_ROW, ANSWER, KEEP_ASIDE) \
            and not any(section['shape'] == TABLE for section in evaluation.template.sections):
        raise OpRefused('shape')  # IDEN-R5-1: an act of a table, on a note without one: release 4.2's answer
    if kind == 'edit':
        _exact(raw, ('op', 'sentence', 'text'))
        _, _, sentence = _sentence(evaluation, raw['sentence'])
        _not_held(evaluation, sentence.id)
        return 'edit', {'op': 'edit', 'sentence': sentence.id, 'text': typed_text(raw['text'])}
    if kind == 'delete':
        _exact(raw, ('op', 'sentence'))
        _, _, sentence = _sentence(evaluation, raw['sentence'])
        _not_held(evaluation, sentence.id)
        return 'edit', {'op': 'delete', 'sentence': sentence.id}
    if kind == 'keep_own':
        _exact(raw, ('op', 'sentence'))
        _, _, sentence = _sentence(evaluation, raw['sentence'])
        _not_held(evaluation, sentence.id)  # a held sentence refuses every change first (V1-D-20 point 4)
        if sentence.kind != DICTATED or not any(run is None for run in sentence.sources):
            raise OpRefused('choice')  # N2's resolution only: the writer's text is shown for a sentence not found
        try:
            text = typed_text(sentence.writer_text)
        except OpRefused:
            raise OpRefused('keep_own') from None
        return 'edit', {'op': 'keep_own', 'sentence': sentence.id, 'text': text}
    tabled = any(section['shape'] == TABLE for section in evaluation.template.sections)
    if kind == 'delete_item' and (not tabled or evaluation.label_mode is not None or evaluation.by_eye):
        # IDEN-R5-1: a note without a table names no part (release 4.2's answer); D828: nor a note its labels group;
        # D833 (B): nor a table note whose rows are checked by eye (no part, no row item)
        _exact(raw, ('op', 'item'))
        found = evaluation.find_item(raw['item']) if isinstance(raw['item'], str) else None
        if found is None:
            raise OpRefused('missing')
        for sentence in found[2].sentences:
            _not_held(evaluation, sentence.id)
        return 'edit', {'op': 'delete_item', 'item': found[2].id}
    if kind == ANSWER:
        # D828 (3): an open question's or run's answer, on its content as the page drew it (`key`)
        if not tabled or evaluation.label_mode is None:
            raise OpRefused('shape')
        _exact(raw, ('op', 'question', 'choice', 'key'), ('sentence',))
        opened = next((item for item in evaluation.open if item['kind'] in (QUESTION, RUN)
                       and item['id'] == raw['question']), None)
        if opened is None:
            raise OpRefused('missing')
        if raw['key'] != opened['key']:
            raise OpRefused('choice')
        stored = {'op': ANSWER, 'question': opened['id'], 'choice': raw['choice'], 'key': opened['key'],
                  'asked': list(opened['positions'])}
        if opened['kind'] == QUESTION:
            wanted = KEEP_TABLE if opened['question'] == QUESTION_UNPRINTED else KEEP_PRINTED
            if raw['choice'] != wanted or 'sentence' in raw:
                raise OpRefused('choice')
            return 'edit', dict(stored, marks=list(opened['marks']))
        if raw['choice'] == LEAVE_OUT and 'sentence' not in raw:
            return 'edit', stored
        if raw['choice'] == PUT_BACK and raw.get('sentence') in opened['offers']:
            return 'edit', dict(stored, sentence=raw['sentence'], positions=list(opened['positions']))
        raise OpRefused('choice')
    if kind == 'delete_item':
        _exact(raw, ('op', 'item'), ('part',))
        found = evaluation.find_item(raw['item']) if isinstance(raw['item'], str) else None
        if found is None:
            raise OpRefused('missing')
        for sentence in found[2].sentences:
            _not_held(evaluation, sentence.id)
        # the lead's D818 (E): while the row's row item asks words, its own Delete the row - which names them, and names
        # its part - is the row's only Delete; any other (the row line's, a marked item's, the row check's) is held,
        # pointing to the item (346bc02ea's refusal 'held')
        part = f'{LEFT_OUT}:{found[2].id}'
        asking = any(item['kind'] == LEFT_OUT and item['part'] == part for item in evaluation.open)
        if 'part' in raw:
            if raw['part'] != part or not asking:
                raise OpRefused('choice')
        elif asking:
            raise OpRefused('held', sentence='held_row')
        return 'edit', {'op': 'delete_item', 'item': found[2].id}
    if kind == 'place':
        _exact(raw, ('op', 'start', 'end', 'sentence'))
        start, end = _position_span(evaluation, raw)
        _, _, sentence = _sentence(evaluation, raw['sentence'])
        others = set()
        for position in range(start, end):
            holders = evaluation.printed.get(position, [])
            if sentence.id not in holders or len(holders) < 2:
                raise OpRefused('choice')
            others.update(holder for holder in holders if holder != sentence.id)
        for other in others:
            _not_held(evaluation, other)
        return 'edit', {'op': 'place', 'start': start, 'end': end, 'sentence': sentence.id}
    if kind == 'fact':
        _exact(raw, ('op', 'fact', 'item', 'answer'), ('text',))
        slot = next((s for s in evaluation.slots if s['slot'] == (raw['fact'], raw['item'])), None)
        if slot is None:
            raise OpRefused('missing')
        if raw['answer'] not in slot['choices']:
            raise OpRefused('choice')
        stored = {'op': 'fact', 'fact': raw['fact'], 'item': raw['item'], 'answer': raw['answer']}
        if raw['answer'] == ANSWER_TYPED:
            stored['text'] = typed_text(raw.get('text'))
        elif 'text' in raw:
            raise OpRefused('shape')
        return 'edit', stored
    if kind == 'gap':
        _exact(raw, ('op', 'section', 'answer'), ('text',))
        if not any(item['id'] == f"gap:{raw['section']}" for item in evaluation.open
                   if isinstance(raw['section'], str)):
            raise OpRefused('not_a_gap')
        stored = {'op': 'gap', 'section': raw['section'], 'answer': raw['answer']}
        if raw['answer'] == ANSWER_TYPED:
            stored['text'] = typed_text(raw.get('text'))
        elif raw['answer'] != LEAVE_OUT or 'text' in raw:
            raise OpRefused('shape')
        return 'edit', stored
    if kind == 'field':
        _exact(raw, ('op', 'field', 'value'))
        if raw['field'] not in FIELDS:
            raise OpRefused('shape')
        return 'edit', {'op': 'field', 'field': raw['field'], 'value': field_value(raw['field'], raw['value'])}
    if kind == 'decide':
        _exact(raw, ('op', 'start', 'end', 'choice'), ('sentence',))
        key = _position_span(evaluation, raw)
        entry = evaluation.entry_by_key.get(key)
        if entry is None or not (entry.listed or entry.used):
            raise OpRefused('missing')
        if entry.decision is not None:
            raise OpRefused('decided')
        if not isinstance(raw['choice'], str) or raw['choice'] not in evaluation.choices(entry):
            raise OpRefused('choice')
        stored = {'start': key[0], 'end': key[1], 'choice': raw['choice']}
        if raw['choice'] == PUT_BACK and entry.listed:
            if raw.get('sentence') not in entry.offers:
                raise OpRefused('choice')  # one of the sentences offered, neither preselected
            stored['sentence'] = raw['sentence']
        elif 'sentence' in raw:
            raise OpRefused('shape')
        return 'decision', stored
    if kind in (KEEP_LINE, REMOVE_LINE):
        # D609: an open line item's two answers, on that very check's finding (Keep) or the line itself (Remove)
        _exact(raw, ('op', 'line', 'text', 'check') if kind == KEEP_LINE else ('op', 'line'))
        opened = next((item for item in evaluation.open if item['kind'] == 'line' and item['line'] == raw['line']), None)
        if opened is None:
            raise OpRefused('missing')
        if kind == REMOVE_LINE:
            return 'edit', {'op': REMOVE_LINE, 'line': opened['line']}
        if raw['text'] != opened['text'] or type(raw['check']) is not int or raw['check'] != opened['check']:
            raise OpRefused('choice')
        return 'edit', {'op': KEEP_LINE, 'line': opened['line'], 'text': opened['text'], 'check': opened['check']}
    if kind == TYPE_CELL:
        # D792 (the lead's, after B1's second refutation): "Type it" in an empty cell of a row - one that prints nothing,
        # because the writer gave that column no words, his Delete took them, or its words were not found (N2) - his own
        # typed words, which print as an Edit's do (the column's one sentence, made his typed one); with the parked check
        # over each row on, the row as it then reads is checked again - never while rows are checked by eye, as it ships.
        # A cell that prints words is changed by its own Edit; nothing here moves a dictated word.
        _exact(raw, ('op', 'item', 'column', 'text'))
        found = evaluation.find_item(raw['item']) if isinstance(raw['item'], str) else None
        if found is None:
            raise OpRefused('missing')
        key, _, item = found
        column = raw['column']
        if not item.row or not isinstance(column, str) or column not in dict(evaluation.template.section[key]['columns']):
            raise OpRefused('choice')
        if any(cell.column == column and evaluation.sentence_text(cell) for cell in item.sentences):
            raise OpRefused('choice')
        text = typed_text(raw['text'])
        # The Dictation refutation (refute:clinical-text and refute:identity, LOW): a DICTATED cell that prints nothing
        # only because the trim took every word of it (each nothing but END_MARKS, D957/D958: a lone ',') prints those
        # words under release 4.4, whose replay ends on a type_cell into a cell that prints anything (Unreadable
        # ('replay')) - so after a switch-back the draft would be unreadable, his typed words and every act lost to
        # him. His words there are stored as an EDIT of that cell, which every release replays by its id exactly as this
        # one replays Type it on a dictated cell (its words taken out by the act, his typed text printed); a held cell
        # refuses it, as its Edit is refused. A column with no cell, or a cell of no words (N2), keeps type_cell.
        trimmed = next((cell for cell in item.sentences if cell.column == column and cell.kind == DICTATED
                        and cell.positions), None)
        if trimmed is not None:
            _not_held(evaluation, trimmed.id)
            return 'edit', {'op': 'edit', 'sentence': trimmed.id, 'text': text}
        return 'edit', {'op': TYPE_CELL, 'item': item.id, 'column': column, 'text': text}
    if kind == ADD_ROW:
        # D796 (1), the lead's: "Add a row" - a row of his own typed words at the END of a table of the note, one cell a
        # column he typed into (in the table's column order; a column he left blank is no cell), printed as his Type
        # it's words are; with the parked check over each row on, that check then reads it (BP-10) - never while rows are
        # checked by eye, as it ships. Nothing dictated is placed or moved.
        _exact(raw, ('op', 'section', 'cells'))
        section = evaluation.template.section.get(raw['section']) if isinstance(raw['section'], str) else None
        if section is None or section['shape'] != TABLE:
            raise OpRefused('choice')
        if not isinstance(raw['cells'], list):
            raise OpRefused('shape')
        columns, given = dict(section['columns']), {}
        for cell in raw['cells']:
            if not isinstance(cell, Mapping) or set(cell) != {'column', 'text'} or not isinstance(cell['column'], str) \
                    or not isinstance(cell['text'], str):
                raise OpRefused('shape')
            if cell['column'] not in columns or cell['column'] in given:
                raise OpRefused('choice')
            given[cell['column']] = cell['text']
        cells = [{'column': column, 'text': typed_text(given[column])} for column in columns
                 if given.get(column, '').strip()]
        if not cells:
            raise OpRefused('text')
        return 'edit', {'op': ADD_ROW, 'section': section['key'], 'cells': cells}
    if kind == KEEP_STRETCH:
        # D805 (e): a broken row's Keep the row - his override for the row as it then prints (the line the item said Keep
        # prints), its cells' words claimed where they were said; offered only when each such word is free. Like Keep the
        # row of the check (BP-10), never refused for a held cell: it takes no word out of any sentence - it only claims
        # words no sentence prints, and every entry is read again from the note it leaves
        _exact(raw, ('op', 'row', 'text'))
        state = evaluation.stretches.get(raw['row']) if isinstance(raw['row'], str) else None
        if state is None:
            raise OpRefused('missing')
        if state['keep'] is None or raw['text'] != state['keep']:
            raise OpRefused('choice')
        return 'edit', {'op': KEEP_STRETCH, 'row': state['item'].id, 'text': state['keep']}
    if kind == KEEP_PRINTED:
        # the lead's D811 (2), D818 (A): a row item's Keep the row as printed - his override for the row's exact line,
        # the words the item asked and the words it carried as marked (which stay out), and the marks it showed, by their
        # content; any change of them reopens the item. It takes no word out of any sentence and claims none, so - like
        # Keep the row - it is never refused for a held cell
        _exact(raw, ('op', 'part', 'text'))
        opened = next((item for item in evaluation.open if item['kind'] == LEFT_OUT and item['part'] == raw['part']), None)
        if opened is None:
            raise OpRefused('missing')
        if raw['text'] != opened['text']:
            raise OpRefused('choice')
        return 'edit', {'op': KEEP_PRINTED, 'part': opened['part'], 'text': opened['text'],
                        'asked': list(opened['positions']), 'carried': list(opened['carried']),
                        'marks': list(opened['marks'])}
    if kind == KEEP_ASIDE:
        # lane B's B6p (the lead's D912 P1): a set-aside entry's card's one answer, while its item is open - it changes
        # nothing in the note (answer_names: nothing named), and closes that item alone
        _exact(raw, ('op', 'entry'))
        opened = next((item for item in evaluation.open if item['kind'] == ASIDE and item['entry'] == raw['entry']), None)
        if opened is None:
            raise OpRefused('missing')
        return 'edit', {'op': KEEP_ASIDE, 'entry': opened['entry']}
    if kind == KEEP_ROW:
        # BP-10 (PARKED with the check over each row - no row item opens while rows are checked by eye, as it ships): a
        # row item's Keep the row, on that very check's finding of that row's exact text (as Keep the line); Delete the
        # row is delete_item, and his Edit and Delete of a cell are a sentence's
        _exact(raw, ('op', 'row', 'text', 'check'))
        opened = next((item for item in evaluation.open if item['kind'] == 'row' and item['row'] == raw['row']), None)
        if opened is None:
            raise OpRefused('missing')
        if raw['text'] != opened['text'] or type(raw['check']) is not int or raw['check'] != opened['check']:
            raise OpRefused('choice')
        return 'edit', {'op': KEEP_ROW, 'row': opened['row'], 'text': opened['text'], 'check': opened['check']}
    raise OpRefused('shape')


def apart_labels(places, verb='Keep it in') -> list:
    """The labels of a used-twice item's choices, ``places`` [(where, its sentence as it prints now)] in their order (the
    lead's D859 (B); since the lead's D862 (B), lane B's B6h, after round 10's R10-VIEW-1, with the words that tell two
    apart FIRST: a narrow screen cuts a label's end, and a screen reader reads it last). A choice no other shares 'Keep it
    in <where>' with keeps that label. Choices that share it are labelled by the words of their sentences that tell them
    apart: 'Keep it in “<its sentence from the first word that tells it from EVERY alike one>” (<where>)' - an ellipsis
    before the quote when that is not its first word, so two sentences beginning alike are told apart in the first words
    quoted - and, since the lead's D879 (lane B's B6i, round 11's R11-VIEW-2: the quote began where it parted from the
    LAST alike choice, and '…compressible.' hid the 'Left' that told 'Left vein compressible.' from 'Right vein
    compressible.'), when no one word tells it from every alike choice, from the first word at which it parts from ANY
    of them: no word that tells it apart is ever left out of its quote; sentences printing the same words, by their
    order first: '<k> of <n>: Keep it in <where>: “<the sentence>”'. Since the lead's D885 (3d) (lane B's B6j, round
    12's R12-VIEW-2: '…compressible.' for 'Great saphenous vein compressible.' ended 'Great saphenous vein at the knee
    compressible.' too) a quote never equals or ends another alike choice's sentence: it begins earlier until it does
    not. In notes with and without a table. ``verb`` the choice's own words before the place (leave_out_label: '' -
    the places a used entry's one Leave it out names)."""
    plain = [f'{verb} {where}' for where, _ in places]
    out = []
    for index, (where, text) in enumerate(places):
        alike = [other for other in range(len(places)) if other != index and plain[other] == plain[index]]
        words = text.split()
        if not alike:
            out.append(plain[index])
            continue
        same = [other for other in alike if places[other][1].split() == words]
        if same or not words:
            group = sorted([index] + same)
            out.append(f'{group.index(index) + 1} of {len(group)}: {verb} {where}: “{text}”')
            continue
        theirs = [places[other][1].split() for other in alike]
        telling = next((at for at in range(len(words))
                        if all(at >= len(each) or each[at] != words[at] for each in theirs)), None)
        start = min(telling if telling is not None else min(_shared_start(words, each) for each in theirs),
                    len(words) - 1)
        while start and any(_ends_with(each, words[start:]) for each in theirs):  # D885 (3d): R12-VIEW-2
            start -= 1
        out.append(f"{verb} “{'…' if start else ''}{' '.join(words[start:])}” ({where})".lstrip())
    for label in sorted(set(out)):  # two quotes still alike (one sentence's last word the next one's): by their order
        if out.count(label) > 1:
            group = [index for index, each in enumerate(out) if each == label]
            for rank, index in enumerate(group, 1):
                out[index] = f'{rank} of {len(group)}: {label}'
    return out


def _ends_with(words, tail) -> bool:
    """Whether the word list ``words`` ends with ``tail`` (R12-VIEW-2: a quote '…tail' fits every sentence ending so)."""
    return len(words) >= len(tail) and words[len(words) - len(tail):] == tail


def leave_out_label(places, verb) -> str:
    """The lead's D885 (3) (lane B's B6j): a used entry's ONE Leave it out, named by EVERY place it takes the words out
    of - ``places`` [(where, its sentence as it prints now)] in the note's order, ``verb`` its own words ('Leave it out';
    an identifier's 'Leave out'): '<verb> of A', '<verb> of A and B', '<verb> of all <n> places: A; B; C'. A place no
    other is named alike is named by its where; places named alike, by their sentences' words in quotes as apart_labels
    tells a used-twice item's choices apart ('“…at the knee compressible.” (Findings, item 1)'); places named alike two
    of which print the very same sentence - which no quote tells apart - once, by their where: the answer takes the words
    out of each."""
    names = []
    for where in dict.fromkeys(where for where, _ in places):
        alike = [text for each, text in places if each == where]
        if len(alike) == 1 or len(set(alike)) < len(alike):
            names.append(where)
        else:
            names += [name.strip() for name in apart_labels([(where, text) for text in alike], '')]
    if len(names) == 1:
        return f'{verb} of {names[0]}'
    if len(names) == 2:
        return f'{verb} of {names[0]} and {names[1]}'
    return f'{verb} of all {len(names)} places: ' + '; '.join(names)


def _shared_start(first, second) -> int:
    """How many words ``first`` and ``second`` begin with alike."""
    count = 0
    for one, other in zip(first, second):
        if one != other:
            break
        count += 1
    return count


def printed_sentences(block) -> str:
    """An item's sentences as the note prints them, on one line, without the item's number ('' for an item with none);
    a table's row, its one line (BP-11: note_document.printed_row over its cells, as every rendering prints it)."""
    if block.get('row'):
        return note_document.printed_row((cell['title'], cell['text']) for cell in block['cells'])
    return ' '.join(part['text'] for part in block['parts'] if part['kind'] in (DICTATED, TYPED))


def printed_block(block) -> str:
    """An item's sentences as the note prints them, on one line - `1. ` before a numbered item's - or '' for an item
    with none: the Note document the line check sends (dictation.note.linecheck.note_text) prints each item so."""
    sentences = printed_sentences(block)
    return (f"{block['number']}. {sentences}" if block['number'] else sentences) if sentences else ''


def printed_lines(composition) -> list:
    """Every item's sentences as printed, without its number (printed_sentences; R5R-REG-1 of the re-check, D635: a
    number is not words of the note - a renumbering changes it - so a quote never carries it; linecheck.read_answer
    takes a quote that began with it without it): the ONE reader of "in the note" - the line check's acceptance of a
    quote (linecheck.read_answer, a line's; a row's quote is his dictation's alone, ROW_SOURCES) and its item's label
    (quote_in_note) both read the note through
    it, as the Note document the reader is sent prints it (LCA-3 of repair 4's attack; R5-LC-2 of round 5, D627: a
    quote copied exactly from one printed line is a contradiction from the note, never "could not be checked"). A
    table's row is one printed line, its row line (printed_sentences)."""
    return [line for section in composition['sections'] for block in section['blocks'] if (line := printed_sentences(block))]
