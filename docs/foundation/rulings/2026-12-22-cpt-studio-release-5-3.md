# CPT Studio - release 5.3: what hand-made PDFs still hid from the page check - 2026-12-22

Recorded by the receiving session (6407a8c0) per AGENTS.md. The working record is the lead's decision log (D1298 to D1300).
It is the small change of its own that release 5.2's ruling names. Every document named here is made up or from the
libraries' own public test sets.

## What was wrong

The last reviewer of release 5.2 built files by hand that the page check calls "checked" although a person sees more on the
page than it did: mostly a scan with hidden text, kept where pypdf passes over something with a line in its log alone, or
written in a way other readers follow and pypdf, or the check itself, does not. Release 5.1 has holes of the same kinds. A
page wrongly called "checked" is what the check exists to prevent (D983), so the shapes are closed; nothing waits for them.
Four reviewers, each from another side, were then told to break this change, and two more to break each repair of it alone.
What they found of either kind is closed here too, or stands under the known limits.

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
- *More operands than an operator takes*: viewers read the last ones, pypdf the first. The page is unread, for every operator
  the check follows and those that place and show text. No program is known to write one. So is a page with a NUL byte in an
  operator, white space to other readers and a part of the operator to pypdf.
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

**R53-2 - the date stage's two texts part, and join, pieces of text as the page draws them, where release 5.2 did not.** The
two texts, plain and laid out, are the guard on the first date read: the words it quotes must stand in one of them.

- *A space that is drawn counts as wide as it is drawn*, in a font of two-byte codes that gives no width for it (both texts).
  pypdf works one figure out for such a font and uses it twice: for the gap that parts two pieces, and for a drawn space.
  Release 5.2 set that figure to 200 thousandths of the type's size for the gap (R52-6), and so shortened the drawn spaces:
  in bold that Chrome makes itself, a line "DOS: 12/14/2026" could read "DOS: 1 2/14/2026", the right date not found and a
  wrong one found whole.
- *The place moves on behind every string shown* (laid out). pypdf moves it at a number of a TJ array alone, so a string shown
  right behind another stood in the other's place, and a gap the page does not have came after it. Such bold is drawn so. A
  font of two-byte codes with a code table of its own, as a PDF's built-in Japanese and Korean ones have, is left as pypdf
  reads it: pypdf finds no widths there and counts every sign as a full one.
- *Two pieces of one text object are parted at the narrower of the two figures* pypdf 6 and pypdf 7 work out for a font that
  gives no width for its space (laid out). pypdf 6 took the space from the width the font gives to every sign it does not
  name, pypdf 7 takes it from the average of the signs' widths; where the font's own figure is the smaller one, as Ghostscript
  writes such fonts, a row's number 1 a tenth of the type's size before "2/14/2026" read "12/14/2026". The font's own figure
  counts for no less than the plain text's 200 thousandths: a font may name any, 1 too, and a space of no width would part
  nothing.
- *No font's space counts for more than Arial's*, 280 thousandths of the type's size, for the gap that parts (both texts).
  Half of Courier's is wider than the room between two cells of a tight table.
- *A gap of more than half a space parts two text objects of a line*, as it parts two pieces of one (laid out). pypdf puts
  each object in the column that the page's mean width of a sign gives it, and a row's number and the date beside it, each an
  object of its own in a browser's table, could meet in neighbouring columns. What its columns part stays parted.
- *Letter spacing parts nothing* (laid out). Many programs show letter-spaced text one sign at a time, and the room between
  two signs is then a gap like any other: "12/14/2026" read "1 2/14/2026". What tells it from the room between two cells is
  what a whole row of single signs shares. A gap beside a digit is letter spacing where it is no wider, or by a fifth of a
  space at most, than the least gap that three of them are like, and a third of them all; and only in a row of six signs or
  more, for no date has fewer. Between two other signs two gaps alike within half a space are enough. A longer piece ends the
  row, and a gap of half the type's size, or a move back, leads to another part of the line and is none.
  Two earlier forms of this rule read ordinary pages wrong, and the reviewers found it. The first took a move back for letter
  spacing: a browser draws a header's left and right parts first and what stands between them last, and "Visit 1", a name
  and "2/14/2026" read "Visit 12/14/2026". The second judged a gap by the one beside it: a side, a row's number and a day,
  each in a cell of its own, read "12 Feb 2026".
- *A blank beside a slash, a dash or a point between two digits says nothing* where the quoted words are looked for. They are
  sought on every page as they are written first; then with no such blank in them, in a text whose blanks on ONE side of a
  slash or a dash are taken out; then with one on each side of the sign. A page that gives each number of a date a little
  room reads "12 / 14 / 2026", and one whose signs a program places by another font's widths, as jsPDF does with a page of
  HTML, "12/ 14/ 2026". A blank on both sides in the text stays where it is, for it may part a count from a date: "Injection
  2 - 12-2026" states no 2-12-2026. And a part of a longer date is no quote in either of the two other ways.
- *A blank before a colon, a semicolon, a comma or a closing bracket says nothing* there either: many a form sets the colon a
  little off its label, "Date of service : 12/14/2026".
- *What q saves Q gives back* (laid out). pypdf gives back the matrix and the font alone, so the letter spacing of a heading
  between the two stayed on for all that came after it, and a room's number ran into the date 20 points on.

The first of these and the gap between two text objects were found after release 5.2 had merged, by reading the fonts whose
words it splits and release 5.1 does not. They did not hold that release back: the fonts are rare, and these texts only guard
a date that two separate reads must give alike. Its declaration and its act report name them.

**R53-3 - the older QuillMD application's exception for pypdf 6.21.4 (R52-2) is held by a test of its own.** It stood in CPT
Studio's tests, which run only when a change touches CPT Studio, so a change to the older application alone could widen the
worker's limits, or open an uploaded PDF elsewhere, with nothing failing. It now runs on every pull request. The two limits
are read from the worker's own function as it runs: they come first, and are no wider than today's. The rest is read from the
code: the worker ends without its sandbox, no other module uses an engine function that leads to pypdf, and none imports pypdf
but the engine and an operator's tool that reads the PDFs it made itself. A comment, a docstring or a lower limit does not
fail it. The audit sets aside the two known advisories by number and no other, while the pins are the ones they are about.

No version label, prompt, model, request, setting, migration or page moves. Two installer tests are added with it: a healthy
converter that has the equal swap numbers of an earlier release is replaced, and `verify` refuses it (R52-3).

## Measured, with the application's own functions

Every PDF was read through the bounded child of release 5.1 (pypdf 6.21.4), of release 5.2 and of this change (7.4.2). A page
is right where every quote with its date is found, and wrong where one that states another date is.

| what | read by this change |
|---|---|
| 1,814 PDFs that are not built to break a reader | the page facts of release 5.2 on 1,808, and the other 6 are files made with a page missing, unread as a whole now; its two texts to the byte on 1,756, the laid-out one alone differs on 55, the plain one alone on 1, both on 2 |
| the 122 PDFs whose texts moved between versions, against an independent reader's 438,747 passages and 4,486 dates | no date lost to release 5.2 and 30 more found (4,245 against 4,215); laid out alone 367 more (3,513 against 3,146); 389,851 passages found (5.2 382,214, 5.1 378,454) |
| 8,964 pages whose dates are known, in four sets (3,546, 3,854, 832 and 732, below) | right on 8,210 (5.2 6,708), wrong on 447 (840); 1,507 pages are right that were not under release 5.2, 5 no longer are, and 18 are wrong that were not (the known limits) |
| 3,546 of them, made before the second look | right on 3,201 (5.2 2,617, 5.1 2,614), wrong on 68 (148, 120); 584 pages are right that were not under release 5.2; none that was right is lost, and none is wrong that was not |
| of these 1,162 printed from Chrome | right on 1,003 (5.2 1,000, 5.1 998), wrong on 36 (43, 44) |
| 168 such pages, a date after a space | right on all (5.2 162, 5.1 168), wrong on none (6, 0) |
| 84 such lines in seven free fonts, in plain type and in the bold, the slant and both that Chrome makes itself | right on all (5.2 82, 5.1 84) |
| 252 such tables whose cells have 0 to 2 px of padding | right on 164 (5.2 136, 5.1 80), wrong on 12 (48, 22) |
| 1,880 pages of the reviewers' own ten sets | right on 1,782 (5.2 1,237, 5.1 1,284), wrong on 20 (51, 54) |
| 3,854 pages made for the second look and by it: headers of three parts, tight tables, digits in boxes, dates in padded parts, most with spaced letters | right on 3,445 (5.2 2,818), wrong on 379 (672); 632 are right that were not under release 5.2, 5 no longer are, and 18 are wrong that were not (the known limits) |
| 832 pages made after the third look: cells of one sign before a date in parts, spaced labels before a date and spaced dates before plain words | right on all (5.2 644), wrong on none (5) |
| 732 such pages with four to eleven cells of one sign in a row, or digits a font draws closer in a spaced line | right on all (5.2 629), wrong on none (15) |
| 574 pages of the third look, each asked for every date of its set | 3,534 quotes of a date the page states are found (5.2 2,451), and every one that release 5.2 found; 73 pages accept a date not stated (77), 3 of them new (the known limits) |
| 4,048 PDFs the reviewers built against the page check | of the 56 that show a scan and that release 5.2 called checked with nothing said, 49 are unread or noted now; on 2 of the other 7 the text over the scan shows, and the last 5 are known limits. In all 116 are unread now that were checked, 1 is noted, and the other 3,931 are as before |
| 7,481 PDFs built to break a reader | on 41 of them, made to cost all of the 45 seconds a child is given, the time ran out in at least one of four runs, and what they give changes from run to run. Of the other 7,440: the page facts of release 5.2 on 6,982; 407 are unread as a whole now (343 for cross-references passed over, 47 that count more pages than are found, 17 for a dictionary given up) and 51 have a page that is; none is read that was not; its two texts to the byte on 7,375, the laid-out one alone differs on 64, both on 1 |

## Known limits

What release 5.2's ruling says of a filter's short name and of a font map of some 39,000 to 65,000 entries, and its
declaration of a glyph name that is no UTF-8 in an embedded Type 1 font, stands: such a page is unread and the date stage has
no text of it.

Where these texts do not hold a quote, the first read counts as none: the second read and a sure third settle the date, or a
person gives it.

*In the date stage's texts.* Two pieces less than about half a space apart are read as one, such as the cells 1 or 2 px apart
of a table in an ordinary typewriter font: the wrong dates left are of this kind. Release 5.1 read twelve pages better: 6 of
the 252 tables, in bold that Chrome makes itself, accept a wrong date where it accepted none, and on 6 of 504 pages that
cairo wrote, tables in bold at 16 points, the right date is refused, as in release 5.2, where it was found. Where letters are
spaced and the cells of a table touch, with no room and no line between them, nothing on the page parts a row's number from
the date beside it: 16 such tables read as one date where release 5.2 found none, and so does a date drawn over the end of a
header's left part (2 pages). Six or more cells of one sign each in a row, all alike and less than half the type's size
apart, are read as one word: none of 288 such pages accepts a wrong date, and the plain text holds the right one. A line that
sets a blank on both sides of every dash, "Hospital days 3 - 4 - 26", is accepted for a quote of 3-4-26 (3 pages), as release
5.2 accepts it where the quote has those blanks too. Spaced letters in Courier that the plain text alone holds, in a
see-through part of a page as Chrome prints it or on their side as cairo writes them, stand apart one by one: the date is
refused on 5 of 72 such pages where release 5.2 found it. In a PDF's built-in Asian fonts every sign counts as a full one, as
in release 5.2, so a number that stands within that width of a date runs into it. In a font of one-byte codes that gives no
width for its space, a drawn one counts as the gap does, as in release 5.2; no program is known to draw one there. Two
numbers in a row in a TJ array move the laid-out text's place twice. A text object that gives no place of its own is parted
from the last one in the plain text where that one's place is a matrix of the page (`cm`), and joined to it at any distance
where it is the text's own (`Tm`), as in release 5.2; no program is known to write one. A page that draws every sign by
itself takes longer to read, one of 40,000 signs about 7 seconds where release 5.2 took 6; three files made with 450,000
signs on a page run out of the 45 seconds, where release 5.2 needed 25.

*In the page check.* An update of a damaged file that pypdf passes over with other words, or with none: an entry of its table
that points a few bytes beside its object, its end mark gone, a way to the older section that is 0, an entry of a kind nobody
knows, a byte dropped or doubled in the wrong place. So with a part of a dictionary behind a key that is no name, or a page
tree that calls itself a page: the page then reads as a blank one. All as in release 5.2. A file with anything before its
`%PDF-`, which pypdf would read by working the cross-references out by itself, never reaches the check: the upload refuses
it. `/Contents` written twice in one dictionary: pypdf takes the first, viewers the last. A text mode of a number with a dash
behind it or two before it: viewers disagree whether the text shows. An inline image whose `ID` is followed by a byte that
few readers take for white space. A picture of which a misread number leaves a sliver, at a slant or under a clip, or that
one in the page's crop box makes small. On the other side, a damaged page that is blank or shows lines alone is unread where
its `/Resources` is null or names a missing object, and so is one with an operator inside another's operands, which the check
cannot tell from too many. A page of a damaged file whose compressed content breaks off is read as far as it goes, which is
what a viewer shows. A file whose own data spells out an inline image's end and the start of another by chance would be
called unread, on the safe side; none of the 1,814 has one.

*In the older application's test.* It reads names: a module loaded under a name put together as the program runs is beyond it.
