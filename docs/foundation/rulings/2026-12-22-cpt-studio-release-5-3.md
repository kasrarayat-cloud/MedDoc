# CPT Studio - release 5.3: what hand-made PDFs still hid from the page check - 2026-12-22

Recorded by the receiving session (6407a8c0) per AGENTS.md. The working record is the lead's decision log (D1298 to D1300).
It is the small change of its own that release 5.2's ruling names. Every document named here is made up or from the
libraries' own public test sets.

## What was wrong

The last reviewer of release 5.2 built files by hand that the page check calls "checked" although a person sees more on the
page than it did: mostly a scan with hidden text, kept where pypdf passes over something with a line in its log alone, or
written in a way other readers follow and pypdf, or the check itself, does not. Release 5.1 has holes of the same kinds. A
page wrongly called "checked" is what the check exists to prevent (D983), so the shapes are closed; nothing waits for them.
Four reviewers, each from another side, were then told to break this change, and others to break each repair of it: four looks
in all. What they found of either kind is closed here too, or stands under the known limits.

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

- *A space that is drawn counts as wide as it is drawn*, in a font of two-byte codes that gives no width for it (both
  texts). pypdf works one figure out for such a font and uses it twice: for the gap that parts two pieces, and for a drawn
  space. Release 5.2 set that figure to 200 thousandths of the type's size for the gap (R52-6), and so shortened the drawn
  spaces: in bold that Chrome makes itself, a line "DOS: 12/14/2026" could read "DOS: 1 2/14/2026", the right date not
  found and a wrong one found whole.
- *The place moves on behind every string shown* (laid out). pypdf moves it at a number of a TJ array alone, so a string
  shown right behind another stood in the other's place, and a gap the page does not have came after it. Such bold is
  drawn so. A font of two-byte codes with a code table of its own, as a PDF's built-in Japanese and Korean ones have, is
  left as pypdf reads it: pypdf finds no widths there and counts every sign as a full one.
- *Two pieces of one text object are parted at the narrower of the two figures* pypdf 6 and pypdf 7 work out for a font
  that gives no width for its space (laid out). pypdf 6 took the space from the width the font gives to every sign it does
  not name, pypdf 7 takes it from the average of the signs' widths; where the font's own figure is the smaller one, as
  Ghostscript writes such fonts, a row's number 1 a tenth of the type's size before "2/14/2026" read "12/14/2026". The
  font's own figure counts for no less than the plain text's 200 thousandths: a font may name any, 1 too, and a space of
  no width would part nothing.
- *No font's space counts for more than Arial's*, 280 thousandths of the type's size, for the gap that parts (both texts).
  Half of Courier's is wider than the room between two cells of a tight table. In the plain text only where the laid-out
  text holds the words too, since a quote is sought in both: not in a form the page shows, nor in turned text, whose
  spaced letters would stand apart one by one with no other text to hold them.
- *A gap of more than half a space parts two text objects of a line*, as it parts two pieces of one (laid out). pypdf puts
  each object in the column that the page's mean width of a sign gives it, and a row's number and the date beside it, each
  an object of its own in a browser's table, could meet in neighbouring columns. What its columns part stays parted.
- *Letter spacing parts nothing, and two numbers that meet stay apart* (laid out). Many programs show letter-spaced text
  one sign at a time, jsPDF each in a text object of its own, and the room between two signs is then a gap like any other:
  "12/14/2026" read "1 2/14/2026". What tells it from the room between two cells is the line's other gaps, never the one
  alone. A line is judged when the whole page is read, from left to right, whatever the turn and the text objects its
  parts are drawn in, and its gaps are measured in the type's size. Beside a digit a gap is letter spacing only in a run
  of single signs shown one right after the other, all in one text object or each in its own: where three such gaps of the
  line's runs of that kind are alike within .03, and it is no wider than the least of the run's own that are, or than
  others that three share up to .1 wider. Where a word or a number goes on in a longer piece that stands as near to the
  run as its signs to each other, they are cells. Two numbers that meet where no letter spacing stands between them are
  one only where the gap is the letter spacing beside them, or, where there is none, .07 at most: programs set the parts
  of one number less than .03 apart, and in the 1,814 ordinary files below, 30 pages of each at most, no two stand between
  that and .5. Between two other signs two alike within .14 are enough, for no date hangs on them. A gap beside a blank
  that the page draws tells nothing, and one of .5 or more leads to another part of the line. Three earlier forms of this
  rule read ordinary pages wrong, and the reviewers found it. The first took a move back for letter spacing: a browser
  draws a header's left and right parts first and what stands between them last, and "Visit 1", a name and "2/14/2026"
  read "Visit 12/14/2026". The second judged a gap by the one beside it: a side, a row's number and a day, each in a cell
  of its own, read "12 Feb 2026". The third judged a whole line by the least gap that three share: a row's number in the
  cell before a spaced date, as near to it as its signs to each other or nearer, read as its first digit.
- *A blank beside a slash, a dash or a point between two digits says nothing* where the quoted words are looked for. They
  are sought on every page as they are written first; then with no such blank in them, with one behind each of those
  signs, one before it, and one on both sides, whether or not the quote has them. A page that gives each number of a date
  a little room reads "12 / 14 / 2026", and one whose signs a program places by another font's widths, as jsPDF does with
  a page of HTML, "12/ 14/ 2026". For these other ways a blank on ONE side of a slash between two digits goes out of the
  text too. One on both sides stays, and any beside a dash, for it may part a count from a date: "Injection 2 - 12-2026"
  states no 2-12-2026. And what they find is no quote where a slash, a dash or a point and a digit follow right behind: it
  is then the head of a longer number.
- *A blank on either side of a colon, and one before a semicolon, a comma or a closing bracket, says nothing* there
  either: many a form sets the colon a little off its label, "Date of service : 12/14/2026", or the date right behind it.
- *A number that a line's end breaks behind its dash is one* (plain). A browser breaks "12-14-2026" so in a narrow cell,
  with no blank there.
- *What q saves Q gives back* (laid out). pypdf gives back the matrix and the font alone, so the letter spacing of a
  heading between the two stayed on for all that came after it, and a room's number ran into the date 20 points on.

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
is right where every quote with its date is found, and wrong where one that states another date is. In brackets what release
5.2 gives, and behind it release 5.1 where it was measured.

| what | read by this change |
|---|---|
| 1,814 PDFs that are not built to break a reader | the page facts of release 5.2 on 1,808, and the other 6 are files made with a page missing, unread as a whole now; its two texts to the byte on 1,756, the laid-out one alone differs on 51, the plain one alone on 1, both on 6 |
| the 122 PDFs whose texts moved between versions, against an independent reader's 438,747 passages and 4,486 dates | no date lost to release 5.2 and 36 more found (4,251 against 4,215); laid out alone 373 more (3,519 against 3,146); 389,858 passages found (5.2 382,214, 5.1 378,454), and the 55 lost are formulas and words of one book |
| 8,964 pages whose dates are known, in four sets (3,546, 3,854, 832 and 732, below) | right on 8,402 (6,708), wrong on 309 (840); 1,694 pages are right that were not under release 5.2; none that was right is lost, and 1 is wrong that was not (the known limits) |
| 3,546 of them, made before the second look | right on 3,215 (2,617, 5.1 2,614), wrong on 29 (148, 120); none is lost, and none is wrong that was not |
| of these 1,162 printed from Chrome | right on 1,013 (1,000, 5.1 998), wrong on 25 (43, 44) |
| 168 such pages, a date after a space | right on all (162, 5.1 168), wrong on none (6, 0) |
| 84 such lines in seven free fonts, in plain type and in the bold, the slant and both that Chrome makes itself | right on all (82, 5.1 84) |
| 252 such tables whose cells have 0 to 2 px of padding | right on 168 (136, 5.1 80), wrong on 4 (48, 22) |
| 1,880 pages of the reviewers' own ten sets | right on 1,782 (1,237, 5.1 1,284), wrong on none (51, 54) |
| 3,854 pages made for the second look and by it: headers of three parts, tight tables, digits in boxes, dates in padded parts, most with spaced letters | right on 3,623 (2,818), wrong on 280 (672); none is lost, and 1 is wrong that was not (the known limits) |
| 832 pages made after the third look: cells of one sign before a date in parts, spaced labels before a date and spaced dates before plain words | right on all (644), wrong on none (5) |
| 732 such pages with four to eleven cells of one sign in a row, or digits a font draws closer in a spaced line | right on all (629), wrong on none (15) |
| 574 pages of the third look, each asked for every date of its set | 3,612 quotes of a date the page states are found (2,451), and every one that release 5.2 found; 73 pages accept a date not stated (77), 3 of them new (the known limits) |
| 9,491 pages of the fourth look and like them: a row's number, a side and a day in cells beside a spaced date, dates in parts of two types, blanks on either side of a slash or a dash | right on 8,681 (4,168), wrong on 303 (472); none is lost, and 73 are wrong that were not (the known limits) |
| 640 tables put together at random, 2,088 days | every day found (1,391); 1 page accepts another day (none) |
| 15,992 pages made after the fourth look: worded dates and cells in every step of letter spacing, spaced dates glued between plain words, a day in bold | right on 13,752 (8,097), wrong on 640 (657); 6 are lost, and 374 are wrong that were not, all with a cell as near to a spaced date as its signs to each other, or nearer (the known limits) |
| 3,663 of the pages above, each date asked for with the words before it | 4,728 such quotes found (4,198), 4 that release 5.2 found are not |
| 4,048 PDFs the reviewers built against the page check | of the 56 that show a scan and that release 5.2 called checked with nothing said, 49 are unread or noted now; on 2 of the other 7 the text over the scan shows, and the last 5 are known limits. In all 116 are unread now that were checked, 1 is noted, and the other 3,931 are as before |
| 7,481 PDFs built to break a reader | on 43 of them, made to cost all of the 45 seconds a child is given, the time ran out in at least one of six runs, and what they give changes from run to run. Of the other 7,438: the page facts of release 5.2 on 6,980; 407 are unread as a whole now (343 for cross-references passed over, 47 that count more pages than are found, 17 for a dictionary given up) and 51 have a page that is; none is read that was not; its two texts to the byte on 7,364, the laid-out one alone differs on 61, the plain one alone on 11, both on 2 |

## Known limits

What release 5.2's ruling says of a filter's short name and of a font map of some 39,000 to 65,000 entries, and its
declaration of a glyph name that is no UTF-8 in an embedded Type 1 font, stands: such a page is unread and the date stage has
no text of it.

Where these texts do not hold a quote, the first read counts as none: the second read and a sure third settle the date, or a
person gives it.

*In the date stage's texts.* Two pieces less than about half a space apart are read as one, but for two numbers in the
laid-out text. The plain text still reads two numbers as one that stand less than an eighth of the type's size apart, as
release 5.2 does, such as the cells of a table with 1 px of padding: nearly all wrong dates left are of this kind. A program
that draws every sign by itself and sets a row's number as near to a date as the date's signs to each other, or nearer, says
nothing that parts the two: release 5.2 found neither date there, and this change finds the wrong one on 47 of 216 such
pages, and on 374 of 5,184 made in steps, nearly all from .15 of the type's size on. So with a form's digits in boxes less
than half the type's size apart, two dates in one row of even boxes (25 of 216 pages), a table without padding whose number
touches the date (1 of 768), and a day of two digits of which one alone is in bold, more than half a space from the other:
"1 2/14/2026" states 2/14/2026 there. A page number "- 3 -" between a line that ends in 12 and one that begins with 2026
passes for 12-3-2026, and "Hospital days 3 - 4 - 26" for 3-4-26; release 5.2 accepts them where the quote has those blanks
too. A label whose letters stand apart by two measures that differ by more than half of Arial's space, "D O S", reads apart,
as in release 5.2; 4 labels of 4,198 that release 5.2 found are lost, 3 of them on pages of jsPDF. In a form the page shows
and in turned text half a font's own space parts, as in release 5.2: two cells of a tight table in Courier are one there.
Release 5.1 read eight of the 3,546 pages better, as it did beside release 5.2: 2 tables in bold that Chrome makes itself
accept a wrong date where it accepted none, and on 6 that cairo wrote in bold at 16 points the right date is refused. In a
PDF's built-in Asian fonts every sign counts as a full one, as in release 5.2, so a number that stands within that width of
a date runs into it. In a font of one-byte codes that gives no width for its space, a drawn one counts as the gap does, as
in release 5.2; no program is known to draw one there. Two numbers in a row in a TJ array move the laid-out text's place
twice. A text object that gives no place of its own is parted from the last one in the plain text where that one's place is
a matrix of the page (`cm`), and joined to it at any distance where it is the text's own (`Tm`), as in release 5.2; no
program is known to write one. A page that draws every sign by itself takes longer to read: one of 40,000 signs 5.4 seconds
where release 5.2 took 4.7, and three files made with 450,000 signs on a page 26 where it took 22.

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
