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
claimed yet, else its first occurrence (a word claimed twice). A table's cells are no part of that order (the lead's
D805, below): they claim after it, by the anchored row rule, so a note without a table claims exactly as release 4.2.

**What prints** (N3, V1-D-2: every v1 section is exact). A dictated sentence prints its words - located and "kept by
you" - in transcript order, joined by one space; the first character upper-cased when it is a lower-case letter whose
capital is one character; one period added when the last character is not ".", "?" or "!". Nothing else changes, so a
dictated "?", "%" or "#" prints. The writer's own `text` never prints, except through the doctor's "keep as my own" (N2),
which makes the sentence his typed sentence, as an edit does.

**Tables** (the lead's D777; BUILD-PLAN 3.5). A table template's answer is stored as note-answer@2
(dictation.note.schema): each row an item of its section (`row`), each cell a sentence of its row with its `column` - so
every rule here holds a cell exactly as it holds a sentence: located (N2), claimed in the one order (a table's rows are
its section's first items, as stored), one run (N15), printed or on the list in exactly one entry (N17), used twice when
two print one word (N6), printable (N11), edited, deleted, put back and kept as his own by its id. Only what prints
differs: a cell prints its located words joined by one space and nothing else - no capital, no period added (BP-4:
print_cell). A table section composes as lane R reads one (dictation.render.note_document: its columns, its rows, then
what was said there that is no row's values and its fixed lines, BP-6), each row printed as one line (BP-11:
note_document.printed_row, the ONE row line - printed_sentences prints it, the review's row lines carry it with their
cells). A required table with nothing in it is a gap as any required section is; an optional one is left out. Before
Sign, D609's check reads each row as it prints too (BP-10: dictation.note.linecheck): a row it doubts, or could not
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
print as an Edit's do, and the row as it then reads is checked again; so every value of a table can be put into its
right cell by his typing it there. Put it back keeps release 4.2's meaning (the sentences printing the words just before
and just after the listed ones), a cell among them named by its row and column; no act moves dictated words into another
cell. His Add a row (ADD_ROW, the lead's D796 (1)) makes a row of his own typed words at a table's end - a value of a
row the writer never made then has its own row - and the check over each row reads it.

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

**The list** (N17, V1-D-20). Every position the composed body does not print as a located dictated word is on the
list, in exactly one entry: the latest edit of his that took it out of a sentence ("removed by your edit", decided by
that edit); else the first set-aside entry of the writer that covers it (its reason; must-act, one by one); else a run of
unclaimed words in one segment ("not placed in the note", N6; must-act) - but the words of a table's part are its row item's
(D811 (2), above): one item, no one-by-one answer; the entry names that item (`within`) and is drawn answered when every
item holding a word of it is. An undecided entry holds the sentences its Put it
back would offer - the one printing the nearest printed
dictated word before it and the one printing the nearest after it, in transcript order - and any sentence printing one
of its own words: an edit, a delete or a keep-as-own of a held sentence is refused (V1-D-20 point 4). No Seen (V1-D-27).
A self-correction's or a repetition's entry offers Keep both (Put it back, into release 4.2's places) and Keep the
printed one (Leave it out), and shows the kept words as words: there is no "Keep this one" (the lead's D800 (1), after
lane B's combined refutation, SELFCORR-1 to -3: it was the one act that deleted printed words its link found by a text
search, and three rounds of location rules each changed a value other than the one corrected) - the doctor who wants
the first version types it, by the Edit of that value. A Keep this one stored before D800 is read as not made: its entry
is open again and the note prints as before it (Evaluation._apply_decision; RETIRED_KEEP_THIS_ONE). The kept words a
self-correction's entry shows are the occurrence that follows its corrected words in their own segment (the lead's
D792 (3), MERGE-2: positions only); when that occurrence is not printed, the entry shows none. A repetition's kept copy
is located as release 4.2 locates it.

**Acts.** The doctor's edits (NoteEdit.op) and decisions (NoteDecision, stored by the entry's positions [start, end))
are replayed in the order they were made: an edit by its id, a decision after the edit whose id it recorded
(`after_edit`, the last edit's id when it was made, under the dictation's lock) and before any later edit. validate_op
refuses an act on the state it would change, and the same function's state is what N16 recomputes at signing. D811's
keep_printed records - since the lead's D818 (A) - the row line, the words the item asked, the words it carried as marked
and the marks it answered by their content, which validate_op takes from the item the page drew (one stored before D818,
tied to every left-out position and to marks by a check's id, is read as not made: the item is asked again); a
delete_item of a chained row decides its part's words, and while its row item asks words only the item's own (naming
its part) is taken (D818 (E)).

What the checks cannot catch is SPEC 3.6's list as revision 5 section 9 amends it: a word the speech engine missed or one
said outside a take (in neither the transcript nor the list); a whole run placed in the wrong section; a fact marked
`dictated` with words that do not show it (shown beside the fact); a misfit the writer calls a fit and names no other
template; the order of whole sentences; and in a table, a value under the wrong column or in the wrong row - a judgment
of meaning (D568), which BUILD-PLAN 3.6's check over each row and the doctor make - since the lead's D805 a value said
with another row is caught by position (the row is one stretch), but not one said in its own row's part under the wrong
column, nor identical words; two rows the writer merged (D807's named gap) leave the dropped row's words in one row's part,
which since D811 is one row item he answers, marked when a read finds a segment start there or that the words say more.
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
from .schema import (NOT_A_CELL, STATUS, STORED_SCHEMA, STORED_SCHEMA_TABLES, TABLE, UNSTORABLE, WHY, column_keys,
                     fact_item_id, field)

DICTATED, TYPED = 'dictated', 'typed'
PUT_BACK, LEAVE_OUT = 'put_back', 'leave_out'  # dictation.models.NoteDecision's
# D800 (1): no longer a choice of any entry; a decision stored with it before D800 is read as not made (_apply_decision)
RETIRED_KEEP_THIS_ONE = 'keep_this_one'
SET_ASIDE, UNPLACED, EDITED = 'set_aside', 'unplaced', 'edit'
SELF_CORRECTION = 'self_correction'
CORRECTIONS = (SELF_CORRECTION, 'repetition')
IDENTIFIER = 'identifier'
SENTENCE_ENDS = '.?!'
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
SAYS = ('yes', 'no', 'unsure')
MARKING_SAYS = ('yes', 'unsure')
PART_UNCHECKED = 'unchecked'
GONE_ROW = 'a row no longer in the note'
ANCHOR_PLACINGS = 512  # the placings of one row's anchor tried at most (its sources' copies combined); past it: none
FLAG_REASONS = {'not_dictated': 'Not in your dictation', 'partly': 'Only partly in your dictation',
                'not_checked': 'Not checked', 'answered_twice': 'Answered twice by the writer',
                'fact_not_found': 'Not found in your dictation', 'fact_not_in_note': 'Its words are not in the note',
                'found_elsewhere': 'Found in another place',
                'not_applicable_refused': 'Marked not applicable, which this question does not allow'}
SENTENCE_MARKS = {'not_found': 'Not found in your dictation', 'joined': 'Joined from two places in your dictation',
                  'unprintable': 'A character the note cannot print: {name}',
                  # LOSS-3 of B1's refutation: a cell's word wider than its column at every size down to lane R's least
                  # (note_pdf.too_wide) - never split in the PDF, so his to shorten or space before Sign
                  'too_wide': 'A word too wide to print in its column: {word}'}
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
                                'correct it.'}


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


def print_words(words) -> str:
    """N3: ``words`` (the transcript's own, in transcript order) joined by one space, the first character's case and at
    most one closing period the only changes."""
    text = ' '.join(words)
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
    joined by one space and nothing else - no capital, no period added; N3's two changes stay for sentences."""
    return ' '.join(words)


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


@dataclass
class Item:
    id: str
    section: str
    sentences: list
    origin: str = 'writer'                              # writer, answer (a fact's own item), gap
    row: bool = False                                   # a table's row, its sentences its cells (note-answer@2)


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
              checking=False, labels=None):
        self.checking = bool(checking)
        self.template = TemplateView(template)
        self.transcript = Transcript.read(segments)
        self.answer = _stored_answer(answer, self.template)
        self._read_labels(labels)
        self.typed = {name: (typed or {}).get(name, '') if isinstance(typed, Mapping) else '' for name in FIELDS}
        self.name_to_print = name_to_print or ''
        self.username = username or ''
        self.practice_name = practice_name
        self.other_templates = {key: value for key, value in (other_templates or {}).items()
                                if key != self.template.id}
        self._build_note()
        self._claim()
        self._one_cell_a_column()
        self._locate_links_and_facts()
        acts = list(acts)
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
        cover of every position; (NOT_READ, kind) - no valid read. A note without a table is never given labels."""
        if labels is None or not any(section['shape'] == TABLE for section in self.template.sections):
            return
        state, value = labels
        if state == LABELS_READ:
            from .labels import cover_of
            self.label_mode = LABELLED
            self.cover = cover_of(value, len(self.transcript.words))
        else:
            self.label_mode, self.label_kind = UNLABELLED, str(value or '')

    def _build_note(self):
        tabled = self.answer.get('schema') == STORED_SCHEMA_TABLES  # rows and cells: a note-answer@2's only
        by_key = {section['section']: section for section in self.answer['sections']}
        self.sections = {key: [] for key in self.template.section_keys}
        for key in self.template.section_keys:
            for item in (by_key.get(key) or {}).get('items', ()):
                self.sections[key].append(Item(id=item['id'], section=key, row=tabled and item['row'], sentences=[
                    Sentence(id=sentence['id'], kind=DICTATED, writer_text=sentence['text'],
                             raw_sources=list(sentence['sources']), sources=[None] * len(sentence['sources']),
                             column=sentence['column'] if tabled else NOT_A_CELL)
                    for sentence in item['sentences']]))
        self.original_items = {key: [item.id for item in items] for key, items in self.sections.items()}

    def _claim(self):
        order = []
        for key in self.template.section_keys:
            for item in self.sections[key]:
                for sentence in item.sentences:
                    if sentence.column:  # D805: a table's cells claim by the anchored row rule, after all of these
                        continue
                    for index, source in enumerate(sentence.raw_sources):
                        order.append(('s', sentence, index, source))
        for entry in self.answer['set_aside']:
            order.append(('a', entry, 0, {'segment': entry['segment'], 'words': entry['words']}))
        found_all = [occurrences(self.transcript, source) for (_, _, _, source) in order]
        claims = defaultdict(list)
        chosen = [None] * len(order)
        for number, found in enumerate(found_all):
            if len(found) == 1:
                chosen[number] = found[0]
                for position in found[0]:
                    claims[position].append(order[number][0])
        for number, found in enumerate(found_all):
            if len(found) == 1 or not found:
                continue
            free = next((run for run in found if not any(claims.get(p) for p in run)), None)
            chosen[number] = free if free is not None else found[0]
            for position in chosen[number]:
                claims[position].append(order[number][0])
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
                    first.raw_sources += sentence.raw_sources
                    first.sources += sentence.sources
                    first.positions |= sentence.positions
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
            if entry.reason == SELF_CORRECTION:
                # D792 (3), the lead's, after B1's second refutation (MERGE-2, on release 4.2 too): the words that
                # replaced a self-correction are the occurrence that FOLLOWS the corrected words in their own segment -
                # positions only, never meaning; none follows, the entry links nothing. Since D800 (1) the link only
                # labels the entry's choices and shows the kept words as words: no act replaces them
                segment = self.transcript.words[entry.positions[0]].segment
                runs = [next((run for run in occurrences(self.transcript, source)
                              if run[0] >= entry.key[1] and self.transcript.words[run[0]].segment == segment), None)
                        for source in entry.raw_kept_as]
            else:
                runs = [_ranked(occurrences(self.transcript, source),
                                [lambda run: all(p in claimed for p in run) and not own.intersection(run)])
                        for source in entry.raw_kept_as]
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
            runs = [_ranked(occurrences(self.transcript, source), [in_scope, lambda run: all(p in claimed for p in run)])
                    for source in answer['sources']]
            self.writer_facts.append({'fact': answer['fact'], 'item': item_id, 'number': answer['item_number'],
                                      'status': answer['status'], 'runs': runs, 'missing': answer['missing']})

    # --- the acts
    def _sentence_or_fail(self, sentence_id):
        found = self.find_sentence(sentence_id)
        if found is None:
            raise Unreadable('replay')
        return found

    def _apply_edit(self, edit_id, op):
        if not isinstance(op, Mapping):
            raise Unreadable('replay')
        kind = op.get('op')
        if kind in ('edit', 'keep_own'):
            owner_item, _, sentence = self._sentence_or_fail(op.get('sentence'))
            if sentence.kind == DICTATED:
                self.removed[edit_id] = set(sentence.positions)
                self.removed_row[edit_id] = owner_item.id if owner_item.row else ''
                sentence.positions, sentence.kept = set(), set()
            sentence.kind, sentence.text, sentence.origin = TYPED, op.get('text', ''), 'typed'
        elif kind == 'delete':
            item, index, sentence = self._sentence_or_fail(op.get('sentence'))
            item.sentences.pop(index)
            if sentence.kind == DICTATED:
                self.removed[edit_id] = set(sentence.positions)
                self.removed_row[edit_id] = item.id if item.row else ''
        elif kind == 'delete_item':
            found = self.find_item(op.get('item'))
            if found is None:
                raise Unreadable('replay')
            key, index, item = found
            self.sections[key].pop(index)
            removed = set().union(*[s.positions for s in item.sentences if s.kind == DICTATED])
            part = self.parts.get(f'{LEFT_OUT}:{item.id}')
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
                cell.positions, cell.kept = set(), set()
            cell.kind, cell.text, cell.origin = TYPED, op.get('text', ''), 'typed'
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
        entry = self.entry_by_key.get(key)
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
        elif choice == LEAVE_OUT:
            if entry.used_entry:  # "used and set aside": his Leave it out takes those words out of their sentence
                for sentence in self.dictated():
                    sentence.positions -= own
                    sentence.kept -= own
        else:
            raise Unreadable('replay')

    # --- the derived state
    def _derive(self):
        words = self.transcript.words
        self.printed = printed = self.printed_map()
        self.taken = set().union(*self.removed.values())
        owner = {}
        for edit_id in sorted(self.removed):
            for position in self.removed[edit_id]:
                if position not in printed:
                    owner[position] = (EDITED, edit_id)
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
        # values said where its cell claims nothing (a part's row item never carries them too)
        self.stretches = self._stretches()
        self.traced = {position: row for row, state in self.stretches.items()
                       for _sentence, _index, copy, new in state['copies'] if copy is not None and new
                       for position in copy}
        ordered = sorted(printed)
        holds = defaultdict(list)
        self.absorbed = {}
        for entry in self.entries:
            entry.listed = owned.get(('entry', entry.key), [])
            entry.used = [p for p in entry.positions if p in printed] if entry.kind == SET_ASIDE else []
            entry.decision = self.decisions.get(entry.key)
            entry.offers = []
            if entry.listed and not entry.used and all(position in self.part_of for position in entry.listed):
                # D811 (2): words inside a row's part (or before a table's first row) are its row item's - no one-by-one
                # answer, and so no hold on a sentence beside them
                self.absorbed[entry.key] = self.part_of[entry.listed[0]]
            if entry.listed:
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
        self.holds = dict(holds)
        self.starts_read, self.starts_unread, self.content_judged = self._reads()
        self.part_states = self._part_states()
        lists = []
        for entry in self.entries:
            if entry.listed:
                lists.append({'entry': entry, 'key': entry.key, 'positions': entry.listed})
        for act_id in sorted({act for (owner_kind, act) in owned if owner_kind == EDITED}):
            positions = owned[(EDITED, act_id)]
            lists.append({'entry': None, 'kind': EDITED, 'act': act_id, 'key': (positions[0], positions[-1] + 1),
                          'positions': positions})
        lists.sort(key=lambda listed: listed['positions'][0])
        self.list_entries = lists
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
                return {'state': 'open', 'reason': 'fact_not_found', 'choices': choices}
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
        for section in template.sections:
            key, blocks, columns = section['key'], [], section['columns']
            for item in self.sections[key]:
                # a row's cells name their column (lane R reads a row's cells by it, note_document.row_cells)
                parts = [{'kind': sentence.kind, 'id': sentence.id, 'text': self.sentence_text(sentence),
                          **({'column': sentence.column} if item.row else {})} for sentence in item.sentences]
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
                        block.update(row=True, cells=[{'column': column, 'title': title, 'text': cell}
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
                         **({'column': part['column']} if 'column' in part else {})} for part in block['parts']],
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
        self.sha256 = hashlib.sha256(self.text.encode('utf-8')).hexdigest()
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
                            opened.append({'id': f'n2:{sentence.id}', 'kind': 'not_found', 'sentence': sentence.id})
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
        for slot in self.slots:
            if slot['state'] == 'open':
                opened.append({'id': f"fact:{slot['fact']['key']}:{slot['item']}", 'kind': 'flag',
                               'fact': slot['fact']['key'], 'item': slot['item'], 'reason': slot['reason']})
        self.line_check = self._line_check()
        opened += self.line_check['open']
        self.open = opened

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
        lines, rows = self.fixed_lines, self.table_rows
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
            return any(not self._set_aside_between(position, sentence)
                       for position in range(positions[0], positions[-1] + 1) if position not in own) \
                if positions else False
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
        out.append(LEAVE_OUT)  # D800 (1): no Keep this one, whatever the entry links
        return out

    def choice_labels(self, entry) -> dict:
        if self.valid_link(entry):
            return CORRECTION_LABELS
        if entry.reason == IDENTIFIER:
            return IDENTIFIER_LABELS
        if entry.used and not entry.listed:
            return USED_LABELS
        return CHOICE_LABELS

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
                                 'starts_unread': STARTS_UNREAD_NOTE if self.starts_unread and self.part_states else ''}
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
            if entry is None:  # words his own edit took out: decided by that edit
                shown.update({'kind': listed['kind'], 'reason': listed['kind'],
                              'reason_label': REASON_LABELS[listed['kind']], 'decided': True,
                              'decision': listed['kind'], 'choices': [], 'offers': [], 'kept_as': [],
                              'kept_as_words': '', 'used_positions': []})
            else:
                shown.update(self._entry_shown(entry, location))
                part = self.absorbed.get(entry.key)
                if part is not None and entry.decision is None:  # D811 (2): his row item's to answer, never his one by one
                    # D818 (F), ACTS-R4-5: answered when every row item holding one of its words is kept
                    holding = {self.part_of[position] for position in entry.listed if position in self.part_of}
                    kept = all(self.part_states.get(each) is not None and not self.part_states[each]['open']
                               for each in holding)
                    shown.update(decided=kept, decision=LEAVE_OUT if kept else '', choices=[], offers=[])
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
                          'missing': slot['answers'][0]['missing'] if len(slot['answers']) == 1 else '',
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
            answered_before = set()  # the content judgements given before his Keep: it was made after them
            for judged, judged_part, said, asked in self.content_judged:
                mark = f'content:{_judgement(said, asked)}'
                if judged_part != part:
                    continue
                if kept is not None and judged < kept[0]:
                    answered_before.add(mark)  # removed by the Keep made after it - and the same judgement given again
                elif said == text and mark not in marks:  # never reopens that Keep
                    marks.append(mark)
            answered = kept is not None and kept[1:4] == (text, tuple(undecided), tuple(carried)) \
                and set(marks) <= kept[4] | answered_before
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
                said.append(STRETCH_WORDS['printed'].format(column=column, words=self.words_of(shown),
                                                            other=self._printer_place(shown, numbering)))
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
        """Where a cell prints (CELL-3): its row's place and its column's title, as _where names a cell; its section's and
        its column's titles when its row prints nothing."""
        if item.id in self.row_number:
            return self._where(item.section, item.id, numbering, sentence.column)
        section = self.template.section.get(item.section) or {}
        return ', '.join(part for part in (section.get('title', ''), dict(section.get('columns', ())).get(sentence.column, ''))
                         if part)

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
        a label is a dictated word's own, quoted where it is used twice."""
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
                missing = slot['answers'][0]['missing'] if len(slot['answers']) == 1 else ''
                where = self._where(fact['section'], opened['item'], numbering) if opened['item'] else ''
                shown['label'] = fact['ask'] or fact['label']
                shown['detail'] = ' - '.join(part for part in (where, FLAG_REASONS.get(opened['reason'], ''),
                                                               missing) if part)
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
                shown['label'] = SENTENCE_MARKS[kind].format(name=opened.get('character', ''), word=opened.get('word', ''))
                found = self.find_sentence(opened['sentence'])
                # CELL-3 of B1's refutation: a cell's item names where it prints - its row and column ("Superficial
                # veins, row 1, Reflux"; its column alone when its row prints nothing); a sentence's is as before
                place = self._cell_where(found[0], found[2], numbering) if found is not None and found[0].row else ''
                if kind == 'not_found':
                    if found is not None:
                        shown['detail'] = 'The writer wrote: ' + ' '.join(canonical_text(found[2].writer_text).split())
                    # FID-1 (the review repair): every must-act item resolvable with its own buttons - a sentence
                    # with no located word has no line to carry Edit and Delete, so its item carries them (the acts
                    # its line would send), beside keeping the writer's words as his own
                    shown['choices'] = [choice('keep_own', 'Keep as your own',
                                               {'op': 'keep_own', 'sentence': opened['sentence']}),
                                        choice('edit', 'Type it as it should read',
                                               {'op': 'edit', 'sentence': opened['sentence']}, 'text'),
                                        choice('delete', 'Delete it', {'op': 'delete', 'sentence': opened['sentence']})]
                shown['detail'] = ' - '.join(part for part in (place, shown['detail']) if part)
            elif kind == 'used_twice':
                shown['label'] = f"Used twice: {self.words_of(range(opened['start'], opened['end']))}"
                shown['sentences'] = list(opened['sentences'])
                for sentence_id in opened['sentences']:
                    found = self.find_sentence(sentence_id)
                    if found is not None:
                        where = self._where(found[0].section, found[0].id, numbering, found[2].column)
                        shown['choices'].append(choice(
                            'place', f"Keep it in {where}",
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
            elif kind == 'row':
                # BP-10: the check's finding on a table row, quoting the dictated words (or saying it could not check the
                # row), the row named by its place in its table ("Superficial veins, row 2"); answered Keep the row (that
                # check's finding of that exact text), Delete the row, or an edit of a cell on the row's line, after
                # which the row as it then reads is checked again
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
            elif kind == 'typed_field':
                shown['label'] = f"{FIELD_LABELS.get(opened['field'], opened['field'])}: " \
                                 f"{FIELD_REASONS.get(opened['reason'], 'cannot be used')}"
                shown['choices'] = [choice(ANSWER_TYPED, 'Type it', {'op': 'field', 'field': opened['field']},
                                           'value')]
            else:  # name_to_print, practice_name, template_text: not the note's to change here
                shown['label'] = OTHER_MARKS.get(kind, 'This note cannot be signed yet.').format(
                    name=opened.get('character', ''))
            items.append(shown)
        return items

    def _left_groups(self, positions) -> list:
        """D811 (2): ``positions`` (a part's left-out words) in runs, each one owner's - his edit's or one entry's - with
        its reason's label: [(run, label)] in transcript order."""
        out = []
        for position in positions:
            owner = self.owner.get(position)
            if owner is None:
                continue
            label = REASON_LABELS[EDITED] if owner[0] == EDITED else REASON_LABELS.get(self.entry_by_key[owner[1]].reason,
                                                                                       '')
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
                'choices': [{'choice': choice, 'label': labels.get(choice, CHOICE_LABELS[choice])}
                            for choice in self.choices(entry)],
                'offers': offers if decision is None else [],
                'kept_as': list(entry.kept_as) if entry.kept_as and self.valid_link(entry) else [],
                'kept_as_words': self.words_of(entry.kept_as) if entry.kept_as and self.valid_link(entry) else '',
                'used_positions': list(entry.used)}


def _stored_answer(answer, template: TemplateView) -> dict:
    """The stored answer checked against its own shape and the draft's template; Unreadable('answer') otherwise. A
    note-answer@1 (or a record naming no schema) is read as it always was. A note-answer@2 is a table template's answer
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
    need(stored_as in (STORED_SCHEMA, STORED_SCHEMA_TABLES))
    tabled = stored_as == STORED_SCHEMA_TABLES
    need(tabled == any(section['columns'] for section in template.sections))  # as the reader: exactly a table's
    fit = answer['template_fit']
    need(isinstance(fit, Mapping) and type(fit.get('fits')) is bool and isinstance(fit.get('better_template'), str))
    seen_sections, seen_ids = set(), set()

    def source_ok(source):
        return isinstance(source, Mapping) and isinstance(source.get('segment'), str) and \
            isinstance(source.get('words'), str)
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


def _judgement(text, asked) -> str:
    """The lead's D818 (A): a content judgement's content - the row line and the words it was given for - as the 16 hex
    digits that name its mark (`content:<them>`), never the id of the check that gave it."""
    return hashlib.sha256(json.dumps([text, list(asked)], separators=(',', ':'), ensure_ascii=False)
                          .encode('utf-8')).hexdigest()[:16]


def evaluate(template, answer, segments, *, acts=(), typed=None, name_to_print='', username='', other_templates=None,
             practice_name='', checking=False, labels=None) -> Evaluation:
    """One draft checked from scratch: ``template`` (lane T's record of the draft's own version), ``answer`` (the stored
    answer, schema.read_answer's), ``segments`` (the confirmed transcript's), ``acts`` (('edit', id, op) and
    ('decision', id, start, end, choice, data), any order), ``typed`` (the six fields as started), the name to print
    in force and the account's username, ``other_templates`` ({id: print title} of the other enabled templates) and the
    letterhead. Never raises for the draft's own shape: an Evaluation with readable False instead."""
    evaluation = Evaluation()
    try:
        evaluation.build(template, answer, segments, acts, typed, name_to_print, username, other_templates,
                         practice_name, checking=checking, labels=labels)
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
    the current state; OpRefused when it may not be made (see the module and V1-D-20 point 4)."""
    if not evaluation.readable:
        raise OpRefused('unreadable')
    if not isinstance(raw, Mapping):
        raise OpRefused('shape')
    kind = raw.get('op')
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
        if raw['choice'] not in evaluation.choices(entry):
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
        # typed words, which print as an Edit's do (the column's one sentence, made his typed one); the row as it then
        # reads is checked again. A cell that prints words is changed by its own Edit; nothing here moves a dictated word.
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
        return 'edit', {'op': TYPE_CELL, 'item': item.id, 'column': column, 'text': typed_text(raw['text'])}
    if kind == ADD_ROW:
        # D796 (1), the lead's: "Add a row" - a row of his own typed words at the END of a table of the note, one cell a
        # column he typed into (in the table's column order; a column he left blank is no cell), printed as his Type
        # it's words are; the check over each row then reads it (BP-10). Nothing dictated is placed or moved.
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
    if kind == KEEP_ROW:
        # BP-10: a row item's Keep the row, on that very check's finding of that row's exact text (as Keep the line);
        # Delete the row is delete_item, and his Edit and Delete of a cell are a sentence's
        _exact(raw, ('op', 'row', 'text', 'check'))
        opened = next((item for item in evaluation.open if item['kind'] == 'row' and item['row'] == raw['row']), None)
        if opened is None:
            raise OpRefused('missing')
        if raw['text'] != opened['text'] or type(raw['check']) is not int or raw['check'] != opened['check']:
            raise OpRefused('choice')
        return 'edit', {'op': KEEP_ROW, 'row': opened['row'], 'text': opened['text'], 'check': opened['check']}
    raise OpRefused('shape')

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
