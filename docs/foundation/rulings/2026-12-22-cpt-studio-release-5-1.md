# CPT Studio - release 5.1: the right words shown, checked and marked on scanned pages - 2026-12-22

Recorded by the receiving session (6407a8c0) per AGENTS.md. The working record is the lead's decision log (D1277, D1278,
D1281). Every document named here is synthetic; the live finding was made from page numbers, kinds, counts and lengths,
with no document's words opened.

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
page check ran and calls the page a picture or drawn text, the citation is left out of the one index every surface and the
quote check read. A line with no other citation is then an uncited line: it shows the coding review's own quotes, and its
pages are read again. The stored citations never change, and nothing is left out where no check ran.
A known limit: a line that also has a citation on a typed page keeps that one and stays cited.

**R51-2 - the second reading also says where it found each quote**, as a box in thousandths of the page as shown. One
request, the same send: no new purpose, model, setting or cost line.

**R51-3 - a place decides nothing.** It never changes an answer, a hold, a status, a note's words or a report. A missing,
malformed or absurd box is no place, and nothing else changes. Where several quotes are shown as one passage and one of
them was not found, the passage reads as the worst of them and has no place: "not on the page" never stands beside a mark.

**R51-4 - the viewer marks the place and says whose mark it is:** "Marked on page N, where the second reading of the page
image found this quote. The mark is that reading's, not a match to the file." Words found in the page's own text keep their
mark, and with no place the page says what it said before.

**R51-5 - no OCR, no engine, no new dependency, no migration** (the owner's D568 and D358).

**R51-6 - a page nobody looked at waits for a person** (SCANS-1, D1249 and D1251 (e); the owner's D1227: never a check
silently skipped). Where the page check did not run, or could not read or reach a page, a ready line with no citation that
quotes such a page (or names no page while one was left out) moves to needs review, and its note says why. A check that could not be made or stored is stored as not
checked. On live the check had run on every one of the 28 PDF rounds made since release 4.5, so this is a guard, not a
change anyone sees today. A known limit: on such a page a line that cites a fax line is still a cited one; the page's own
warning for the whole file stands.
A second known limit: the step that looks in the document for an answer (`studio/fable/answers.located`) can still take a
fax line on a scan as its passage. Its own checker must agree first, and on live no answer had ever been taken from a
document when this was written, so it is left as it is.
