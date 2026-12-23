# CPT Studio - release 5.3: what hand-made PDFs still hid from the page check - 2026-12-22

Recorded by the receiving session (6407a8c0) per AGENTS.md. The working record is the lead's decision log (D1298, D1299). It
is the small change of its own that release 5.2's ruling names. Every document named here is made up or from the libraries'
own public test sets.

## What was wrong

The last reviewer of release 5.2 built files by hand that the page check calls "checked" although a person sees more on the
page than it did: mostly a scan with hidden text, kept where pypdf passes over something with a line in its log alone, or
written in a way other readers follow and pypdf, or the check itself, does not. None of 1,814 ordinary files has such a shape,
and release 5.1 has holes of the same kinds. A page wrongly called "checked" is what the check exists to prevent (D983), so
the shapes are closed; nothing waits for them.

## Rulings

**R53-1 - what pypdf tells its log alone counts, and an ambiguous page is unread, never "checked".**

- *A file of which pypdf passed over a part of the cross-references* - an odd line, a header or a trailer number it cannot
  read - is unread: an update of the file may be in that part, and other readers show it. pypdf says so in its log alone,
  so for this one read a small stand-in takes the place of its logging function. It keeps two facts, writes nothing, and
  looks at the fixed words of a message only, never at what they are filled with, which can quote the file.
- *Where pypdf took a number it could not read for 0* (`--792`, `792-`), a form nobody could read counts as the whole page,
  and a picture that comes out nowhere makes the page unread: its place may hang on that number. An ordinary page with such
  a number and neither of the two is read as before.
- *More operands than an operator takes*: viewers read the last ones, pypdf the first. The page is unread. No program is
  known to write one.
- *An inline image whose data holds its own end and the start of another* swallowed what the page paints between them. The
  page is unread. An image with those letters among its data by chance, with no second image after them, is read.
- *A page that names resources that are not there* is unread: pypdf reads no text of it, and other readers mend the file.
- *A kind, a matrix or a box written with references* is read through them: a scan, a form or a fill-in box whose
  `/Subtype` is one was not seen, and hidden text in a font of two-byte codes was counted twice. A form whose matrix is no
  matrix has no bounded place.

**R53-2 - the date stage's two texts part, and join, pieces of text as the page draws them, where release 5.2 did not.** The
two texts, plain and laid out, are the guard on the first date read: the words it quotes must stand in one of them.

- *A space that is drawn counts as wide as it is drawn* (both texts). For a font that gives no width for its space pypdf works
  one figure out and uses it twice: for the gap that parts two pieces, and for a drawn space. Release 5.2 set that figure to
  200 thousandths of the type's size for the gap (R52-6), and so shortened the drawn spaces of a font of two-byte codes: in
  bold that Chrome makes itself, a line "DOS: 12/14/2026" could read "DOS: 1 2/14/2026", the right date not found and a wrong
  one found whole.
- *The place moves on behind every string shown* (laid out). pypdf moves it at a number of a TJ array alone, so a string shown
  right behind another stood in the other's place, and a gap the page does not have came after it. Such bold is drawn so.
- *Two pieces of one text object are parted at the narrower of the two figures* pypdf 6 and pypdf 7 work out for such a font
  (laid out). pypdf 6 took the space from the width the font gives to every sign it does not name, pypdf 7 takes it from the
  average of the signs' widths; where the font's own figure is the smaller one, as Ghostscript writes such fonts, a row's
  number 1 a tenth of the type's size before "2/14/2026" read "12/14/2026". This closes the last of R52-6's named gaps there.
  The font's own figure counts for no less than the plain text's 200 thousandths: a font may name any, 1 too, and a space of
  no width would part nothing.
- *A gap of more than half a space parts two text objects of a line*, as it parts two pieces of one (laid out). pypdf puts each
  object in the column that the page's mean width of a sign gives it, and a row's number and the date beside it, each an object
  of its own in a browser's table, could meet in neighbouring columns. What its columns part stays parted.

The first two were found after release 5.2 had merged, by reading the fonts whose words it splits and release 5.1 does not.
They did not hold that release back: the fonts are rare, and these texts only guard a date that two separate reads must give
alike. Its declaration and its act report name them.

**R53-3 - the older QuillMD application's exception for pypdf 6.21.4 (R52-2) is held by a test of its own.** It stood in CPT
Studio's tests, which run only when a change touches CPT Studio, so a change to the older application alone could widen the
worker's limits, or open an uploaded PDF elsewhere, with nothing failing. It now runs on every pull request and reads the
code itself: the two limits come first and under no condition, a worker without its sandbox ends, and nothing but that worker
imports pypdf or an engine function that leads to it. A comment, a docstring or a lower limit does not fail it. Both audits'
exceptions are found wherever they stand in the command, an extra one on a line of its own too.

No version label, prompt, model, request, setting, migration or page moves. Two installer tests are added with it: a healthy
converter that has the equal swap numbers of an earlier release is replaced, and `verify` refuses it (R52-3).

## Measured, with the application's own functions

Every PDF was read through the bounded child of release 5.1 (pypdf 6.21.4), of release 5.2 and of this change (7.4.2).

| what | read by this change |
|---|---|
| 1,814 ordinary PDFs | the page facts of release 5.2 on every one; its two texts to the byte on 1,760; on 54 the laid-out text alone differs |
| the 117 PDFs whose texts moved between versions, against an independent reader's 438,434 passages and 4,486 dates | no date lost to release 5.2 and 18 more found (4,233 against 4,215); laid out alone 355 more (3,501 against 3,146); 383,155 passages found (5.2 381,903, 5.1 378,144) |
| 1,162 pages printed from Chrome | the right date found on 1,000 (5.2 1,000, 5.1 998), a wrong one accepted on 41 (43, 44) |
| 168 such pages, a date after a space | right on all, none shortened; in bold release 5.2 shortened 6 of 84 |
| 336 such pages: seven free fonts, three sizes, in plain type and in the bold, the slant and both that Chrome makes itself | a line of text: right on all 84 (5.2 82); a table whose cells have 0 to 2 px of padding: the right date found on 34 of 63 in each of the four types (5.2 the same; 5.1 34, and 6 in the two bold ones), a wrong one accepted on 10 (5.2 12; 5.1 11, and none in the two bold ones) |
| the reviewers' own 14 sets of hand-made and printed pages | none reads worse than under release 5.2 or 5.1; 15 read better than under 5.2 |
| 7,481 PDFs built to break a reader | the page facts of release 5.2 on 7,457; 7 files it called looked at are unread now (a passed-over part of the cross-references), and 2 pages; 15 pages at the edge of the child's memory are read this time |

The wrong dates left are all of one kind, the first of the known limits below: cells closer than about half a space.

## Known limits

What release 5.2's ruling says of a filter's short name, a font map of some 39,000 to 65,000 entries and a glyph name that is
no UTF-8 in an embedded Type 1 font stands: such a page is unread and the date stage has no text of it. So does this, in both
texts and in every release so far: two pieces less than about half a space apart are read as one, such as a table's cells 2 px
apart in an ordinary typewriter font. Two numbers in a row in a TJ array move the laid-out text's place twice, and a text object
that gives no place of its own is parted from the last one in the plain text; no program is known to write either. A page of a
damaged file whose compressed content breaks off is read as far as it goes, which is what a viewer shows. A file whose own data spells out an inline image's end and the
start of another by chance would be called unread, on the safe side; none of the 1,814 has one.
