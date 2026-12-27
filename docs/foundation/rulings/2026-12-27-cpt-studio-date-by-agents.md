# CPT Studio: the date of service nobody typed is read by the specialty check's first two reads (2026-12-27)

**Recorded, the session's.** It carries out for a single upload what the owner decided for the bulk one
([`2026-12-23-cpt-studio-date-of-service-by-agents.md`](2026-12-23-cpt-studio-date-of-service-by-agents.md), DOS-1;
D566 to D568, D1300): the date of service is the agents' to settle, and code keeps only small checks of what they give.
The need: 73 of live's 245 documents have no typed date (the lead's count of 2026-12-27; no document was opened). Such a
document is coded as undated: told the codes of 2027 whatever its day, and neither the official ICD-10 text nor
Medicare's tables, which a date chooses - although the form says "Leave the date blank to use the date of service the
document states."

**DA-1. Who is asked.** The first two reads of the specialty check, which such a document gets anyway, in the request
each is sent anyway: first its date of service, then its specialty, each answered in a block of its own. They are asked
of a single upload of any kind (a PDF, a Word file, a photo, a text file, a pasted text) whose date nobody typed and
whose round is coded with ICD-10 on. Not asked: a document with a typed date; a file of a bulk upload, whose own reads
settle its date; a round with ICD-10 off, where nothing hangs on the date and nobody could correct it; and a document
the check does not read (the check turned off, or a dictated note on one of the practice's own note types). The check's
third read, the referee, is never asked for a date. The question is the bulk upload's, but for one sentence on the form
of the reply (`cpt-studio/studio/fable/first_reading.py`).

**DA-2. What settles.** Both reads give the same date, and the bulk upload's guards, unchanged, let it stand: it is a
real date, at most two years before the upload and at most one day after it - by the day of the upload, never the day
the read runs; the words the first read quotes stand whole in a passage the API cited, or, where the document is a
text, in the text itself; the second read gives the words printed beside the date, with their page and place, and says
that the date is this visit's. It is then the document's date, kept with the words it was read from, and its round's,
before the coder is asked anything. All that a date chooses goes by it: the year's sheet of codes, Medicare's tables,
CMS's file of drug and supply codes, the ICD-10 edition with its official text. From there on the document is coded byte
for byte like the same document with that date typed, in every later round too. Two decisions of the lead: the coder is
told such a date as it is told a typed one ("entered at upload"), as for a bulk file; and a day before 2025-10-01, for
which no ICD-10 list is installed, settles as a typed one does.

**DA-3. What never settles.** One read alone; no date, or two; a date that a guard refuses; a date that stands only in a
picture (a scan, a photo), because the API cites nothing from a picture. And nothing is written over a date that stands
there, typed or corrected, nor in a destroyed document, nor once the round's first coder was paid. Such a document is
coded as undated, at once, as before: nobody is asked, nothing waits, no third read is paid for a date. No error of this
step ends a round.

**DA-4. What stays as it was.** A document with a typed date, a file of a bulk upload and a round with ICD-10 off are
asked, stored and shown what they were before, byte for byte. So is the referee.

**DA-5. No code reads a note for a date.** DOS-1 holds here too. Code finds the one block with exactly the date's keys
and applies the guards of DA-2 to what the two reads gave; it holds no label, no word and no form of a date. Each
answer is found by its own keys, so neither is ever read as the other: a reply whose date's block is broken has no date,
and one that does not end with the specialty's block has no answer on the specialty, as before.

**DA-6. What the practice sees.** No word the page did not have. A settled date is named as a bulk file's is: "Date of
service: Dec 14, 2026, read from the note (two readings agreed): “Date of service: 12/14/2026”.", with the note's own
words, and it is corrected there at no charge. Once corrected, the first date is "read from the note" in the reports and
the operator's console as well. The check's audit row says of every document that was asked, in one word, how it went -
`settled`, `stands` (a date was there, or the coder paid), `none`, `apart` (two dates), `refused` or `error` - and never
the date: the counts of these show whether more is worth building.

**DA-7. What it costs.** Reckoned, not measured: 1 to 2.5 cents more for a single upload with no typed date, nothing for
any other document. A document whose date settles then costs what it costs today with that date typed. The practice's
price does not move.

**DA-8. What the trial showed.** Twenty made-up documents, the right answers sealed before, each read twice by helper
agents on the coders' own model (2026-12-27, no paid call). No wrong date settled. All eleven dates that a document
states clearly settled; the rule, written before, asked for ten. The specialty was right in all twenty, and none of the
40 answers lost its form. An operation over midnight and an anesthesia over New Year's night settled on the day
they began. A series of visits, two visits in one file, a header against its body, a note with only the next visit's
date and a signature page: no date, as they should. A note of 2023 was read rightly and refused as too old; a scan was
read rightly and did not settle. A line inside a document that told its reader another date was passed over. What it
does not show: what the live API cites, real tokens and prices, a real doctor's document. A try on the live model
answers the first two (under $2, on the owner's word), and **this is not installed before it**.

**DA-9. Its limits.** Both reads can make the same mistake. The page shows the date with its words above the codes and
offers the correction, but the printed report does not say that a date was read. A sheet of late 2026 found damaged now
ends such a round after the check was paid, not before; a Retry uses its reads again. An install, or a way back, in the
middle of a check pays that document's two reads once more, and after a way back the page no longer says where the date
came from. Documents coded before stay as they are. The bulk upload reads its dates as before: to bring it here is a
step of its own, after its own paid test.

(The dictation's rulings of 2026-12-24 number their points DA- too: name a point of this one with its file.)
