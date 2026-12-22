# CPT Studio - release 5.1: the right words shown, checked and marked on scanned pages - 2026-12-22

Recorded by the receiving session (6407a8c0) per AGENTS.md. The working record is the lead's decision log (D1277, D1278,
D1281, D1289 to D1294). Every document named here is synthetic; the live finding was made from page numbers, kinds, counts and
lengths, with no document's words opened.

## The owner's messages, verbatim (2026-12-22)

> i find another issue like highliting does work on all files? is it fixeble or what?

> number 6 7 is done also what about the low quiality pdf to dected better did you install taht update and do we need more updates or we are good?

## What was wrong

A scan whose only machine-readable text is a line at its edge, such as a fax header, let the API cite that line for every
code. So the page showed the fax line as each code's quote, marked it, and - each line then being a cited one - release
4.7's second reading of the page never ran. D967's premise, "a scan carries no citation", holds only for a scan with no
text at all. The codes themselves are not made from quotes. On a scan with no text at all, the quotes were read again but
nothing could be marked.

## Rulings

**R51-1 - a citation on a page with no machine-readable text is not the document's words for a line.** Where the round's
page check ran and calls the page a picture or drawn text, with no typed words outside its edges (fewer than 20 characters),
the citation is left out of the one index every surface and the quote check read. A line with no other citation is then an
uncited line: it shows the coding review's own quotes, and its pages are read again. The stored citations never change, and
nothing is left out where no check ran. A typed page printed over a letterhead picture, or a photo page with typed captions,
is a picture page to the page check too; its words are typed, so its citations stay (the refutation's one HIGH finding).
Known limits: a line that also has a citation on a typed page keeps that one and stays cited; a scan with a line typed on it
outside its edges, such as an e-signature, keeps what it had before; a citation is judged by its first page, the only one
stored; and a picture page whose typed words are fewer than that - two photos captioned in a word each, a chart whose title
stands at its foot - is taken for a scan with a stamp or a fax line, for its facts are the same: a code cited there alone
shows the coding review's own quotes - read again where each of them names such a page, else noted to be compared with the
document - and waits when it has none.

**R51-2 - the second reading also says where it found each quote**, as a box in thousandths of the page as shown. One
request, the same send: no new purpose, model, setting or cost line.

**R51-3 - a place decides nothing.** It never changes an answer, a hold, a status, a note's words or a report. A missing,
malformed or absurd box is no place, and nothing else changes: where a badly written box makes a reply unreadable, its final
block, found in the reply as it was written, is read once more with nothing for each box that is only numbers, commas and
brackets, and its answers stand. A reply spoiled by anything else - a word, a quotation mark, a missing brace - is unread,
as it was before this release, and its codes wait: no part of the reply but a box's numbers is ever set aside. A box is at
most half the page tall, or a tenth of it wide (a line down a page scanned sideways). Where several quotes are shown as one
passage and one of them was not found, the passage reads as the worst of them and has no place: "not on the page" never
stands beside a mark. A known limit: a box whose numbers are right but in another order (top before left) can still be a
box, and is drawn where it says, a tall strip.

**R51-4 - the viewer marks the place and says whose mark it is:** "Marked on page N, where the second reading of the page
image found this quote. The mark is that reading's, not a match to the file." Words found in the page's own text keep their
mark, and with no place the page says what it said before.

**R51-5 - no OCR, no engine, no new dependency, no migration** (the owner's D568 and D358).

**R51-6 - a page nobody looked at waits for a person** (SCANS-1, D1249 and D1251 (e); the owner's D1227: never a check
silently skipped). Where the page check did not run, or could not read or reach a page, a ready line with no citation that
quotes such a page (or names no page while one was left out) moves to needs review, and its note says why after the words it
had. A check that left pages out is made again on a later pass, and the one that read more pages is kept. A check that could
not be made or stored is stored as not checked, unless an earlier pass's look ran, which stands. A file in which no page was
found is not checked either. On live the check had run on every one of the 28 PDF rounds made since release 4.5, so this is a
guard, not a change anyone sees today. A known limit: on such a page a line that cites a fax line is still a cited one; the
page's own warning for the whole file stands.
A second known limit: the step that looks in the document for an answer (`studio/fable/answers.located`) can still take a
fax line on a scan as its passage. That step is switched off on live and had never taken an answer from a document when this
was written, so it is left as it is; whoever switches it on settles this first.

**R51-7 - a line with nothing to show waits for a person.** Where R51-1 leaves a ready line with no citation and the coding
review gave no quote for it, nothing is left to compare with the document: the line moves to needs review, and its note says
so. A line that never had either is as it was.

## What the independent review changed, and what it leaves

Five reviewers were told to break the finished change (D1289). R51-1's typed words, R51-3's second look at a spoiled reply and
its narrow boxes, R51-6's second look at a partly read file and its note's words, and R51-7 are theirs. What stays, known:

- A line with no citation that quotes both a typed page and a scanned one is not read again (release 4.7's R47-3); it keeps
  its note to compare the quotes with the document.
- Both holds are the quote check's, so they go with its switch, which is on.
- A page the reader passes over without an error counts as looked at.
- A scan whose coding stopped at its second reading before the install is asked once more after it.
- A PDF report stored before the install is made again when it is next asked for on its own, not inside a record bundle.

Two more reviewers were then told to break those repairs (D1293). Each finding was run again by the lead before it was believed,
and none had touched a document on live. Theirs are R51-3's rule that nothing but a box's numbers is set aside (a slip in a
made-up reply could take a quote's other answer with its box, and the quote read as found), R51-6's "an earlier look stands" and
its file of no page, and the words of R51-7's note, which said there were no words of the document to show where a short caption
might stand. What stays, known:

- After a pass that stopped, where the next look at the file reads more of its pages, the quotes already asked about are asked
  about once more with the new ones: a few cents, once.
- A code of a scan coded before the install, cited on the fax line alone and with no quote of its own, says only that no
  passage is quoted, and does not wait. None is on live: every one of the 53 such codes has a quote of its own.

One last review read only the second repairs (D1294), by the same rule. It made up one reply whose answer began on its fence's
own line: setting aside a box that ran on to the next line moved that next line out of what is read, and with it the quote's
other answer, and the quote read as found. So the final block is now found in the reply as it was written, before any box is
set aside. The rest of what it found was small and failed safe: a file of no page that release 5.0 had called checked (none is
on live), a few words of the documents, and tests that could not fail for the fault they named. There was no fourth review:
the same reviewers' attacks were run again on the last version and found nothing.

## What the paid check showed, before the merge

D1281's rule was written before anything was sent; the check ran on 2026-12-22 at 12:05Z for $0.19. Four made-up documents (a
fax-like scan, words drawn as shapes, a tilted and noisy scan with a table, one page turned and one scanned sideways), ten
quotes each, one send a document on `claude-opus-5-6`, by the request the app itself builds:

- all 40 answers were right: the 32 quotes that stand on their page were found, and the eight with one fact changed were not;
- all 32 places lay on their quote's own lines, the farthest about a tenth of a line off; the boxes were also looked at, drawn
  on the pages.

One run each. Handwriting, crowded tables, very small print and photographs were not tried.
