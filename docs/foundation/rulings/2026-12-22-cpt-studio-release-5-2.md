# CPT Studio - release 5.2: two libraries with a published fix, and a no-swap limit that stays - 2026-12-22

Recorded by the receiving session (6407a8c0) per AGENTS.md. The working record is the lead's decision log (D1296, D1297,
D1298). Every document named here is made up or from the libraries' own public test sets.

## The owner's message, verbatim (2026-12-22)

> yeah i stall fixes as soon as you can dont wait for a long time already told ya never wait for fixing

## What was wrong

- Two advisories were published on 2026-12-22 for libraries CPT Studio has installed. **CVE-2026-150312**: a specially made
  PDF makes pypdf before 7.2.0 use much memory. CPT Studio reads PDFs with pypdf only in a bounded child of the worker
  (768 MiB, 45 s, one at a time), so such a file costs one refused page check each time it is coded, and its ready codes with
  no matched quote wait for a person; the fix exists, so it is taken. **CVE-2026-112307**: sqlparse before 0.6.1, in an
  output format Django never asks for.
- Every container was given the same number for memory and for memory + swap. The runtime writes that limit (no swap) into
  the container's cgroup and leaves it out of the container's systemd unit, so the next `daemon-reload` on the host - the
  installer of any other program runs one - lifted it: `memory.swap.max` went back to `max`. A container's memory, with a
  document's words in it, could then be written to the server's swap file, which is not encrypted. The limit was put back
  by hand under a ruled act before most installs since 2026-11-30.

## Rulings

**R52-1 - CPT Studio reads PDFs with pypdf 7.4.2, and both applications take sqlparse 0.6.1.** Measured through the
application's own functions, on 8,097 PDFs, against release 5.1 with its own library and with R52-5 and R52-6 in place. On
the 616 that were not built to break a reader, the page check's facts are the same on 615, and the last is a file neither
version opens (7.4.2 says it is encrypted). Of 469,284 passages an independent reader sees in them, 412,604 are found in the
date stage's texts, 408,844 before; 23 are found by the earlier library alone, and of the 4,830 with a date none is lost and
none gained. Of the 7,481 built to break a reader, 144 pages that were read are now said to be unread and 78 the other way,
and no page that is still read lost a warning. A ready code with no quote matched to the file waits for a person when its
page is unread (R51-6). No version label moves: a new one would make every older document read "not checked" for no
difference in what was read of an ordinary file.

**R52-2 - the older QuillMD application keeps pypdf 6.21.4 for now, by a named exception.** It opens an uploaded PDF in one
place, a worker that may use 512 MiB and 12 s of processor time and can reach no other file and no network, so such a file
can take no more than that; it may be accepted as a template, and filling it is then refused. Its reading rules were proved
on 6.21 and it reads text pypdf now writes differently. The exception names that one advisory in both audits' commands, a
test holds the reason (the bounded worker, and that nothing else opens an uploaded PDF), and it goes when that application
takes 7.2.0 or later in a change of its own.

**R52-3 - every container asks for one byte more than its memory as memory + swap.** That number is written into the
systemd unit as well, so a `daemon-reload` puts the same limit back, and the kernel counts swap in whole pages, so it reads
0. A web, a worker or a converter must have it: their cgroups are not read, and the equal number would pass and be lifted
later. The database, whose cgroup is read, passes with either while that reads 0. Its limit was set in place by a ruled act on
2026-12-22 at 20:06Z, without a restart, and a `daemon-reload` at 20:42Z left it at 0 while the containers with the equal
number read `max`. Release 5.1's own installer refuses the byte in its `verify`, and its `db` phase puts the equal numbers back
on a database that has run 7 days and whose memory peak is under 80% of its limit (D1297 (7) said that it refuses); a
switch-back by release 5.2's installer does neither.

**R52-4 - nothing a person sees changes in daily use**: no model, request, page, migration, reference data or setting moves.
Two files of the application do, for R52-5 and R52-6.

**R52-5 - a page of which pypdf left something out without an error is never "checked".** Five independent refutations of the
library's change found that pypdf 7 passes over, with a line in its log alone, what 6.21.4 read or raised on: a form that
cannot be read, an object of a damaged object stream, contents that are no stream. A scan kept in such a form was "checked"
with no warning. The page check now notices each: the page is said to be unread, and so is a file whose page tree names such
an object. The one exception is D983's: unreadable forms that may paint under a quarter of the page together (a logo, a
stamp) are left out and the page is read, as before.

**R52-6 - the date stage reads a page's text with the pieces it draws apart kept apart, as before.** pypdf 7 may join two such
pieces with nothing between. "Page 1 of 1" beside "2/14/2026", or a row's number 1 in the cell before that date, read
"12/14/2026", and the guard on the first date read took a date the note never states. It has two causes. From its version
7.2.0 pypdf looks at the last move before the next words alone; and it takes a font that gives no width for a space, as a
browser embeds one, to have a much wider one than pypdf 6 did. For this one read pypdf is made to compare each move with the
last one and to count such a space as release 5.1's library did. Two narrower repairs were refuted the same day and replaced:
a line break where a text object ends by moving away (many programs move twice before the first words), and the moves alone
(tables printed from Chrome in Courier). No prompt, label or guard moves.

**Known limits.** A page whose own content names a filter by its short name (`/Fl`; PDF keeps those for inline images), or
whose font map has some 39,000 to 65,000 entries or more (by the way it is written; the largest in 1,814 ordinary files has
85), is said to be unread, and the date stage has no text of it: pypdf 7 refuses both. On a scan kept that way a code can be
ready with the fax line as its quote, as before release 5.1; the document's own warning says that its pages could not be
looked at. Two pieces of a line are still read as one, as before, where the second starts less than about half a space after
the first in a font that has a space, where a small line follows close under a large title, or where the right piece is drawn
before the left, each placed by one move; new, on hand-made pages only, are the right piece first with extra letter or word
spacing; letter-spaced pieces, and gaps in bitmap fonts, under about a seventh of the type's size; and, in the second of the
two texts the guard searches, a gap of 1.0 to 1.3 pt in 10 pt type inside one text object, in an embedded font with no space
and a default width below its letters' average, as Ghostscript writes such fonts (up to 2.8 pt where the font says that all
its signs have one width). In the report scan of the operator tools, a machine term that opens a line right after a word
written right to left is not found. Some shapes a reviewer built by hand are still "checked" although a person sees more:
after an update of the file, an object table with an odd line, or with a reference where a number belongs (an older state of
the page is read); a form or a picture whose kind is given by a reference; an empty inline picture. None of 1,814 ordinary
files has one, and release 5.1 has holes of the same kinds in other spellings. A small change of its own closes these shapes
and the last of the small gaps after the install. A page of a damaged file whose compressed content breaks off is read as far
as it goes, which is what a viewer shows.

**2026-12-23:** the small change named here (release 5.3) is withdrawn by the owner's decision, and these limits stand:
[`2026-12-23-cpt-studio-date-of-service-by-agents.md`](2026-12-23-cpt-studio-date-of-service-by-agents.md).
