# CPT Studio - release 5.3: what hand-made PDFs still hid from the page check - 2026-12-22

Recorded by the receiving session (6407a8c0) per AGENTS.md. The working record is the lead's decision log (D1298 to D1300).
It is the small change of its own that release 5.2's ruling names. Every document named here is made up or from the
libraries' own public test sets.

## What was wrong

The last reviewer of release 5.2 built files by hand that the page check calls "checked" although a person sees more on the
page than it did: mostly a scan with hidden text, kept where pypdf passes over something with a line in its log alone, or
written in a way other readers follow and pypdf, or the check itself, does not. Release 5.1 has holes of the same kinds. A
page wrongly called "checked" is what the check exists to prevent (D983), so the shapes are closed; nothing waits for them.
Four reviewers, each from another side, were then told to break this change, and others to break each repair of it. What
they found of either kind is closed here too, or stands under the known limits.

## Rulings

**R53-1 - what pypdf tells its log alone counts, and an ambiguous page is unread, never "checked".** pypdf says in its log,
and nowhere else, that it left something out. For this one read a small stand-in takes the place of its logging function in
the three modules that say so. It keeps four facts and writes nothing. It looks at the fixed words of a message only, never
at what they are filled with, which can quote the file - but for whether a misread number holds a digit at all.

- *A part of the cross-references that pypdf passed over* - an entry, a trailer number, the way to an older section or to a
  part for newer readers alone that it cannot read, an object that lies elsewhere than they say - makes the whole file
  unread: an update of the file may be in it, and other readers show that. A file with one section of them has no other
  state and is read. Where pypdf worked the cross-references out by itself, a file that holds an object twice, alone and in
  an object stream, is unread too: pypdf takes the one in the stream, which may be the older.
- *A dictionary pypdf gave up part of the way* makes the page that needs it unread, and every page after it, since pypdf
  reads an object once; the whole file where the page tree or the file's form needs it. An annotation's own does not count:
  it holds no page. Where pypdf works the cross-references out by itself, any dictionary it gives up on the way makes the
  whole file unread.
- *A file that counts more pages than are found* is unread: what was read is not all of it.
- *Where pypdf took a number it could not read for 0* (`--792`, `792-`), on the page or on one before it, a form nobody
  could read counts as the whole page, and a picture that comes out nowhere makes the page unread: its place may hang on
  that number. A page with such a number and neither of the two is read as before, and so is one with a lone point or
  dash, which is 0 to other readers too.
- *A picture on a page whose box cannot be read* makes the page unread: it may fill it.
- *More operands than an operator takes*: viewers read the last ones, pypdf the first. The page is unread, for every
  operator the check follows and those that place and show text. No program is known to write one. So is a page with a NUL
  byte in an operator, white space to other readers and a part of the operator to pypdf.
- *An inline image whose data holds its own end and the start of another* swallowed what the page paints between them. The
  page is unread. An image with those letters among its data by chance, with no second image after them, is read.
- *A page that names resources that are not there* is unread: pypdf reads no text of it, and other readers mend the file.
- *A kind, a matrix or a box written with references* is read through them: a scan, a form or a fill-in box whose
  `/Subtype` is one was not seen, and hidden text in a font of two-byte codes was counted twice. A form whose matrix is no
  matrix has no bounded place. A text mode written with a point (`3.0`) hides text as the whole number does, and never shows
  hidden text again: some viewers pass over it.

The check's version label does not move: a new one would read every stored check as none, and a scan coded since release 5.1
would lose its note (R51-1). So a check release 5.2 stored for a file of these shapes stands, for a new round of the same
document too.

**R53-2 - in the date stage's two texts two numbers that meet on a line stay two, and a piece of text stands where the page
draws it, where release 5.2 did not.** The two texts, plain and laid out, are the guard on the first date read: the words it
quotes must stand in one of them. They are release 5.2's, as pypdf reads them, but for this:

- *Two numbers that meet stay two* (both texts). pypdf parts two pieces of text by half of the font's space, and two text
  objects by the columns it counts for the page's mean sign. Both are wider than the room between the cells of a tight
  table: a row's number 1 and "2/14/2026" beside it read "12/14/2026", a date the page never states, and the right one was
  refused. Two digits that stand more than .07 of the type's size apart on a line, are drawn over each other by half of it or
  more, or stand at two heights, more than a tenth of it apart, belong to two numbers now, with one blank between them. A
  footnote's small raised 1 right behind a date ran into its year. The height is measured across the line, which may slant: a
  stamp's does, and a scan's laid a little askew. Letter spacing aside, programs set the digits of one number less than .03
  apart, and in the 1,814 ordinary files below, 30 pages of each at most, no two on a line stand between that and .27.
- *So do two that the page shows one after the other and that do not stand so* (the plain text). pypdf takes the strings
  there in the turn they are shown, and a browser shows what floats to the right before the line's own text: "Page 1" at
  the right and "2/14/2026" at the left read "Page 12/14/2026". A blank stands between them now where the second begins
  left of the first or at another height, but not where the second is the first digit of that same number, shown last and
  at its place.
- *Letter spacing stays as pypdf reads it* (both texts). Many programs space out the letters of a heading, a label or a
  date and show each sign by itself, and the room between two digits of a spaced date is as wide as that between two
  cells. So nothing is put before a single sign behind any string of its own text object, as cairo joins a spaced day's
  first sign to the words before it, nor between two objects of one sign each, as jsPDF writes them. Nor is it between
  single signs of other objects where the gap is as wide as two between letters on one line, anywhere on the page (within
  .03, or up to .1 narrower, for a font draws the two signs of an 11 closer). Only gaps inside a text object tell of it,
  or between objects of one sign each: the cells of a row stand evenly too. And a number right beside signs spaced so, as
  far off as they are from each other (within .02), goes on with them. A line is judged when the whole page is read, from
  left to right, whatever the turn its parts are drawn in.
- *So do strings turned against each other* (both texts), by more than about a degree, as the signs of a date on a
  round stamp are: how two of them stand to each other nobody can tell.
- *A space that is drawn counts as wide as it is drawn*, in a font of two-byte codes that gives no width for it (both
  texts). pypdf works one figure out for such a font and uses it twice: for the gap that parts two pieces, and for a drawn
  space. In bold that Chrome makes itself a line "DOS: 12/14/2026" could so read "DOS: 1 2/14/2026", the right date not found
  and a wrong one found whole.
- *The place moves on behind every string shown* (laid out). pypdf moves it at a number of a TJ array alone, so a string
  shown right behind another stood in the other's place, and a gap the page does not have came after it. Such bold is
  drawn so. A font of two-byte codes with a code table of its own, as a PDF's built-in Japanese and Korean ones have, is
  left as pypdf reads it, and no gap behind a string in it parts two numbers, in either text: pypdf finds no widths there
  and counts every sign as a full one, so where a string ends is not known.
- *What q saves Q gives back* (laid out). pypdf gives back the matrix and the font alone, so the letter spacing of a
  heading between the two stayed on for all that came after it, and a room's number ran into the date 20 points on. So did
  the rise of a raised sign that ends a paragraph, as ReportLab writes it: behind the 2 of "kg/m2" a later date's own
  footnote mark stood as high as the date, and ran into its year.
- *A blank on either side of a colon, and one before a semicolon, a comma or a closing bracket, says nothing* where the
  quoted words are looked for: many a form sets the colon a little off its label, "Date of service : 12/14/2026", or the
  date right behind it.

Seven earlier forms went further. Five parted pieces more finely, joined spaced letters and numbers broken at a line's end,
and looked for the quoted words in looser ways; the sixth and the seventh told letter spacing by more of what the page
shows. Each found more dates than release 5.2, and each read an ordinary page wrong that release 5.2 does not; the reviewers
found it, or the lead did on pages put together at random. "Visit 1", a name and "2/14/2026" read "Visit 12/14/2026" in a
page's header, whose middle a browser draws last; a side, a row's number and a day, each in a cell of its own, "12 Feb
2026"; "14 Feb" in spaced letters above "2026" passed for 4 Feb 2026, and a muscle's grade "5-" above "11-25" for 5-11-25;
and a spaced "14", by itself above "Feb 2026" or in the type of its line, on a page that cairo had printed again, was cut in
two, as was the day of a round stamp. No rule tells every spaced date from a row of cells. So this form joins nothing, and
where it is not certain that two numbers meet it leaves the page as release 5.2 reads it.

The drawn space and the numbers of two text objects were found after release 5.2 had merged, by reading the fonts whose
words it splits and release 5.1 does not. They did not hold that release back: the fonts are rare, and these texts only
guard a date that two separate reads must give alike. Its declaration and its act report name them.

**R53-3 - the older QuillMD application's exception for pypdf 6.21.4 (R52-2) is held by a test of its own.** It stood in CPT
Studio's tests, which run only when a change touches CPT Studio, so a change to the older application alone could widen the
worker's limits, or open an uploaded PDF elsewhere, with nothing failing. It now runs on every pull request. The two limits
are read from the worker's own function as it runs: they come first, and are no wider than today's. The rest is read from
the code: the worker ends without its sandbox, no other module uses an engine function that leads to pypdf, and none imports
pypdf but the engine and an operator's tool that reads the PDFs it made itself. A comment, a docstring or a lower limit does
not fail it. The audit sets aside the two known advisories by number and no other, while the pins are the ones they are
about.

No version label, prompt, model, request, setting, migration or page moves. Two installer tests are added with it: a healthy
converter that has the equal swap numbers of an earlier release is replaced, and `verify` refuses it (R52-3).

## Measured, with the application's own functions

The whole files (1,814, 4,048 and 7,481 below) were read through the bounded child of release 5.2 and of this change (pypdf
7.4.2 in both), the pages by the same functions without it, and release 5.1's (6.21.4) where a figure of it stands. A page is
right where every quote with its date is found, and wrong where one that states another date is. In brackets what release 5.2
gives, and behind it release 5.1 where it was measured.

| what | read by this change |
|---|---|
| 1,814 PDFs that are not built to break a reader | the page facts of release 5.2 on 1,808, and the other 6 are files made with a page missing, unread as a whole now; its two texts to the byte on 1,750, the laid-out one alone differs on 62, both on 2 |
| every page of those that can be read, 4,448, and the dates that stand whole on them | in the laid-out text 2,335 (1,687), none gone; in the two texts together none is gone and none new; the plain text is the same but on 25 pages of one book, in its two versions, where an index stands behind a number |
| the 122 PDFs whose texts moved between versions, against an independent reader's 438,747 passages and 738 dates, each alone and with up to three words before it (4,486 quotes) | every date is found by both; of the quotes none is lost to release 5.2 and 25 more are found (4,240 against 4,215); laid out alone 738 dates against 676, and 362 quotes more (3,508 against 3,146); 384,489 passages found (5.2 382,214, 5.1 378,454), and 85 are lost: 75 formulas and indices of one book in its two versions, and 10 with a footnote's raised number right behind another number |
| 8,964 pages whose dates are known, in four sets (3,546, 3,854, 832 and 732, below) | right on 7,042 (6,708), wrong on 317 (840); 334 pages are right that were not under release 5.2; none that was right is lost, and none is wrong that was not |
| 3,546 of them, made before the second look | right on 2,718 (2,617, 5.1 2,614), wrong on 4 (148, 120); none is lost, and none is wrong that was not |
| of these 1,162 printed from Chrome | right on 1,061 (1,000, 5.1 998), wrong on none (43, 44) |
| 168 such pages, a date after a space | right on all (162, 5.1 168), wrong on none (6, 0) |
| 84 such lines in seven free fonts, in plain type and in the bold, the slant and both that Chrome makes itself | right on all (82, 5.1 84), wrong on none (none) |
| 252 such tables whose cells have 0 to 2 px of padding | right on 168 (136, 5.1 80), wrong on 4 (48, 22) |
| 1,880 pages of the reviewers' own ten sets | right on 1,237 (1,237, 5.1 1,284), wrong on none (51, 54) |
| 3,854 pages made for the second look and by it: headers of three parts, tight tables, digits in boxes, dates in padded parts, most with spaced letters | right on 3,047 (2,818), wrong on 301 (672); none is lost, and none is wrong that was not |
| 832 pages made after the third look: cells of one sign before a date in parts, spaced labels before a date and spaced dates before plain words | right on 644 (644), wrong on 5 (5) |
| 732 such pages with four to eleven cells of one sign in a row, or digits a font draws closer in a spaced line | right on 633 (629), wrong on 7 (15) |
| 574 pages of the third look, each asked for every date of its set | 2,566 quotes of a date the page states are found (2,451), and every one that release 5.2 found; on one page a date not stated is accepted (77) |
| 9,491 pages of the fourth look and like them: a row's number, a side and a day in cells beside a spaced date, dates in parts of two types, blanks on either side of a slash or a dash | right on 4,255 (4,168), wrong on 264 (392); none is lost, and none is wrong that was not |
| 15,992 pages made after the fourth look: worded dates and cells in every step of letter spacing, spaced dates glued between plain words, a day in bold | right on 8,098 (8,097), wrong on 657 (657); none is lost, and none is wrong that was not |
| 9,696 pages of the fifth look and like them: cells of one sign in a browser's plainest table beside dates with and without spaced letters, sides and labels before worded dates, most of them also printed again by cairo | right on 6,947 (5,915), wrong on 982 (2,839); 24 are lost (the known limits), and none is wrong that was not |
| 4,473 pages of the sixth look: spaced dates and labels over two lines, dates broken at a line's end, cells of single signs and dashes | right on 3,699 (3,672), wrong on 16 (16); none is lost, and none is wrong that was not |
| 10,446 pages of the seventh look: days, dates and notes in spaced letters, by themselves, in a line or in a cell, nearly half of them printed again by cairo | 52,444 dates that the page states stand whole (51,070), and every one that did under release 5.2; of dates it does not state 3,294 (3,822), 15 of them new: a number of its own before "April 23, 2026" that no longer runs into another |
| 8,000 pages of running text that Chrome printed, each with three to six dates and labels in styles put together at random | of 25,564 dates and as many labels with no change of style in them, 43 dates and 438 labels are found that were not, no date and 1 label are lost, and none is wrong that was not; of 10,385 with one, see the known limits |
| the same 8,000 printed again by cairo | 22 such dates and 411 labels are found that were not, none is lost, and none is wrong that was not; 1,406 readings of a date they do not state are accepted no longer |
| 2,000 such pages whose lines slant, half of them a page a little askew, .3 to 3 degrees, half lines at 1 to 12 degrees | of 6,421 such dates and as many labels 15 and 125 are found that were not, none is lost, and none is wrong that was not |
| the same 2,000 printed again by cairo | 16 and 138 are found that were not, 1 date is lost (the known limits), and none is wrong that was not |
| 1,200 pages of round stamps, words on waves and arcs and signs each turned a little by itself, many beside level lines, and the same printed again by cairo | of 7,286 dates 6,192 are found (6,189), and of the 7,286 by cairo 6,228 (6,223); 5 are lost on each (the known limits), and 3 are wrong on each that were not |
| 6,320 pages of the eighth look: notes, lab sheets, claim boxes, stamps and footnotes by Chrome and ReportLab, half of them printed again by cairo | of 115,680 dates that the pages state 93,878 are found (84,933), 8 are lost (the known limits); of readings they do not state 5,206 stand whole (9,590), 152 of them new: 36 state a day of the calendar, most a number of its own before a worded date, and the rest none |
| its 15,040 other pages: dates in spaced bold in ten fonts, parts of a date spaced by themselves, round stamps, Hebrew and Arabic pages | right on 12,771 (12,765); 40 are lost, all with a part lowered by .15 of the type's size (the known limits) |
| 1,616 tables put together at random or in steps, in three sets: 2,088 days in cells set to the top, 2,246 in a browser's own way, 1,056 in its plainest table | 1,391, 1,492 and 24 are found, as under release 5.2; no other day accepted (none) |
| 3,663 of the pages above, each date asked for with the words before it | 4,242 such quotes found (4,198), and every one that release 5.2 found |
| 4,048 PDFs the reviewers built against the page check | of the 56 that show a scan and that release 5.2 called checked with nothing said, 49 are unread or noted now; on 2 of the other 7 the text over the scan shows, and the last 5 are known limits. In all 116 are unread now that were checked, 1 is noted, and the other 3,931 are as before |
| 7,481 PDFs built to break a reader | on 43 of them, made to cost all of the 45 seconds a child is given, the time ran out in at least one of ten runs - one of release 5.2, one of this change and eight of its earlier forms - and what they give changes from run to run. Of the other 7,438: the page facts of release 5.2 on 6,980; 407 are unread as a whole now (343 for cross-references passed over, 47 that count more pages than are found, 17 for a dictionary given up) and 51 have a page that is; none is read that was not; its two texts to the byte on 7,379, the laid-out one alone differs on 44, the plain one alone on 11, both on 4 |

## Known limits

What release 5.2's ruling says of a filter's short name and of a font map of some 39,000 to 65,000 entries, and its
declaration of a glyph name that is no UTF-8 in an embedded Type 1 font, stands: such a page is unread and the date stage
has no text of it.

Where neither these texts nor a passage the API cited hold the first read's quote, two reads alike do not settle the date: a
sure third read that gives the date of one of them does, or a person gives it.

*In the date stage's texts.* Of the 48,616 pages above that are judged whole (the rows of 8,964, 9,491, 15,992, 9,696
and 4,473), 2,236 still accept a wrong date, and on all of them release 5.2 accepts one too. On 1,676 one text object
shows the two digits as single signs, or two objects show one sign each, which is how letter spacing is drawn; on 151
they stand less than .07 of the type's size apart, as the cells of a table with no padding do; on 80 a row's number
stands as near to a spaced date as its signs to each other, and on 22 as far from it as letters elsewhere on the page.
On 93 the page is in a font whose widths pypdf cannot tell (below), and on 40 the words lie in a form that the page
shows. On 174 pypdf itself cuts a spaced date in two, "2 7 Aug 2026" whose 27 is in bold. Of the first four kinds' 1,929
pages 1,925 could be measured, and on 1,014 of them the number stands no more than .05 of the type's size further from
the date than the date's own signs from each other, so that a person may well read one number there too.

A date of which one part has some room of its own, a first digit in bold with a pixel of padding, reads as two numbers
now, and so does one with a digit of its own raised or lowered. On the 8,000 random pages above, 282 of 10,385 dates
with a change of style in them or in their label are not found that release 5.2 found (195 have a raised or lowered
part, 70 padding or a margin), and 39 are that were not; of the same dates with their labels 286 and 237. On 8 the rest
passes for another day, as "2/3/2026" behind a raised 1 of its own; on 10 for the same day, the 0 of a month standing
alone before it; on 2 it no longer does. Printed again by cairo 278 are lost and 29 found, with their labels 285 and
217; the rest passes for another day on 10, and on 487 it no longer does. On the 2,000 slanting pages 62 of 2,628 such
dates are lost and 13 found, and on 2 the rest passes for another day. Of the dates on the round stamps and tilted signs
above 5 are lost, each of signs that are turned one by one by up to 12 degrees either way.

A footnote's number that now stands by itself behind its date can read as a day with a month and a year in the next
cell: "03/12/2025" with a raised 1 beside "March 2027" holds "1 March 2027". Release 5.2 read neither that nor the right
date there. So can a number of its own before a worded date, "3 July 26" of a row's 3 beside "July 26, 2026", where
release 5.2 ran it into the number before it.

On 24 of the 9,696 pages, a browser's page that cairo printed again with two blanks between the month and its slash, "2
/14/2026" is not found; release 5.2 found the date, for the two blanks fell out of its laid-out text. Nothing wrong is
accepted on them. A letter as a footnote's mark right behind a date, "12/14/2026a", keeps the date from being found:
release 5.2 found it where the same text object lifts the letter by a text rise, as ReportLab does, and nowhere else.
Where lines slant, a word of the line below or above can stand right beside the date now: before it on one of the 2,000
pages that cairo printed again, 2 degrees askew; behind it on 7 of 400 two-line stamps of Chrome's that cairo printed
again, at 8 to 15 degrees, and on one of the 720 pages of notes with such stamps that ReportLab wrote.

A date whose signs stand wider apart than half of pypdf's space, so that its numbers fall apart, is not read, nor is a
label whose letters do ("D O S"), as under release 5.2. In a form the page shows and in turned text two numbers read as
they did there. A date whose first digit one text object shows after the rest of it reads as two in the plain text; no
program is known to write one so. Release 5.1 found the right date on 53 of the 3,546 pages where neither release 5.2
nor this does: 22 tables in bold that cairo wrote, whose cells run into each other, and 31 lines whose date falls apart
at its slashes. On 2 tables in bold that Chrome makes itself both accept a wrong date where it accepted none.

In a font of two-byte codes with a code table of its own, as a PDF's built-in Asian ones have, pypdf cannot tell where a
string ends, and counts every sign as a full one: no gap behind one is judged, and a page in such a font reads as under
release 5.2, where a number that stands within that width of a date runs into it. In a font of one-byte codes that gives
no width for its space, a drawn one counts as the gap does, as in release 5.2; no program is known to draw one there.
Two numbers in a row in a TJ array move the laid-out text's place twice. A string shown outside a text object, which no
program is known to write, puts the plain text's count of strings off: behind it the plain text reads as release 5.2's.
A page that draws every sign by itself takes longer to read: one of 40,000 signs 3.8 seconds where release 5.2 took
3.4, and three files made with 450,000 signs on a page 25 where it took 21 to 22.

*In the page check.* An update of a damaged file that pypdf passes over with other words, or with none: an entry of its
table that points a few bytes beside its object, its end mark gone, a way to the older section that is 0, an entry of a kind
nobody knows, a byte dropped or doubled in the wrong place. So with a part of a dictionary behind a key that is no name, or
a page tree that calls itself a page: the page then reads as a blank one. All as in release 5.2. A file with anything before
its `%PDF-`, which pypdf would read by working the cross-references out by itself, never reaches the check: the upload
refuses it. `/Contents` written twice in one dictionary: pypdf takes the first, viewers the last. A text mode of a number
with a dash behind it or two before it: viewers disagree whether the text shows. An inline image whose `ID` is followed by a
byte that few readers take for white space. A picture of which a misread number leaves a sliver, at a slant or under a clip,
or that one in the page's crop box makes small. On the other side, a damaged page that is blank or shows lines alone is
unread where its `/Resources` is null or names a missing object, and so is one with an operator inside another's operands,
which the check cannot tell from too many. A page of a damaged file whose compressed content breaks off is read as far as it
goes, which is what a viewer shows. A file whose own data spells out an inline image's end and the start of another by
chance would be called unread, on the safe side; none of the 1,814 has one.

*In the older application's test.* It reads names: a module loaded under a name put together as the program runs is beyond
it.
