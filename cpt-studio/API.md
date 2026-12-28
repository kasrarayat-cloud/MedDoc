# CPT Studio customer API

Client contract `customer-2026-12-31` (`studio/client_contract.py`; the fix passes' line identity, the id of each
decision shown, which an undo names, and the round an export names). Handlers:
`studio/api.py`; every payload is built by `studio/customer.py` from stored rows on each request.
`ops/verification/customer-contract.json` lists the keys and `ops/verification/customer-denylist.json` what a customer
response may never carry; the browser walk (`ops/walk.cjs`) holds the deployed site to both.

Release 2 (RELEASE-2-SPEC R2-15 to R2-21 and R2-24) pages the lists (`GET /api/encounters`), adds the search
(`POST /api/encounters/search`), a validator for the in-page view of a PDF (`ETag`, answered `304` when the page holds
it), `opens_pdf` on each list row, and the session carried by the page shell. A page of release 1 left open is told to
reload by the client header (below) before any of these is read, so it never reads a page as the whole list.

## Conventions

- **Session authentication** (`/login/`). A call without a session answers `401 {"error": "Sign in to continue."}`.
- **The client header.** The page sends `X-CPT-Studio-Client: customer-2026-12-31` on every API call. A call without it,
  or naming another build (a tab left open across an install), answers `409 {"error": "CPT Studio was updated. Reload
  this page to continue.", "error_code": "client_outdated"}` before the view runs. Downloads and the in-page view of the
  original are browser navigations and are outside the contract.
- **CSRF** on every POST (`X-CSRFToken` from the `cptstudio_csrf` cookie). Request bodies are JSON
  (`Content-Type: application/json`) except the upload, which is multipart.
- **Tenancy.** Every record is scoped through the caller's active membership: another workspace's encounter or export
  answers `404 {"error": "Not found."}`.
- **Roles.** Owners and reviewers may change things (upload, answer, decide, stop, resume, retry); a viewer reads and
  exports. A viewer's change answers `403`.
- **Errors** are JSON `{"error": "<the member's sentence>"}`, with `details` where there are any: `400` invalid input,
  `404` not found, `409` not now (a job is running, the round is not done, nothing to resume). No exception or stored
  text is ever echoed.
- **Responses** are `Cache-Control: no-store`. Timestamps are UTC ISO 8601 with `Z`, to the second.
- **What a customer never sees**: a vendor or model name, tokens, costs (what the coding review cost: release 4 shows a
  practice its own price, balance, bill and credit, never an AI cost), hashes, run or request ids, the word provider,
  or anything under `/ops/` (the platform-operator console, which answers a customer 404). An `ETag` on an `/api/`
  answer (release 2: only the in-page view of a PDF carries one) is a quoted UUID, never a hash; `ops/scan_customer.py`
  and the walk refuse any other.
- **Every read of a document is recorded** (release 1, C1): a page of a list or of a search, a document, its in-page
  view, its download and a report's download each write an access record - who, which practice and documents, when, from
  which address, sign-in and request - before the answer leaves. When that record cannot be written the answer is
  `503 {"error": "This could not be recorded, so nothing was shown."}` and nothing else. A document or report of another
  practice answers the same `404` as a missing one, and the attempt is recorded as refused. The page's poll of a
  document being coded (`X-CPT-Poll: 1`) is recorded at most once a minute per sign-in. `HEAD` is answered `405` by
  these reads. Release 2 (R2-21): a list's record names the documents of the page it served, in the order shown, with
  its list and cursor (never search words); the same page read again within a minute by the same sign-in, showing the
  same documents in the same order, is counted on that record. A re-open of the in-page view answered `304` is recorded
  too, as shown from the page's memory (R2-15).
- **A database that cannot be reached** (integrated refutation rounds 1 and 2, avail-0 and I2-4): a lost or unusable
  connection - one the database ended while the request ran, one it refuses (a restart, a crash, a database not yet
  accepting connections), one already closed: an `InterfaceError`, or an `OperationalError` the driver raised itself
  (no SQLSTATE) or the server raised with class `08` or `57P01`-`57P03` - answers `503` with `Retry-After: 5` and
  nothing of the request - under `/api/` `{"error": <sentence>, "details": {}}`, elsewhere a plain error page
  (`studio/db_unavailable.py`). A read's sentence (a `GET`, and the search) is "This could not be recorded, so nothing
  was shown."; a change's, which the database may have kept before the connection was lost (a decision's refresh after
  its transaction, an upload whose `COMMIT`'s answer was lost), is "This action is not available right now. Reload the
  page to see the latest state.", which says neither. A read whose own record is lost as it is written answers the same
  `503`, `Retry-After` included. Any other error the database reports - a deadlock, a cancelled statement, a lock not
  granted, a full disk - is Django's `500` with its traceback logged, as any other server error is. A recorded limit
  (I1-20): a connection lost at the session's own save after the view, in Django's write of the session's row, is
  Django's own `400` (`SessionInterrupted`: an HTML page, no `Retry-After`), not this `503`; the view's answer is not
  sent then either, and a read's record, already written, says it was served. It is rare: a request writes its session
  only when it changed it, and under `/api/` that is only its activity time, written at most once a minute
  (`SESSION_ACTIVITY_WRITE_SECONDS`). A connection the database ended between requests is replaced at the next
  request's first query and answers as usual (R2-7).
- **Limits** (release 1, C5): 10 reports made per member in 10 minutes and 60 per practice in an hour, 30 uploads per
  member in 10 minutes. A report request counts once it sets out to make a report - its first look finds no current
  copy - whatever then answers it: the report made, the copy another request made while it waited for the document's
  lock (`200`), a report that cannot be made (`503`, EXCEL-SPEC D-X-28) or a refusal found under that lock (`409`).
  One answered from a copy current at its first look (`200`), or refused before it (`400`, `409`), counts toward no
  limit and is never refused by one. Over a limit, any of these calls answers
  `429 {"error": "rate_limited", "retry_after": <seconds>}`, with the same number in `Retry-After`; the page words it
  itself. Release 2 (R2-21): 120 later list pages and searches per member a minute (a first page and the Overview are
  not counted); over it the same `429`, with nothing read or recorded.
- **A destroyed document** (release 1, D1) is in no list or count, and its routes answer `404`.

## Vocabularies

- Encounter `state` (with `state_label`): `processing` (Processing), `stopped` (Stopped), `failed` (Could not finish),
  `awaiting_answer` (Questions for you), `needs_review` (Needs your review), `ready` (Ready for approval), `reviewed`
  (Reviewed), `no_codes` (No codes found), `other_specialty` (Other specialty?: D572, the specialty check stopped it
  before coding - it waits for a person at the practice to choose Code it or Don't code it), `not_coded` (Not coded:
  the practice chose Don't code it; final, never charged), and `earlier` (Earlier review: a record of the earlier system,
  with no coding round; Review again codes it). The session's `counts.states` carries both new states as integers.
  The bulk upload adds three for a batch's document before its round 1: `reading_date` (Reading the date of
  service; its progress is `queued` and busy, its Stop offered to an owner or reviewer: REFUTE-3's Q3-S1),
  `needs_date` (Date of service needed) and `left_out` (Left out: not coded) - both `earlier` in progress, nothing
  offered, Review again refused `409` (in a closed practice with the closed practice's own sentence, as are their
  messages and blockers: never "give its date" nor "bring it back", refused there - the lead's D827 (E), R18S-1; a
  waiting or held file's blocker there "The coding review has not started: this practice is closed, so no coding can be
  started." - D836 (C), R19S-1; and a left-out file's, while a live document of its bytes stands, saying the file is
  there again - never "bring it back", refused `duplicate` then). A left-out file's blocker is said per reader (the
  lead's D836 (C), R19S-2): a person who reviews in the practice reads "This file was left out, so it is not coded:
  bring it back on this page to code it, or upload it again."; a viewer, an automated account and a reader the caller
  does not name (the practice export's) read "This file was left out, so it is not coded: a person who reviews in this
  practice can bring it back on its page to code it, or upload it again." - neither act is a viewer's, and an automated
  account's bring-back is refused; the retry's `409` to an automated account is said of whoever does it likewise, a
  waiting file's too ("A person who reviews in this practice gives the date of service of this document first, under
  Needs your date."); a file held for a paused reading is told, to every reader, what the server then does ("The date
  of service of this document is read again by itself once reading dates resumes, and its coding starts if the readings
  settle it." - the lead's D840 (C), R20S-1: nothing waits for a person's date first). The session's counts, the list's
  state filter and its state sort count such a document among those with no round (`earlier`); the documents list's
  filter also takes `needs_date` alone ("Need your date": the lead's D630 - each such document is given its date on
  its own page) and `left_out` alone ("Left out": the lead's D820 Q2 (7) - each such document brought back on its own
  page, its page the same statements as the list's other filters).
- `progress.phase`: `queued`, `reading` (the coding review), `checking` (the second check), `answering` (release 3:
  the codes and the second check are in, and the coding review looks for the answers to its questions in the
  document), `done`, `failed`, `stopped`, `earlier`.
- Code `status` (with `status_label`): `ready` (Ready for approval), `needs_answer` (Needs your answer), `needs_review`
  (Needs your review), `not_supported` (Not supported).
- `insurance`: `medicare`, `medicaid`, `commercial` (commercial or other), `unknown` (not sure).
- Round `trigger`: `upload`, `answers`, `retry`.
- Code `line`: `L1`..`Ln` for the coding review's codes in the order it listed them, then `M1`..`Mk` for the codes the
  second check added. A line, not a code, is what is decided, quoted and exported: two lines may hold one code.
- Release 3: a diagnosis's `line` is `D1`..`Dn` (the coding review's ICD-10-CM diagnoses, in its order), then `E1`..`Ek`
  (the second check's additions); it is decided, quoted and exported as a code line is. Its `letter` is `A`..`L` by
  list order (none from the 13th): a label of this page and its reports, never the claim's - the biller sets the
  claim's order and pointers.
- Release 3: a diagnosis's `reference.state` (the official-list check, R3-5): `valid`, `header` (a category, not valid
  for submission), `not_in_release`, `not_icd10cm`, `not_a_shape`, `no_release_for_date`, `date_unknown`,
  `not_installed`, `not_checked`; `reference.text` is the sentence the page shows.
- Release 3: a question's `found.state`: `found`, `conflicting` (the document says different things), `not_found`; an
  answer's `kind`: `practice`, `found` (found in the document), `chosen` (a passage he picked in a conflict).

## Endpoints

### `GET /api/session`

```json
{"user": {"id": "...", "label": "...", "initials": "AB", "actor_kind": "human|agent"},
 "workspace": {"id": "...", "name": "...",
               "specialty": "Gastroenterology|Neurosurgery|Orthopedic Surgery|Vascular surgery (vein)|Bariatrics (weight loss)|Ophthalmology (eyes)|Anesthesia",
               "time_zone": "America/Los_Angeles"},
 "role": "owner|reviewer|viewer", "can_review": true, "can_manage_team": false,
 "acknowledgement": "<the exact text an approval must send back>",
 "diagnosis_acknowledgement": "<the exact text a diagnosis's approval must send back>",
 "counts": {"documents": 3, "queue": 1,
            "states": {"processing": 0, "stopped": 0, "failed": 0, "awaiting_answer": 1, "needs_review": 0,
                       "ready": 0, "reviewed": 2, "no_codes": 0, "earlier": 0}}}
```

Release 3 (R3-9, R3-15): `diagnosis_acknowledgement` is the attestation a diagnosis's approval carries (a person's or
an agent's, as the CPT one), always present.

`can_manage_team` is true for an owner with access (release 1, C4; owner decision D15): the page then offers the Team
panel (`/api/members`).

`workspace.time_zone` (DA-27) is the name of the practice's time zone, the site's where the practice has chosen none.
The page tells every time in it, as the server prints one: `14 Jan 2027, 9:30 PM PST`. The times in these payloads
stay UTC.

`counts.queue` is the documents waiting on a member (questions to answer, codes to review or approve): the same rule
as the Review queue's list, so the two agree. An agent's acknowledgement says it is an automated agent.

Release 4 (CONTRACT J7): `counts.states` is the practice's live documents by the state each list row shows -
`processing`, `stopped`, `failed`, `awaiting_answer`, `needs_review`, `ready`, `reviewed`, `no_codes` and
`earlier`, every one present, 0 when none - where `earlier` is a document with no coding round and every other
state is a document with a round and that state: the rule the documents list's `state` filter reads, so each count
is the number of rows that filter pages through, and `awaiting_answer` + `needs_review` + `ready` is `counts.queue`.
One statement. A document with a round whose stored state is none of today's - the word `earlier` among them,
which no document with a round shows - is counted under none and found by no `state` filter, as the queue leaves
it out (the app phase recomputes every stored state at each install, so none exists afterwards).

Release 2 (R2-17): the page shell (`GET /`) carries this same payload, from the same function, in
`<body data-session-json="...">` (HTML-escaped JSON), so a page load needs no session request; the page asks for it
again at most once a minute on document opens, and after its own acts.

### `GET /api/encounters[?list=documents|queue|recent|finished|addenda][&state=<state>][&sort=<sort>][&before=<cursor>]`

One page of a list (release 2, R2-19), newest first (`created_at`, then `id`):

```json
{"encounters": [{"id": "...", "title": "...", "state": "ready", "state_label": "Ready for approval",
                 "service_date": "2026-11-02", "insurance": "medicare", "created_at": "2026-11-20T08:00:00Z",
                 "kind": "upload|paste|dictated", "opens_pdf": true}],
 "next": "20261120T075959.123456Z~f5000000-0000-4000-8000-000000000001", "total": 117,
 "workspace": "fa000000-0000-4000-8000-000000000002"}
```

- `list`: `documents` (the default, with no `list`), `queue` (the documents waiting on a member: a state of
  `awaiting_answer`, `needs_review` or `ready`, and a coding round) or `recent` (the Overview's five).
- `finished` (release 4): the documents whose latest coding round was written done after the member's previous
  sign-in - the account's successful sign-in at the practice's door before the one of this session, read from the
  sign-in records - newest first, 50 a page, its total on a first page. A document whose latest round is queued,
  running, failed or stopped is not listed. With no sign-in before this session's own, the list is empty.
- `addenda` (an addendum to a signed document, ruling DA-18): the documents to whose dictated note an addendum was signed
  that their codes are made without (`document.addenda`), in the last `since_days` days: the answer's one key more, seven,
  or as many whole days as reach back to the member's newest sign-in at least seven days old. The one with the newest
  addendum first, one page of at most 50 rows, its total always given. So each addendum is told of for seven days from the
  member's first sign-in after it was signed. The Overview asks for it where the practice has signed documents.
- A row's `service_date` is the date a member corrected, where there is one (whatever the ICD-10 setting is since), else
  the document's first; the list is sorted, and its search finds the document, by the date the row shows.
- `state` (release 4; the documents list only): one of the nine states of `counts.states` - only the documents
  whose row shows it, in the same order and with the same cursor; the first page's total is `counts.states` for it -
  or `needs_date` (the lead's D630): only a batch's documents waiting for a person's date, its total theirs.
- `sort` (release 4; the documents list only): `-uploaded` (the default: today's order), `uploaded` (its exact
  reverse), `title`, `-title`, `state`, `-state`, `service_date`, `-service_date`. The title is compared lower-cased,
  in code point order; the state by the label the page shows (Could not finish, Earlier review, Needs your review,
  No codes found, Processing, Questions for you, Ready for approval, Reviewed, Stopped); the service date as the
  row shows it, a document without one last in either direction; documents of an equal key newest first. A sorted
  list's `next` is its own cursor - `<sort>~<YYYYMMDDTHHMMSS.ffffffZ>~<id>`, and for the state sort
  `<sort>~<a digit>~<YYYYMMDDTHHMMSS.ffffffZ>~<id>` - a position only, never a title or a date; send it back with
  the same `sort` (and `state`). A later page by title or date reads its cursor's document again: when it is gone,
  or the cursor is not one this sort wrote, the answer is the unreadable cursor's 400, before anything is counted.
- An unknown, empty or repeated `state` or `sort`, or either given with another list than `documents`, answers
  `400 {"error": "That list is not available."}`, with nothing read or recorded.
- The page's read record names `filters.state` and `filters.sort` as asked (fixed words), and only when asked.
- `documents` and `queue` hold 50 rows a page, `recent` 5. `next` is the cursor of the next page - a UTC time to the
  microsecond and an id, `<YYYYMMDDTHHMMSS.ffffffZ>~<id>`, a position only - or `null` when nothing follows (always
  for `recent` and `addenda`). Ask for the next page with `?before=<next>` (and the same `list`); there is no page size
  to choose.
- `total` is the list's exact number on a first page: the rows themselves when the whole list is on the page, else
  counted. It is `null` for `recent` and for a later page.
- `kind` is `dictated` for a document made from a note signed in Dictation Studio ("Dictated note" on the page, and to
  the search); its own page's `document.kind` stays `paste`, with that name.
- `addendum_signed` (ruling DA-18) is on the row of a document to whose dictated note an addendum was signed that its
  codes are made without, in every list and in the search's answers: when the newest of those was signed as its own
  paper says it, in the time zone that addendum was started in ("14 Jan 2027, 9:30 PM PST"; ruling DA-27), null while no
  time can be told. The document's page and its reports say the time of each in the same way. Every other row is without
  the key. The page shows it outside the row's text, so no search reads it.
- `opens_pdf` (R2-16) is true when the document's first stored file is a PDF of at most 1 MiB, so the page may ask for
  its view at the click. A Word document's converted view is not hinted.
- `workspace` is the id of the practice the page was read in: the caller's active practice at that request (for a
  member active in two practices, the oldest active membership), as the page's read record names it. After the
  member's access changes, a later page or a search may be another practice's: the page keeps its first page's
  `workspace` and never draws a page or a search naming another, but reads the session and the list afresh
  (integrated refutation round 1, exact-0).
- An unknown `list`, a parameter given twice, or a cursor this API did not write (or any cursor on `recent` or
  `addenda`) answers `400 {"error": "That list is not available."}` or `400 {"error": "That part of the list could not be
  read. Open the list again."}`, with nothing read or recorded. Another practice's cursor shows only the caller's own
  documents.
- Each page is recorded before it leaves, naming its documents (above); a later page counts toward the member's limit.

### `POST /api/encounters/search` (any member)

`{"text": "<the words>", "before": "<cursor>"|null}` -> one page of the practice's documents whose row, as the page
draws it, holds the words (release 2, R2-20): the list's answer above (its `workspace` included), with `total`
`null`. The page uses it for a Documents list of more than 200 documents and searches a smaller list itself, with
release 1's rule.

- It is a POST, so the words never sit in an address, a query string or an access log; CSRF is required.
- The row's text is the page's: the title (or "Untitled document"), the kind, the insurance when it is shown, the
  state's label, and the service date as "6 Nov 2026" or "Not entered". The words match it as the page's own search
  does (lower-cased, trimmed), and nothing in them is a wildcard. Where a browser and the database lower-case a letter
  differently (a final sigma, a dotted capital I, 27 capitals new in Unicode 16.0 that PostgreSQL 17 does not
  lower-case: U+1C89, U+A7CB, U+A7CC, U+A7DA, U+A7DC and Garay's U+10D50-U+10D65, and 28 new in Unicode 17.0: U+A7CE,
  U+A7D2, U+A7D4 and Beria Erfe's U+16EA0-U+16EB8), the search finds those documents too: never fewer than the page,
  in a browser of Unicode 17.0 or earlier (a later one: see "Known limits" below).
- Text that is not text, or blank, answers `400 {"error": "Type the words to search for."}`; a text longer than 240
  characters, not counting the combining dot above (U+0307, which the page's lower-casing adds to a dotted capital I),
  or holding a character the database cannot store, an empty page; an unreadable `before` the list's `400`. A `GET`
  answers `405`.
- Every search counts toward the member's limit, and each page is recorded naming the documents found, with the list
  `search` and its cursor - never the words. It needs PostgreSQL 17 or newer.

### `POST /api/encounters` (multipart; owner or reviewer)

Fields: `file` (PDF, DOCX or TXT, at most 15 MiB) or `text` (a paste, at most 400,000 characters) - exactly one;
`title` (left out: the file's name, or `Pasted note` and its moment in the practice's time zone, DA-27);
`service_date` (`YYYY-MM-DD`, optional); `insurance` (optional, `unknown` when left out);
`synthetic_attestation` (`yes`, required); `client_key` (a UUID per upload attempt: a repeat within 24 hours answers
with the encounter the first made). Answers `201 {"id": "..."}`; coding round 1 is queued in the same transaction.

Release 4.6 (R46-F, the owner's D1075): `file` may also be an old Word file (`.doc`), an RTF (`.rtf`) or OpenDocument
text file (`.odt`), or a photo or scan - `.jpg`/`.jpeg`, `.png`, `.heic`/`.heif`, `.tif`/`.tiff` or `.webp` (the
formats `studio/fable/formats.py` names; `document.media_type` is the file's own: `application/msword`,
`application/rtf`, `application/vnd.oasis.opendocument.text`, `image/jpeg`, `image/png`, `image/heic`, `image/heif`,
`image/tiff`, `image/webp`). A file is taken only when its own bytes agree with its suffix - a magic number, and for
`.doc` and `.odt` a structure at a fixed place (an OLE2 file whose root holds a WordDocument stream; a zip whose first
entry is the OpenDocument text type) - else `400` "The file is named <suffix> but is not <a Word document | an RTF
document | an OpenDocument text document | a JPEG picture | a PNG picture | a HEIC or HEIF picture | a TIFF picture |
a WebP picture>."; any other suffix `400` "Upload a PDF, Word (DOCX or DOC), RTF, ODT or TXT file, or a photo or scan
(JPG, PNG, HEIC, TIFF or WebP).". Each is made into a PDF before it is coded, where and as a Word file is (the
converter service; `studio/fable/conversion.py`): the three text formats by LibreOffice, a picture by
`studio/fable/pictures.py` (upright by its EXIF orientation, a TIFF's every page in order, transparency on white, at
most 3,300 pixels on a page's longer side; a page whose file gives two different dots-an-inch figures across and down
- a fax's standard mode, 204 x 98 - in its true shape, its pixels drawn into the page unchanged, so the page check
reads its coarser figure (a known limit, R46D-CP-2: the page check reads a picture's resolution at the size it is drawn
at, its longer side 11 inches, so a standard-mode fax page longer than about 16.8 inches is not warned low-resolution,
where a Letter, A4 or legal page is), and every shape rule below reads that shape; a picture more than three times as
tall as it is
wide (a long screenshot) cut, top to bottom, into pages at least as tall as wide and at most twice as tall, no more of
them than the 200-page limit leaves with the pages before and the fewest a TIFF's later pages need (each TIFF page's
size and colour mode read ahead, before any page is cut, so a page refused for either is refused at its turn, as round 2
refused it: repair rounds 4 and 5, the lead's D1106 and D1110) - of every such cutting, one whose least even
cut is as even as any allows (a cut is as even as the row its page ends with, by the spread of that row's greys: a row
of one grey, as a gap between lines is on a plain light or dark background, spreads none, so wherever some such cutting
ends every page but the last at a row of one grey, every page but the last ends at one), then the fewest pages that
allows, then, where that cut spreads any, the least sum of the cuts' spreads, each cut at the most even row that keeps
all three, nearest its aim on a tie (repair rounds 3 and 4, the lead's D1104 and D1106; a known limit, R46E-CROSS-1: a
row of little ink - a line's ascender tips or descender tails - can be more even than a photo's row, so where a photo
forces the worst up a cut can still run through a line, where keeping every line whole takes a more uneven worst, more
pages or a greater sum) - its rows' spreads read within a budget of 50 million pixels a file (the rows read times
their width), a page past it cut by round 2's rule, none read: the fewest pages, each cut at the most even row of a
window around its aim (repair rounds 5 and 6, the lead's D1110 and D1115: every picture within 50 million pixels keeps
the rule above alone, however narrow, and the lens's scan of 39 tall frames, which round 4 could not make in its time,
is made within it again; known limits: a scan's page past the budget can be cut through a line as round 2 cut it, and a
picture with no row of one grey - a screenshot on a gradient across, or with a rule down its full height - takes longer
than round 2, more the more of its pixels are read, and a few pages more, to keep its lines whole: up to about 2 s
more for a phone screenshot on a gradient at the narrowest widths (R46H-WORDS-1, the lead's D1126), at most 2.4 s
measured, for a picture built to read slowest - a known limit, R46H-COST-3: a very narrow, very tall strip, 177 x
258,500 pixels, takes about 2.9 s where round 2 takes 0.54 s) - so
none is a sliver or wider than it is tall (but a strip under 1.5 rows across, which may take pages of one row: over a
row across wider than tall, under half a row across more than twice as tall as wide), in order and with nothing
dropped, each at the picture's own pixels and mode (a page longer than 3,300 pixels scaled down to it, any other kept
as it is, a two-tone one two-tone: repair round 6, the lead's D1115; a page whose pixels are not square is read by the
page check lower across than down by its pixel's aspect where each is wider than tall, as round 2 drew it; a known
limit, R46H-PIXELS-1: a cut page holds up to twice its width in rows, so on a two-tone picture a cut page can pass 3,300
pixels and be drawn scaled and grey - a rare shape, about a 3% scale); a page of
more than 50 million pixels, more than 200 pages - cut pages counted - one more than three times as wide as it is tall
(a panorama),
or a PDF too large to send (a known limit, R46F-WORDS-1: a cut picture's pages - more, shorter pages than round 2's,
each scaled down less - can pass the limit where round 2's did not, so a dense, wide picture round 2 converted, drawing
such pages smaller, is refused as too large; repair round 6's byte fallback, which made such a file again with round
2's cut, is removed, the lead's D1126) is refused, never decoded past its size; each page's picture
is its pixels alone, with no
comment, text chunk, XMP or EXIF of the upload). The original is stored exactly as uploaded (under a stored
name with no suffix, one release 4.5 reads after a switch-back: R46-SEC-1); the PDF is the
round's view, and its pages are what the page check reads - a picture page as a scan.

**The bulk upload** (`studio/bulk.py`; the page's Upload many view, `bulk.js`): each file of a batch is posted here on
its own, with `batch` (a UUID the page makes for the batch), `workspace` (the practice the batch was started in) and no
`service_date` (refused `400` with one): a PDF only (any other file, or a paste, `400` "Upload many takes PDF files
only. ..."), through every rule above - the role, the attestation, the size, the name and first bytes, the practice
open, the attempt's key, and billing's admission (`409` with `details.billing` while uploads are paused: the page stops
the batch there and names every file not uploaded). It answers `201 {"id"}` as above, but the document is made with no
coding round, in state `reading_date`, with its date-of-service read queued in round 1's place; round 1 is made once
the date is known. While billing is on, the document holds its price from its upload.

The batch is bound to its practice and to the person who started it (the lead's ruling D555; REFUTE-2's P-PERSON):
every file is checked against the member's active membership of the practice it names - read again, with its role,
under that membership's row lock as the file is stored - and stored there or refused, never in the practice active
now: no `workspace`, `400`; no active membership of it (access ended mid-batch), `403`; a role that does not upload
there, `403` - read before anything of the batch is (REFUTE-3's R3-ACCESS-5); a batch already holding a document of
theirs in another practice, `409`; a batch already holding another person's document in that practice, `409 {"error",
"details": {"bulk": "batch_person"}}` - read again under the batch's own lock, so two people's first files of one batch
never both join it (R3-ACCESS-6). Another practice's documents are never read: a batch id used there is another batch.
A closed practice answers a batch file `400 {"error", "details": {"bulk": "closed"}}` (a single upload's answer is
unchanged). A file the batch already holds in that practice (the same bytes: sent again after a sign-in) answers `200
{"id", "already_uploaded": true}` - its document; nothing is made, held, coded or charged again. A file whose bytes the
practice already holds in a document not left out and not one the practice chose not to code (release 4.1's Don't
code it, `not_coded`: each was never coded and is told "upload it again" to code it - REFUTE-12's R12-MERGE-2) - an
earlier batch's, or a single upload's - answers `409 {"error",
"details": {"bulk": "uploaded_earlier", "document": <its id>}}`: nothing is made, held, read, coded or charged
(REFUTE-3's MONEY-1), unless the file is sent with `again=yes` - the person chose to upload it again anyway. Batch files have their own limits in place of the member's upload
limit, which single uploads keep (30 in 10 minutes, D8) - the owner's D636 (2026-12-04, superseding the default told under
D555): at most `BULK_FILES_PER_BATCH` files a batch - 20; the owner plans to raise it to 50 once bulk upload has run
cleanly in real use, by that one setting - (the next `409 {"error", "details": {"bulk": "batch_full"}}`), no file of a
batch the person stopped (its Stop recorded for the
batch itself - an audit row `bulk.batch_stopped` naming it, in each practice where the person may upload, whether or not
a file of it is stored yet, `bulk.record_stop`; read under the batch's lock: `409 {"error", "details": {"bulk":
"batch_stopped"}}`, the uploading page stopping on it - D621's ninth principle, D626 (C); REFUTE-6's R6-MONEY-1: a Stop
from another tab stopped only the files stored so far; REFUTE-7's R7-READS-1: a Stop before the first file was stored
recorded nothing), and one batch at a time a person until it finishes - any file of a batch (REFUTE-10's R10S-2), while
another batch of theirs in any practice still has its own work running - a file being read (its date stage queued or
running) or coded (its first round queued or running) - answers `409 {"error": <its sentence, naming that batch by its
start in its practice's time zone, its practice and its files>, "details": {"bulk": "batch_running", "batch", "since",
"workspace", "practice", "total"}}`, read under the person's account lock (two tabs' files of two batches at once:
one is taken - REFUTE-2's
K1) after the batch's own answers: a repeat of an attempt already stored, and a file the batch already holds, answer
their document, never refused (REFUTE-11's R11S-4). A file waiting for a person's date (held for a paused reading or
not), stopped, left out, coded or failed does not count, nor does what a person asked of one document since - its
date or its reads again from its "Needs your date" card, a later round (a colleague's answers, a corrected date), a
Resume: that document's own work, never its batch's, which no batch Stop reaches either (the lead's D652 (2);
REFUTE-11's R11-PAGE-1, R11S-1, R11S-3: a card's Code it, a colleague's answers or a date's correction made a finished
batch run again, the batch being uploaded refused file by file, and its batch Stop cancelled the colleague's round) -
and a batch Stop that leaves nothing running frees the person at once. Single uploads and other members' batches are
not held by it.

### `GET /api/bulk[?batch=<uuid>[&workspace=<uuid>]]` (any member)

With `batch`, that batch's documents in every state, oldest first, at most the files a batch takes (the page's progress; with
`workspace`, the practice the batch was started in - the member's active membership of it, any role, else `403` -
whichever practice is the session's now: REFUTE-3's R3-ACCESS-3). Without, no document at all (the lead's D630: a
document waiting for a person's date is given it on its own page, and the documents list shows just those with
`state=needs_date`). `{"documents": [row], "needs_date": n, "limit": <the files a batch takes: BULK_FILES_PER_BATCH,
20>, "batch": <uuid or null>, "going": [...], "running": {...} | null, "workspace": <the practice's id>}`: without
`batch`, `needs_date` counts every document waiting for a person's date in the practice; with `batch`, that batch's.
Without `workspace` (every read, of one batch or none), `running` names the member's own batch whose own work is still
read or coded (its date reads and first rounds - what a person asked of one document since is that document's own: the
lead's D652 (2)), in any practice (the owner's D636: the page takes no files while it does), and `going` the same batch
when it is in a
practice where they are an active owner or reviewer, the session's or another (REFUTE-6's R6-MONEY-2) - one at most:
`{batch, since, files, reading, coding, held, total, workspace, practice}`, `since` the batch's first file to the
second, `files` its files a Stop still reaches by what they do, `total` every file of it, never a file's title
(REFUTE-8's R8-MONEY-1) - so a page that holds no batch of its own (a reload, another tab, a sign-in, a session moved to
another practice) offers its Stop from the server (D612's fourth principle; REFUTE-5's R5-MONEY-1); a batch's own read
in its practice gives `[]` and `null`. A row is the list's row (`id`, `title`, `state`, `state_label`, `service_date`,
`service_date_corrected` - the date corrected on the document, the one coding uses, PAGE-11 -, `insurance`,
`created_at`), `mine` (the member's own upload) and `date`: `{source: agreed | referee | person | null, quote, page,
reads, reason, again, found: [{date, quote, read, event, this_encounter}], suggested: {date, quote, page, read, why} |
null}` - a `page` beyond 2^53 - 1, more than a browser's number holds exactly, is served `null`, so a card's `seen`
comes back as it went (REFUTE-11's R11-CARD-3: every press of such a card was refused `changed`). The
date is decided by three reads, each Fable through the coder's own request (the owner's D566, D567, D568): read
`a` (the note's text, its quote checked to be the document's own words), read `b` (the PDF as a person sees it
printed) and, only when they do not settle it, the referee `c`. It settles with no person when `a` and `b` give the
same plausible date `b` names this encounter's (`agreed`, `reads` `["a", "b"]`), or when the referee is sure of a
plausible date one of them gave (`referee`, `reads` naming it and the reads it sided with); `quote` is the words that
state it. Else a person gives it. While it waits: why (`reason`: `unsure`, `no_date`, `old` - every date the reads
gave older than two years before the upload, so no referee was asked -, or why a read was not made or the date did
not start: `stopped`, `hold`, `busy`, `ceiling`, `unavailable`, `unknown`, `failed`, `declined`, `too_long`,
`document`, `storage`, `not_run`, `sent_before`, `billing`, `not_started`), whether its reads can be made again
(`again`: a read not made or not answered - `busy`, `unavailable`, `failed`, `declined`, `not_run`, `stopped`,
`unknown`, `sent_before`, and a read not made for one of these beside the reason it waits for - REFUTE-5's R5-READS-3;
`hold` is read again by itself once no hold stands, in its turn - one batch of its uploader's at a time, the newest
first, never while another batch of theirs runs nor while a newer batch of theirs may still be sent: one not stopped,
not full, not of a closed practice or one where they no longer upload, a file of which was sent within the last 15
minutes - stored, or refused on its own: one the practice already holds (its "Upload these again anyway" still to
choose), one not a PDF; every file of a batch sent is noted as it comes, an audit row `bulk.file_sent` naming the batch
(REFUTE-13's R13S-1: a batch nothing of which was stored was not seen) - (`SESSION_IDLE_MEMBER_SECONDS`, a member's
idle limit - longer than any wait the page tells its person); so an
upload paused part-way goes on when its person goes on, and one left longer holds it no longer, a file of it sent
after that being refused while the older batch is read (REFUTE-12's R12S-1) - the rule read for every file, under
their account lock (REFUTE-11's R11S-1, REFUTE-10's R10S-3, REFUTE-12's R12S-2; a file whose reads a person asked
for from its card is read again in its turn); a tick serves the held files the oldest first in turns - the practice
least recently served, then within it the uploader - takes a bounded number of looks and ends at a hold standing
again, so a practice's oldest held file never waits behind another practice's volume and every practice with held files
has its turn within ceil(P / 4) ticks of P such practices (REFUTE-15's R15S-1, REFUTE-16's R16S-2); no look reads an
uploader's history - which of their batches run is read from the work queued, and the rule of a batch that may still
be sent only once they sent a file within those 15 minutes (REFUTE-16's R16S-1) - unless the document was stopped: it then waits
`stopped` - R5-READS-4), whether a read of it sent with no
outcome known waits for an operator's reconcile, never sent again before it (`checking`: REFUTE-4's DATE4-2), how many
times a person left it out or brought it back (`turns`, 0 for none: each act a new drawing, so a card or a left-out page
drawn before either is refused `changed` - the lead's D820 (3)), a left-out file's live copy (`copy`: the id of the
live document of the same bytes while its open practice holds one - its page links that document, "Open that
document", instead of a Bring it back refused `duplicate`; null for every other document and in a closed practice; a
left-out page drawn before the copy stood, or since it went, is refused `changed` - the lead's D836 (C),
R19-PAGEMERGE-2), the
referee's pick (or the date both reads gave, both their guards
passed, `b` not naming it another event's) to pick with one click (`suggested`, with its words and `why`: the card's first
date to pick, never filled in for the person - the lead's D799), and the
reads' own dates with their words (`found`: `read` `a`, `b`, or `ab` for a date both gave; `event` and
`this_encounter`, what `b` said of its date's event); a held document of a closed practice waits `closed` (REFUTE-8's
R8-READS-4). A batch id that is not one UUID, or a `workspace` without one, answers `400`. Recorded as `member.list`
naming the documents shown (none without `batch`), filters `{"list": "bulk"}` (and `batch`). A document's own page
(`GET /api/encounters/<id>`) carries the same `date` as `date_read` for a batch's document, and for a single upload's
whose specialty check read the date nobody typed (`source` `agreed`; `null` while a review of it runs, unless its date
was corrected, and for any other document): a batch's document's
"Needs your date" card (D630) gives a waiting one its date through `POST /api/bulk/dates`, one document at a time. A document left reading with no read queued or running (a
Stop, an expired queue) is first moved to `needs_date`.

### `POST /api/bulk/dates` (owner or reviewer, a person)

An automated account's dates, Leave out, Read again and Bring it back are refused `403` (REFUTE-2's A1: these are the
dates the reads could not settle); its Stops are taken as any client's (REFUTE-6's R6-READS-4).
`{"id", "bring_back": true, "press", "seen"}` - the lead's D820 Q2, its `press` and `seen` required (`400` without either,
or with another key): a left-out document of an open practice brought back - waiting for its date again, its card
reopened empty, the readings' dates offered again, never filled - `{"outcome": "brought_back"}`, its row
`encounter.brought_back` (the press's numbers and `since_left_out_ms`, never a date nor the words; never judged as a
date's send). A file that was held for a paused reading is brought back stopped (its reason `stopped`, as its Stop leaves
it), so nothing reads, settles or codes it by itself. It restores billing's hold (billing holds a document whose latest
`encounter.left_out` / `encounter.brought_back` row is a bring-back - latest in the order the rows were written in, never
by their stamps: each row carries its `turn`, its place among the document's rows of the two, and they alternate, so
billing counts them - the lead's D827 (C)): with too little available it is refused with `billing` and billing's own
reason in words naming the bring-back, its promise true at the file's stored price, which billing judges it at (the
lead's D836 (C), R19-MONEY-1: uploads start again at today's price): short of funds for that price, whatever the
practice's figures say, "It was not brought back: the prepaid balance has less available than the price it was
uploaded at. It can be brought back once that much is available." - in a practice now on the monthly bill, which has no
prepaid balance and is shown no available figure, "It was not brought back: the price it was uploaded at cannot be held
now. It can be brought back once CPT Studio records a payment that allows it." (the lead's D840 (C), R20-PAGEMERGE-1);
a monthly bill overdue, "It was not brought back: a
monthly bill is unpaid past its due date. It can be brought back once CPT Studio records its payment." (for a file
uploaded on a prepaid balance: "... once the bill is paid and this file's price is available."), nothing changed. Refused, nothing changed, each told before billing reads the funds (no payment changes them - D827 (E),
R18-MONEY-1): `{"outcome": "refused", "reason": "not_left_out", "error"}` for a document left out no more (its own
words, never `not_waiting`); in a closed practice, the closed practice's own sentence (no `reason`, as Read again's);
`changed` for a left-out page drawn before a later act; `{"outcome": "refused", "reason": "duplicate", "document",
"error"}` while a live document of the same bytes exists (one live document a file: `document` its id, which the page
links; its words true whatever that document's state, naming no title).
`{"items": [{"id", "service_date": "YYYY-MM-DD"} | {"id", "leave_out": true} | {"id", "read_again": true} | {"id",
"stop": true} | {"batch", "stop": true}]}` (1 to `BULK_FILES_PER_BATCH` - 20 -, each id and batch once; a date, a Leave
out or a Read again may add `"seen"`: the document's `date_read` as its card was drawn from it - and a date `"chosen"`,
how its card chose it: `typed`, `own` (the person's own typed date picked again), `suggested` or `reading` (a chip of
the read it was drawn from - one that read does not offer is refused `changed`), recorded with the date beside the
person and the version of the read (the lead's D809 (3)) - and `"press"`, the record of the press of Code it that sent
it (the lead's D813 (4)): `drawn`, the drawing of the card it was sent from, and `entered`, the drawing the date entered
its box in (a drawing: one drawing of the card into the document page, which the page numbers from 1 in each page load),
`since_redraw_ms` (since the page last drew the card anew where it was shown - a page-made redraw; null: a route drew
it) and `since_fill_ms` (since a chip filled the box on that drawing; null: none did - the lead's D817 (C)), `event` (the
input heard before that click and used up by it, whatever it pressed: `pointerup`, `keydown` - Enter -, `keyup` - Space -
or `click` with neither - an assistive technology's or a script's: an activation whose mousedown carried detail 0, or
whose focus moved to the button before its pointerdown with no mousedown heard, is `click` with no pointer whatever
pointer events it fired, the lead's D827 (B)), `pointer` (`mouse`,
`touch`, `pen` or empty), `repeat` (the key's repeat flag) and `text` (Code it's own words, at most 120 characters): a
record of another shape is refused `400`. A Leave out and a Read again may carry the same `"press"` - the record of the
press of Don't code it or Read again, `text` that button's own words - held to the same shape (`400` on another) and
recorded on their own rows (`encounter.left_out`, `bulk.date_read_again`: its numbers and fixed words, never a date nor
the words), never judged (the lead's D817 (G): the quiet time's evidence sees every act of the card); a Stop carries
none. A date sent without `chosen` or `press`, one whose `text` does not name it
as the card does ("Code it for Nov 14, 2026"), or one whose `entered` is not its `drawn` is refused `{"outcome":
"refused", "reason": "unchecked", "error"}` - its error a sentence of each cause's own (`record`, `text`, `draw`), each
beginning "Nothing was done", none saying what the card showed (the lead's D820 Q1 (4)) - nothing settled, the refusal
recorded (`bulk.date_send_refused`: why, the
record's numbers and words, never the date nor the text) and counted on the operator console (Activity, "Date sends
refused"); a date taken is recorded with its record beside how it was chosen. `seen` is compared with the
document's own under its row lock, the act is refused `{"outcome": "refused", "reason": "changed", "error"}` when they
differ: a read's end, a Stop, a hold or a closed practice since - the lead's D643, refused truthfully on the next press;
my own attack on repair 10, R10A-2); an act on a document that waits for no date any more - its reading resumed, its
date given or it left out elsewhere - is refused `{"outcome": "refused", "reason": "not_waiting", "error"}`, so the
card's page reads the document again and draws it as it stands, its reading and that reading's Stop with it
(REFUTE-13's R13-CARD-3) -> `200 {"results": [{"id", "outcome":
"started" | "left_out" | "reading" | "stopped" | "stopping" | "brought_back" | "refused", "reason"?, "error"?, "note"?,
"billing"?, "document"?} |
{"batch", "outcome": "refused", "reason": "nothing_to_stop" | "own_work" | "batch_access" | "batch_person", "error"}],
"workspace"}` - a batch's
Stop that reached no file is recorded all the same, so its sentence says the batch takes no more files (REFUTE-7's
R7-READS-3), and one whose files are where the person is no longer a member says only that it could not be stopped from
here (R7-READS-4); a file of it where the person's role no longer stops it is refused naming that practice (R7-MONEY-4). A
person who reviews in no practice of theirs is refused `403`; else each item is judged in its own
document's practice (REFUTE-5's R5-ACCESS-1). Each item is judged on its own, the person's membership
read again for it under its row lock (an owner's change mid-confirm stops the items after it: REFUTE-3's R3-ACCESS-2):
a date (a real day, not later than tomorrow UTC, not before 2000) settles a document waiting in `needs_date` and
starts its round 1 (inside billing's restart guard: a billing refusal names its code); Leave out ends it as `left_out` -
not coded unless a person brings it back (`bring_back`, above), its billing hold ended until then; Read again has a
document whose reads were not made or not answered read again
(`reading`: a fresh read, a read refused before sent again at the person's request, one of unknown outcome never before
an operator's reconcile - the others made around it, and after the reconcile it too; refused in a closed practice in
the closed practice's own sentence once the reviewer's access, the document still waiting and the card's `seen` have
been checked (`access`, `not_waiting` and `changed` answer first - a card drawn before the close no longer matches, so
its press is answered `changed` and the page then draws the closed practice's words), before `not_again` and a standing
hold - never "enter it", refused there too (my own attack on repair 19; the order the code checks: REFUTE-20's R20S-3);
refused while a hold stands - a
held document is read again by itself once it is released, the reads the hold refused sent again by that release, and
any other only at the person's Read again, said so (REFUTE-6's R6-READS-1, R6-MONEY-3):
REFUTE-3's R3-DATE-2 and Q3-T1, REFUTE-4's DATE4-1 and DATE4-2); Stop is the one Stop of every door - this one, the
batch's `{batch, stop}` (the person's own batch alone - REFUTE-6's R6-ACCESS-1 - its Stop recorded so its later files
are refused at intake; one result a file of the batch a Stop still reaches - its batch's own work, never what a person
asked of one file since, which that file's own Stop reaches (the lead's D652 (2)); a batch with none, one result for the
batch, `{"batch", "outcome": "refused", "reason", "error"}`: "Nothing of this batch was being read or coded, and it
takes no more files." (`nothing_to_stop`), or - its files read or coded at a person's request on their own pages, a
card's act, a colleague's round, a Resume, or held for a paused reading once a person took it over from its card (read
again by itself once reading resumes: REFUTE-13's R13S-2) - "Nothing of this batch was stopped, and it takes no more
files. 2 of its files are still being read or coded, at a person's request on their own pages: stop each there."
(`own_work`, REFUTE-12's R12S-3: the first sentence was said of them; where the person's role in their practice no
longer stops them, "...; your role in <practice> no longer lets you stop them." - REFUTE-13's R13S-3: "stop each
there" was refused there), a held one said held - "One of its files is held for a paused reading, at a person's
request on its own page: choose Don't code it there to end it." (its role's: "...; your role in <practice> no longer
lets you end it.") - its page drawing no Stop beside its card (REFUTE-14's R14-PAGE-4); to an automated account, whose
page draws no card - a person gives these dates - but the file's own Stop, "...: stop it there." (REFUTE-15's R15S-2:
it was told to choose Don't code it, refused to it), or - its files running in a
practice where the person is no longer a member, the batch's own work or a person's request on a file's own page alike
(REFUTE-14's R14S-2) - that sentence (`batch_access`); beside the files it stopped, a result for the batch naming how many
it did not reach (`own_work`, "One more of its files is ..."; R12-PAGE-2); my own attack on repair 5, R5A-4: it
answered nothing, and the page said nothing of the Stop pressed) and the document's own
`POST /api/encounters/<id>/stop` - each decided under the document's row lock, so a hold's release or a read's end
landing at that moment is met as it is (`bulk.stop_document`: D612's third principle; REFUTE-5's R5-READS-2 and
R5-MONEY-2): it stops whatever still runs for the file, or would by itself (`stopped`): its date read (it waits for the
person, Q3-S1), its coding review queued (studio.jobs' own Stop: its round reads stopped, a Resume continues it -
REFUTE-4's R4-QUEUE-2), or its date held for a paused reading (it waits for the person and the release does not read it
- R4-MONEY-1); a coding step already sending finishes and nothing after it starts (`stopping`, with that sentence as
`note` - R5-READS-1); a file with nothing to stop is refused with what it is (waiting for its date: Leave out ends it;
else "Nothing is running to stop.").
Each document is acted on in its own practice, as every other act on a document is, while the person is an active
owner or reviewer there (REFUTE-4's R4-ACCESS-1); a document of no practice of the person's, or one not in the state
the act needs, is refused by itself. A body of any other shape answers `400`
before anything is read.

### `GET /api/encounters/<id>`

```text
{id, title, created_at, updated_at, state, state_label,
 permissions: {can_review},
 document: {name, media_type, size, kind, original_url, view_url, view_media_type, converted, view_conversion,
            page_check: {state, pages | null, text | null, warnings: [{kind, pages[], text}]} | null,
            addenda: [{id, signed | null}] (or absent), addenda_coded: [{id, signed | null}] (or absent),
            can_code_addenda: true (or absent), own_note (or absent)},
 context: {service_date, insurance},
 progress: {phase, busy, started_at, finished_at, server_time, message, can_stop, can_resume, can_retry,
            error: {text} | null},
 round: {number, trigger, finished_at, automatic, found_used, icd10, date_correction} | null,
 codes: [{line, code, units | null, modifiers[] | null, status, status_label, reason,
          second_check: {agrees: true|false|null, reason},
          question | null, quotes: [{text, page}],
          decision: {id, action, by, at, note} | null, allowed_actions[],
          diagnoses: [{letter | null, line, code | null}], second_check_diagnoses: [...] | null,
          reference: {text} | null, page_note: {kinds[], pages[], text, reads[] | null, places[] (or absent)} | null,
          anesthesia: {kind, role, add_on_to | null, date | null, segments: [{start, stop}], minutes | null,
                       physical_status | null, mode, procedure: {quote, page | null} | null} | null,
          second_check_anesthesia: {...} | null, base_units | null}],
 diagnoses: [{line, letter | null, code, title | null, status, status_label, reason,
              second_check: {agrees, reason}, question | null, quotes: [{text, page}],
              reference: {state, text, checked_on_read}, decision | null, allowed_actions[],
              page_note: {kinds[], pages[], text, reads[] | null, places[] (or absent)} | null}],
 questions: [{id, text, codes[], lines[],
              found: {id, state, reading | null, quotes: [{text, page}], options: [{text, page, choice}]} | null}],
 answers: [{question, answer, by, at, kind, id, quotes: [{text, page}], reading | null, withdrawn | null, can_change}],
 notes: [string],
 readiness: {draft, approved, blockers[]},
 reports: [{id, kind, fmt, filename, generated_at, download_url, current}],
 activity: [{at, text}],
 service_date_corrected: {date, by, at | null} | null,
 can_correct_date}
```

The anesthesia build's S6 (ruling R1 on the owner's D960, `docs/foundation/rulings/2026-12-17-cpt-studio-anesthesia.md`;
the client build of 2026-12-19). Three keys are on every code row, null where they do not apply - every line of
a round that is no anesthesia round, whatever its stored row carries (the lead's D1152: a round is an anesthesia round
by its own mark, the `anesthesia@1` mode its context keeps, never by anything its rows hold):
- `anesthesia`: the line's anesthesia details as the coding review wrote them and CPT Studio read them (a block that did
  not read is null, and the line's reason says so): `kind` (`time` - paid by anesthesia time -, `no_time`, `qualifying`
  or `separate`), `role` (the clinician the line is for, as the record names them: `anesthesiologist`, `crna`,
  `anesthesiologist_assistant` or `not_documented` - a role, never who directed whom, which only the office answers),
  `add_on_to` (the line it is an add-on to, `L<n>`), `date`, `segments` (each `{start, stop}`, `HH:MM`), `minutes` (a
  time line's minutes: its `units` are null, and the page shows its minutes where units are not given; no time unit is
  ever computed or shown), `physical_status` (as written), `mode` (`general`, `spinal`, `epidural`, `peripheral_block`,
  `mac`, `other` or `not_documented`) and `procedure` (the words the code was chosen from, `{quote, page}`).
- `second_check_anesthesia`: the second check's details for an `L` line where any of them but the procedure's words
  differ from the line's, else null (null for an `M` line, which is the second check's own).
- `base_units`: CMS's anesthesia base units of the line's code (CMS's file, `2022 BASE UNIT`) - only in an anesthesia
  round of a Medicare claim that kept CMS's file when it was made, and never a 0 (the unlisted code's, which has no
  national base unit); a Medicare fact, never a line's units.
In an anesthesia round alone (D1152), a code row's `reason` opens with CPT Studio's own where it gave one - why the line
went to a person or waits (its anesthesia details missing or not adding up, the second check stating other details, the
direction facts never asked, a question of the last review about it or the direction facts left unanswered, part of a
reply's final answer missing) - then the coding review's (S2's R3-CLIN-5), as a
diagnosis's does; a line held while every review agreed keeps that sentence in its `second_check`, as before. An
anesthesia round's reports print the same: the PDF a line's details, CMS's base units and the second check's details
under it, and says `cpt-studio-customer-export@5` when it prints any of them or a CPT Studio reason on a code line (its
state marks that content, so a PDF release 4.6 or 4.7 made of an anesthesia round after a switch-back is made again on
its next request, never answered as current); its
approved Excel file (`xlsx-writer@5`) holds them in columns O to R (the details, the minutes, the base units, the second
check's details), each rebuilt from its cells and compared with the PDF's line, or the file is refused. The record
bundle and the practice export carry the three keys on an anesthesia round's code rows (codes.csv keeps release 2's
columns), and the bundle's size cap sets them aside. Every other round - each of the six categories before anesthesia,
and a round of an anesthesia practice coded without the mark - is served as release 4.6 (main `2a9ff087`) served it,
byte for byte but for the times of its reports, which are DA-27's (`tests/test_live_category_parity.py`,
`tests/frontend/main_parity.test.cjs`): its code rows' `reason` the
coding review's as written, its page, its reports `@3` or `@4` with no anesthesia line, its Excel file `xlsx-writer@4`'s
(columns A to N), its record bundle and practice export without the three keys - so record.json's document is the
app's payload but for the three null keys on its code rows. Only the API's code rows differ from release 4.6's, by those
three keys, null, which the contract lists on every code row.

Release 4.5 (the page warnings; the owner's D956 row 2 and D967; `studio/pagecheck.py`). A picture-only page reads
right to the coding service, but a quote from it carries no citation, so nothing on it is matched to the file word for
word. The worker checks the pages of the PDF each round sends (computed by code, never by a model, and never changing
what is sent), and every sentence below is the server's - the page and the PDF report print it as given. Release 4.6
(R46-6) words them plainly: "a scan or photo of a page" for a picture page, "its words are an image" for drawn text,
"matched to the file" said only of what the API cited (here, a hidden text layer) or could not cite; every action and
every key as before:
- `document.page_check` is that check for the round shown (the latest, while it codes too: it appears seconds after the
  upload), or null when there is none - a paste, a text file, a round not yet at its check, or a round coded by release
  4.4. Else `state` is `checked`, `partly_checked` (some pages unread, or past the first 200: `text` names them, "Pages
  201–260 could not be looked at for scans or hidden text.") or `not_checked` (`text` says why: "CPT Studio could not
  look at these pages for scans or hidden text (the file took too long to read). Compare the quotes with the document
  before approving."; a check another release made reads so too: "...(another version looked at them, by other
  rules)..."); `pages` is how many
  pages the file has (null when not known); `warnings` - possibly empty - each name a `kind` and its `pages`, with its
  sentence: `picture` ("Page 2 is a scan or photo of a page, so its words cannot be searched. Quotes from it cannot be
  matched to the file word for word: compare them with the page before approving." - a picture of a page covering most
  of it, inside margins too, and on a page
  with no text but a stamp a quarter of it; under 200 characters of text outside its header and footer bands - those
  sure words only where its text layer holds no character at all, and where it holds some, hidden or shown, "Page 2 is
  a scan or photo of a page. Some of its words may be searchable, but quotes from it may not be matched to the file
  word for word: compare them with the page before approving." (release 4.6's repair round 2, R46C-4) - and where
  more than a stamp shows in its body, "Page 2 may be a scan or photo of a page. Quotes from it may not be matched to
  the file word for word...", as a scan with a typed signature line and a typed page's last lines on a letterhead
  picture alike read), `drawn_text` (words drawn as shapes: "Page 3 looks like typed text, but its words are an image
  that cannot be searched..."), `hidden_text` (text the page does not show - a scanner's text layer behind a picture,
  or text hidden another way - at least as much as its body shows: "A quote matched on it was matched to that hidden
  text, not to what the page shows...", what a citation on the page would mean, never that one was made (release 4.6,
  R46-LENS-1); where the page shows some text too, it "may have been"), `low_resolution` (a low-resolution image, under
  150 dpi at its placed size: check numbers and codes - only what is measured), `sideways` (the
  page as shown is turned sideways or upside down: its text runs at a right angle; a picture page flagged only for being
  wider than it is tall says so as a possibility, "Page 2 is wider than it is tall: if it is turned sideways, check
  codes from it against the page." (R46-LENS-6); a page's rotation flag alone never warns, nor does a stamp up its
  margin), `form_fields` (fill-in boxes:
  words typed into them may not be matched to the file) and `xfa` (the document is a fill-in PDF form of a kind the page
  cannot fully show, an XFA form; `pages` []). Pages are grouped ("Pages 2, 5 and 7–9 are scans or photos of
  pages..."). Where the check cannot tell, it warns: a picture under a clip it does not follow shape for shape counts
  over the clip's whole box. A null `page_check` on a coded PDF or Word document is a round coded before page checks:
  the document page says "This document was coded before CPT Studio looked at pages for scans and hidden text...".
  The document's viewer reads this same check: where a quote's page has no text it can search, its note says the
  page's words are an image, or that it is a scan or photo of a page, only where a warning here names that page.
- The page rules are heuristics, and these known gaps read "checked, no warnings" (the lead's D988): a scan covering
  0.25 to 0.55 of a page beside 20 or more typed characters in its body; a scan split into bands; a full-page scan
  beside a typed index block of 200 or more characters; a scan inside an annotation's appearance or a tiling pattern.
  The per-line rule below covers them for a line with no citation at all: a scan with no text layer carries no
  citation, so a line quoted only from such a page is noted all the same. A line with one citation never takes that
  note, whatever its pages. (Since release 5.1 a citation on a page the check calls a picture or drawn text is no
  line's: below.)
- UNCOVERED, a known limit no rule of this release notes (the lead's D995): the coding service cites a page's hidden
  text layer (a scanner's text behind its picture) as it cites the words a page shows, and a cited line is noted only
  where every citation page is `hidden_text`. A layer that rule misses - under 50 hidden characters, or fewer than the
  page's body shows (under half of its text outside the header and footer bands) - leaves a line whose quote was cited
  from it, words the page may not show, with `page_note` null; where the picture rules miss that page too (a
  full-page scan beside a typed index block, an inset scan on a typed page), it takes no warning either, and the
  `page_check` of a document of such pages reads checked with no warnings. The check keeps no facts of a read page it
  did not flag, so covering it needs a new page check, a later release's.
- `codes[].page_note` and `diagnoses[].page_note`: null, or `{kinds, pages, text}` for a line whose quotes may not
  have been matched to the file word for word. The per-line rule (the lead's D988), one precise rule that reads no page: a line
  whose quotes include none the API located - no citation at all, the coding review's own quotes only - is always
  noted, whatever `page_check` says and with none (a paste, a text file, a round coded by release 4.4, a check that
  did not run): "The quotes for this code were not matched to the file word for word. Compare them with the document
  before approving." ("this diagnosis" on a diagnosis), `kinds` [] and
  `pages` [] - the note names no page. It says what is known and no more (the lead's D995): the coding service attached
  no citation to the line - nothing searches the file for its quotes, which a paste or a typed page may hold word for
  word - and their pages are the coding review's own, so it sends the member to the document. Where a check found
  more, the one note says both, "matched to the file word for word" once: an uncited line whose every quote page is a
  page of the file that is a picture, drawn text, hidden text or form fields ("The quotes for this code come from page
  2, a scan or photo of a page, and were not matched to the file word for word. Compare them with the page
  before approving."; "pages 1–3, whose words are an image," for drawn text; "page 2, which may be a scan or photo of
  a page," for a page that may be one), its `kinds` and those `pages`; an uncited quote that names no page of the file
  while the file has pages with no text ("Not every quote for this code names a page of this file, and the quotes were
  not matched to the file word for word; page 2, a scan or photo of a page, may be where they come from. Compare them
  with that page before approving."), those pages. A
  line with at least one citation never takes the per-line note - only a cited line whose every citation page has
  hidden text is noted ("The quotes for this code were matched to hidden text on page 3, not to what the page
  shows..."; "may have been matched" where a page shows text too). A line with no quote has no note. `low_resolution`
  and `sideways` never make a note on their own. One note per line: its quotes share it. A round coded by release 4.4
  keeps `page_check` null and every cited line's note null; its uncited lines take the per-line note. The PDF report
  prints no line's note sentence: a noted line's quotes carry their pages' short words after their locators ("not
  matched: scan or photo of a page"; "matched to hidden text" of a citation), and the per-line note alone (`kinds` [])
  prints nothing - the report already labels every uncited quote "Quoted by the coding review, not matched to the file
  word for word" (the lead's D991; release 4.6's words; the report's section on the check is "Pages to check"). So the
  note never lists a report release 4.4 made of a round it coded as earlier, nor makes it again or counts it toward a
  limit. Those labels are release 4.6's words, though: a PDF stored before release 4.6 with an uncited quote printed
  it as "The coding review's quotation, not checked against the document", so it is listed earlier and made again on
  its next request, once (the clinical lens's R46-LENS-7: below); one whose every quote was cited is not.

Release 4.7 (the owner's D1071; the quote check, `studio/quotecheck.py`). The page facts and warnings above stay computed
by code, never by a model; what is added is a separate, named result - a second reading of the page image, by a Claude model,
never called a match with the file. A code or diagnosis line a person can decide now (ready or needs_review) whose
quotes come only from pages with no text layer - uncited, the page check ran, every quote names a page of the file and
every such page is a picture or drawn text (`pagecheck.reads_again`, the one rule the coding stage and every surface
read) - is read again once per coding round, its quotes and their pages sent with the whole document and citations
off (nothing else: no code, line, status, reason, practice, member, date or insurance):
- `page_note` adds `reads` on every note that is not null: null, or - for a line that reading covered - one word per
  quote of `quotes`, in their order: `as_written` or `other_words` (both read on the page), `not_on_page`, `unreadable`,
  or `not_read` (no reading was made of it). The note's `text` then says what it found: every quote on its page
  ("Checked by a second reading of the page image: the quotes for this code are on pages 1–3, one of them in other
  words. This is a reading of the image, not a match to the file."), a quote that was not ("A second reading of the
  page image did not find the quote for this code on page 2."; "could not read"; "could not be made"; for several,
  "confirmed 1 of the 3 quotes for this code; the words beside each quote say which"), or no reading made ("CPT Studio
  could not make its second reading of the page image this time, so the quotes for this code are not checked."), then
  "This code waits for your review: compare the quotes with pages 1–3 before approving." where the reading held the
  line, else "Compare the quotes with ... before approving.";
- a ready line whose quotes were not every one read on its page - a reading refused, failed, unknown or not made
  included - is shown `needs_review` (held toward a person; nothing else of it changes: code, units, modifiers, quotes,
  reason); the page prints each quote's reading after it ("Second reading of the page image: on the page"), the
  viewer under its note, and the PDF report after the quote's locator ("second reading of the page image: not on the
  page") - so a report made before a reading, or with another, is made again;
- with the switch off (`QUOTE_CHECK`, the settings' default), and for every line the reading did not cover, `reads` is
  null and the note is the one above.
- a line one of whose quotes the vendor-name filter rewrote (a word it takes for a vendor's or a model's name is
  shown as "the system") shows no reading either - `reads` null and the note above, whatever the reading found, its
  status as stored - for the reading read the stored words, never the shown ones; nor does the PDF report print a
  reading's words after a quote the filter rewrote as it is printed (the lead's D1095, R47B-CLIN-1). Since release
  4.7's repair (DQLE-2, the lead's D1154) the filter reads a name as a reader sees it - a name a zero-width or other
  invisible character splits is shown "the system" in the API too, as the PDF report always printed it, and its line
  shows no reading. Since the owner's rule of 2026-12-19 a quote that is the document's own text, verbatim - word
  for word inside a passage the API cited from the document in the same round, on its page - is never rewritten: the
  page, the API, record.json and the PDF report show it as stored, so its line keeps its reading (ARCHITECTURE.md
  5.10). `quotes` keeps its shape: `{text, page}`.

Release 5.1 (quotes and marks on scanned pages). What a scan's file holds beside its picture - a fax line at its edge -
is not the document's words for a line, though the coding service can cite nothing else there: a passage it cited on a
page this round's page check calls a picture or drawn text, with fewer than 20 typed characters outside its edges, is in
no line's `quotes` (R51-1; a typed page over a letterhead picture keeps its passages, and a page of photos captioned in a
word or two does not, a known limit). A line with no other
citation is then an uncited one everywhere above: it shows the coding review's own quotes, takes their note, and is
read again. A line also cited on another page keeps that citation alone and stays cited (a known limit). A PDF stored
before that printed such a passage is listed earlier and made again on its next request, once.
- `page_note` may add `places`, beside a list of `reads` only and only where the second reading found at least one of
  the line's quotes: one entry per quote, in their order - null (always, beside an answer that did not find it), or
  `[left, top, right, bottom]`, the box where that
  reading found the quote on its page, in whole numbers from 0 to 1000: thousandths of the page's width and height from
  the top left corner of the page as it is shown. It is that reading's place, never a match with the file, and it
  decides nothing: `reads`, `text`, the statuses and the reports are the same with or without it (R51-2, R51-3).
- A ready line with no citation, one of whose quotes comes from a page the page check never looked at (no check that ran, a
  page it could not read or did not reach, or no page named while one was left out), is shown `needs_review`, `reads` null
  and its note's `text` followed by "CPT Studio could not look at every page of this file, so this code waits for your
  review." (R51-6); the note's `kinds` and `pages` stand. A text file or a paste, which has no pages, is as before.
- A ready line with no quote to show, whose passages all lie on such scanned pages, is shown `needs_review`, its `quotes`
  empty and its note `kinds` [], `pages` [], `reads` null and `text` "CPT Studio shows no quote for this code, so it waits
  for your review: find it in the document before approving." (R51-7).

Release 4 (CONTRACT J7): `round.icd10` is true when the round was coded with ICD-10-CM on, so a round of a
finished review that lists no diagnosis found none; `round.date_correction` is true when a send that corrected the
date of service started the round - an answers round, not the automatic one, coded with ICD-10 on, whose
corrected date differs from the round before it, itself coded with ICD-10 on. Where the round before was coded with
ICD-10 off it cannot be told, and it is false. Both are false for a round coded with ICD-10 off. Every act that
answers `{"round": ...}` carries the same two keys.

Release 3 (R3-15; rulings D-X-64, D-X-66, D-X-74). Every new key is present on every encounter and row, `[]` or `null`
where it does not apply: for a round coded with ICD-10 off, with the answer step off, or in a workspace outside the
features' scope (none at release 3's install, whose scope is every category: `FEATURE_SPECIALTIES=all`, D-X-92; a
workspace whose category a scope of slugs leaves out), the encounter is release 2's with those keys empty.
The diagnoses, the code rows' pointers and CPT-line facts, and the corrected date are shown by the latest round's own
ICD-10 mode, fixed when the round was made (D-X-54; the lead's U-Q1 as decisions-3 revised it): a round coded with
ICD-10 on keeps showing them after the setting is turned off, and its diagnoses keep their allowed actions, so a
document coded with ICD-10 on can always be finished. The setting in force now governs only the rounds made from now
on: with it off no new round lists diagnoses, and `can_correct_date` is false (the corrected date goes into the next
round).
- `diagnoses` (ICD-10-CM, a done round only): each with its `letter`, the official `title` when the code is in the
  lists, its status, reason, second check, question and quotes as a code row's, its `reference` - the official-list
  note: `text` is the sentence shown, `checked_on_read` true when a stored state (`not_checked`, `not_installed`,
  `no_release_for_date`) was checked again when the page was opened, the sentence then ending "Checked when this page
  was opened." (the stored row is never rewritten) - and its own decision, recorded as a code line's (POST decisions,
  naming its line, with `diagnosis_acknowledgement`). A diagnosis whose code no decision can hold (more than 8
  characters, or a line of more than 4) has no allowed action: the page says "This code cannot be approved here.".
  A diagnosis whose code the vendor-name filter rewrote ("the system", no longer the code stored) also carries
  `decidable`, whether a decision can hold its stored code: its allowed actions and the page's hint follow that code,
  never the one shown (the model-words repair, the lead's D1212 (b)); every other diagnosis is served without it.
  The order and the pointers are the coding review's suggestion; the biller sets the claim's.
- `codes[].diagnoses` are a line's pointers in their written order, the primary first (the coding review's for an `L`
  line, the second check's for an `M` line); `second_check_diagnoses` are the second check's for an `L` line where they
  differ, else null; a pointer that names no diagnosis is `{letter: null, line, code: null}`, its line as written but
  that a vendor or model name in it reads "the system", as in the coding review's other words. Nothing is capped: more
  than 12 diagnoses or 4 pointers are all served. `codes[].reference.text` says that a line's code, read with its dot,
  is an ICD-10-CM code ("Z1211 also reads as ICD-10-CM Z12.11; if it was meant as a diagnosis, it belongs with the diagnoses.":
  a HCPCS code can have this shape, so it never says the code is not one - the lead's D-X-101); its status is
  unchanged.
- `questions[].found`: null when the question was not searched, needs the practice or the doctor, or no proposed answer
  was confirmed; else `found` (an answer found in the document: `quotes` are the document's own words - `page` null for
  a text or pasted document - and `reading` how the coding review read them, never the document's words; nothing is
  used for the member by default), `conflicting` (the document says different things: `options` lists every located
  passage with its `choice`, the exact text an answer chosen from it sends with `chosen_from`, only when there are at
  least two and every one fits an answer; otherwise `options` is empty and the passages are help) or `not_found`.
- `answers[]`: `kind` `practice` (typed), `found` (in force or withdrawn: its `answer` is empty, its `quotes` the
  document's words, its `reading` the coding review's; `by` the member who used it, or CPT Studio for the automatic
  round; `withdrawn` when CPT Studio withdrew it) or `chosen` (a passage picked in a conflict, `quotes` that passage);
  `id` is the answer's own (a found answer's id for a found one); `can_change` is true for a found answer, in force or
  withdrawn, while no job of the document runs.
- `service_date_corrected`: the date of service a member corrected with ICD-10 on (`context.service_date` stays the
  document's first date: entered at upload, read from the note, or entered by a person on a batch file's card -
  `date_read.source`; REFUTE-13's R13-MERGE-2), who and when - shown while ICD-10 is on, or while the round shown was
  coded with it on;
  `can_correct_date`: an owner or reviewer, ICD-10 on now, a coding round to code again (never an earlier review: the
  correction goes into the next round, which codes the latest round's revision, D-X-64), no job running.
- `round.automatic`: the coding review started by itself because every question of the round before it was answered
  from the document (the automatic mode); `round.found_used`: how many answers found in the document the round was
  coded with - those its context names, a withdrawn one included (a withdrawal changes no round) -, which the
  automatic round's banner says; 0 for a round coded with none.

- Only the latest round is shown; while it is queued, running, failed or stopped it has no codes, questions or notes.
- `progress.error.text` is a failed round's sentence. Release 2 (R2-31; lane D) adds two for a Word file refused before
  coding, each with `can_retry` true: "This Word file has another document inserted in it, which cannot be read here.
  Open it in Word, save it as a PDF and upload the PDF." and "This Word file has an embedded object that cannot be shown
  here. Open it in Word, save it as a PDF and upload the PDF."; any other refusal of a Word file keeps "The Word file
  could not be opened.". Release 3 (the lead's decisions-4 A-Q3): a latest round stopped with an answer found in the
  document that CPT Studio withdrew is never resumed, so it is served as a failed round - `phase` `failed`, the
  sentence "Stopped: an answer it used was withdrawn.", `can_resume` false and `can_retry` as release 2 offers a
  retry; the document's `state` stays `stopped`. Release 4.6 (R46-7): a round failed while an operator's hold stands -
  an account refusal, a token count the account refused among them (a count's status and type, the documented spend
  cap, or a 400 a free count of a request with no document in it shares; never the API's words) - reads "Coding is
  paused for every practice on this installation until CPT Studio's team resumes it. Nothing is wrong with this
  document, and your answers are kept. Try again later.", `can_retry` true: a Retry fails as fast while the hold
  stands, and codes once the operator released it. Any other count that fails stays "The coding service is busy.
  Try again in a few minutes." Release 4.6 (R46-F): a conversion of an upload of another format that fails says what
  was uploaded - "The Word file could not be opened." (`.doc`), "The RTF file could not be opened.", "The OpenDocument
  file could not be opened.", "The photo or scan could not be opened. Save it as a JPEG or a PDF and upload it again." -
  and a refused picture why: "This photo or scan is too large to read (over 50 million pixels a page). Save it at a
  smaller size and upload it again.", "This scan has more than 200 pages. Split it into smaller files and upload each
  one.", "This scan is too large to read in one piece. Split it into smaller files and upload each one." or (release
  4.6, a panorama) "This photo or scan is too wide to read as a page. Upload it as a PDF, or as photos of one page
  each."; the API's
  refusal of the PDF made of one reads "The Word file could not be read." (`.doc`), "The RTF file could not be read.",
  "The OpenDocument file could not be read." or "The photo or scan could not be read.".
- `document`: `original_url` is an upload's download (null for a paste; a dictated note's, whose `name` is "Dictated
  note", is the note as signed); `view_url` is the in-page view (`?view=1`);
  for a Word document the view is the PDF the coding review read (`converted: true`, once a round has converted it) -
  and from release 4.6 for every other upload made into a PDF alike (an old Word, RTF or OpenDocument file, a photo or
  scan), each with its own `media_type`.
  `size` is the upload's exact number of bytes, or for a paste the bytes of its text in UTF-8, so for a text it is the
  exact size of the view (the review page checks its frame of the view against it).
- `document.addenda` (an addendum to a signed document, ruling DA-18): the signed addenda to the dictated note this
  document was made from and its codes are made without, oldest first; a document with none is served without the key.
  The codes, or a coding review that found none, are made without them, and the page says so: under its heading, in the
  review dialog, and after an act recorded on a page drawn before one was signed, which no act is refused for. `id` is
  the addendum's address in the practice's signed documents (`/signed/<id>/pdf`, `/signed/<id>/docx`, for every member,
  each opening recorded); `signed` is when it was signed as Dictation Studio prints it (`addendum_signed` above), null
  while no time can be told. One that is not signed is its doctor's alone and is not among them.
- `document.addenda_coded` (ruling DA-18): the signed addenda its codes are made with, once the note was coded again with
  them (`POST /api/encounters/<id>/addenda`), told as `addenda` tells the others; absent while there are none. The text
  shown is then the note's and after it that of each of them. `document.can_code_addenda` is true where that is offered:
  to an owner or reviewer, for a document with `addenda` whose latest coding review runs no more and that the specialty
  check did not stop, and to no automated agent on real documents. It is absent everywhere else.
- `document.own_note` (ruling DA-18): where the coding asks a question about a dictated note, that note's id, for its own
  doctor alone and while they may dictate: `/dictation/#add/<own_note>` begins an addendum to it, by which an answer goes
  into the record. It is absent everywhere else, and `record.json` holds neither it nor `can_code_addenda`.
- `document.view_conversion` (integrated refutation rounds 1 and 2, viewer-0 and viewer-1) names the stored conversion
  a Word document's view serves: a UUID derived with the site's key from the document and the stored file's name -
  never the file's bytes, a hash of them or any words. It is that of the newest round that stored one, none once a
  later round refused the file - the file itself, or the round's own fresh conversion of it as too large to store or to
  send (I1-1, I1-18), when the document reads as one refused at its first round (`view_url` null, `converted` false).
  It is null for a PDF, a text, a paste and a Word document with no view. A later round that converts the Word file
  again (R2-28 step 7, C8) stores another file and serves it at the same `view_url`, so the page redraws its viewer
  whole when `view_conversion` changes: its kept copy is asked for with its `ETag` (`304` the same bytes, `200` the new
  ones). A later round that reads back the same stored file (a clean Word file's answers or retry round) names the same
  conversion, and the page keeps its viewer, its zoom and its place. So a round's codes are never drawn beside another
  round's conversion (only a finished round has codes, and it recorded its own view). A dictated note coded again with
  its addenda has another text at the same `view_url` from then on: for it alone among the pastes the key is not null and
  names that text (its revision's id), so the page redraws its viewer. Nothing was converted: `converted` stays false.
- `codes[]` is one row per line: its `decision`, `quotes` and `allowed_actions` are that line's; `decision.id` is what
  an undo names. `units` is the whole number the coding review wrote (0 included: it writes 0 on a code it does not
  support), or null when it gave none; `modifiers` are its modifiers as written (a blank item, which carries nothing,
  is left out), or null when it gave none (the page shows "not given"; `modifiers: []` is the coding review saying
  there is none).
- `codes[].quotes` are the passages the coding service itself cited from the document under that line (pages for a
  PDF); only for a line with none, the quotes its answer gave. `second_check.agrees` is null, with CPT Studio's own
  sentence as the reason, for a code the second check added (the sentence says the status it gave the code), a code it
  did not review, or a line whose only reviews could not be tied to it (one names the line or its code but not both, or
  names no line at all); for a verdict that is neither exactly agree nor exactly disagree it is null too, and the
  reason opens with "The second check did not give a clear verdict." (never "disagrees") before the review's own. A
  review that names no line, or one that does not exist, sends every line carrying its code to `needs_review` - or
  every line of the round when no line carries it: the code never picks a line for it.
- `questions[]`: the coding review is asked to write each question once, and its code lines refer to a question by its
  number. A question's number links code lines to every question that carries it among the questions the line's author
  was shown (a number on a line of the coding review reaches the coding review's questions only; one the second check
  gives reaches the coding review's and its own); only identical text (case and spacing aside) makes two questions one.
  A question written again in other words is therefore shown again. A question several codes refer to is one question
  naming all their lines, and one answer to it covers every line it affects. `lines` are the lines a question affects
  and `codes` those lines' codes; a `needs_answer` line always has at least one question. A question whose text is blank
  is never served: nothing is left of it once byte-order marks and white space are removed, white space as Python reads
  it (every character the page's trim() removes, and also U+001C to U+001F and U+0085, which the page would show).
- `codes[].question` is the line's own question text, then the text of the questions the line's own references name,
  one per line of text. A question that names the line only in `questions[].lines` is not repeated there.
- `allowed_actions`: `approve` and `reject` for a `ready` or `needs_review` code; none for `needs_answer` (answer first)
  or `not_supported`; `revoke` while a decision stands; none at all for a viewer.
- `notes` are the coding review's documentation notes, then one note for each review of the second check that could
  not be tied to one line - a code review, and (a round shown by its ICD-10 mode) a diagnosis review no D line holds:
  "The second check made a comment that could not be tied to one line: <its reason>". A diagnosis such a review reaches
  says how (D-X-52: it sends every D and E line to review): it names this line or this code but not both; it names
  another of these lines ("The second check made a comment that could not be tied to one line, so this code needs your
  review."); or it names none of them.
- `codes[].diagnoses` read each pointer as the console does (white space and letter case aside; a single value is one
  pointer), so a pointer is "names no diagnosis" only where it names none; `second_check_diagnoses` differ by what they
  name, not by how they are written (a pointer that names none, by its line as shown).
- Reasons, questions and notes are the coding review's own words, with any vendor or model name replaced by "the
  system"; codes, modifiers, statuses and quotes are never changed.
- `readiness`: a draft once the latest round is done; the approved export once a code of it is approved; `blockers`
  say why not.
- `reports[].current` is false for an export made from an earlier round, or before a later decision - or (release 3)
  once what it prints changed with no decision. Each report records the state it was made from (the lead's D-X-84):
  the acts on the document's found answers, the installed ICD-10-CM releases and, for a draft, whether it listed what
  its round offers of the answers found - for an approved report whose answers were all typed, whether it named the
  kinds of answer the answer step gives; it is current only while that is still the state - so an act on a found answer
  since (CPT Studio's withdrawal, which starts no round), another release installed for a round whose notes are checked
  again on reading, or the answer step switched on or off for a draft whose round offers answers found, or for such an
  approved report, makes it earlier. States are compared by what was committed, never by time: a withdrawal or an
  install in flight while the report was made marks it earlier once it commits. Release 3.1 (R4-7; its refutation,
  complete-0 and -1): the state also names the AMA's line the report was drawn with, so a report made before release
  3.1 - which records no line, or no state at all, and prints none - or before the line's words changed (the AMA's own
  wording, another year) is earlier, and asking for that report again makes it again with the line as it is now; the
  TXT and CSV exports of an earlier release are earlier for the same reason. Release 4.6 (the clinical lens's
  R46-LENS-7): a PDF's state also names the words it prints of the quotes the API cited none of - each one's label,
  "Quoted by the coding review, not matched to the file word for word", and the review-scope row ("The coding review's
  own quotations, not matched to the file word for word" where every excerpt is one; R46-LENS-8) - so a PDF stored
  before release 4.6 with such a quote, which records none, or one printed in words a later release rewrites, is
  earlier and made again; a PDF whose quotes are all cited records none and is judged as before. Ruling DA-18: the state
  names the signed addenda its codes were made without, when there are any, so a report made before one was signed is
  earlier and made again, with the sentence on it; a document without one is judged as before. The page's sentence for an
  earlier report is unchanged ("made before a later decision or coding review"), but for a document with a signed
  addendum, where it reads "made before a later decision, coding review or addendum".
- `activity` is a fixed set of sentences (uploaded, answered, finished, approved, stopped, ...), oldest first; a
  decision names its line with its code ("Reviewer approved L2 45380.").

### `POST /api/encounters/<id>/answers` (owner or reviewer)

`{"answers": [{"question_id": "...", "text": "..."}]}` - ids from the latest done round's `questions`, each answer 1 to
2,000 characters, at most 50 at once. Answers `201 {"round": {number, trigger: "answers", finished_at, automatic,
found_used}}` (release 3: the encounter's `round` block; `automatic` is false for a round a member's send started): the
answers
are stored and a new round is queued with every answer so far in its context. A question id of an earlier round is
refused (reload).

Release 3 (R3-14, D-X-64): beside `answers` the body may carry `found: [{found_answer, use: true|false}]` ("Use", "Use
all found answers" - each named - or "Not right"), `changes: [{found_answer, text}]` (a found answer in force or
withdrawn, whenever no job runs), an answer's `chosen_from: <found answer id>` with the text exactly its option's
`choice`, and `service_date: "YYYY-MM-DD"` (the corrected date of service, ICD-10 on only). A send needs at least one
typed answer, used, rejected or changed found answer, or corrected date; `answers` may then be empty or left out. A
"Use" while answers found in the document are paused answers `409` "Answers found in the document are paused; answer
the question yourself.".

### `POST /api/encounters/<id>/decisions` (owner or reviewer)

`{"round": 2, "line": "L2", "code": "20610", "action": "approve|reject|revoke", "acknowledgement": "...",
"note": "...", "decision": "..."}` - `round` is the round number the page shows, `line` and `code` the row decided; an
undo (`revoke`) names in `decision` the `id` of the decision it undoes, as the page shows it. An approval needs
`acknowledgement` equal to the session's text exactly; a note is optional (at most 2,000 characters). Answers
`201 {id, line, code, action, by, at, note}`. Refused: no round, line or code named, or an undo naming no decision
(400); `round` is not the latest round's number, or the latest round is not done, or an undo names a decision that is
not the line's current one (409 "This coding review has changed. Reload to see the latest.", `details` empty); the line
is not in that round, or holds another code (409 "That code is not part of this coding review. Reload to see the
latest."); the line already has a decision (409: revoke it first); a `needs_answer` or `not_supported` line (409).

### `POST /api/encounters/<id>/stop` | `/resume` | `/retry` (owner or reviewer)

- `stop`: `200 {"stopped": <jobs>, "outcome": "stopped" | "stopping", "note"?}` - queued work is cancelled; a step
  already sending finishes, nothing after it starts (`stopping`). A bulk document held for a paused reading is stopped
  too (`stopped`, 0 jobs). The one Stop of every door (`bulk.stop_document`, decided under the document's lock, as
  `POST /api/bulk/dates` describes). `409` with what it is when nothing runs.
- `resume`: `201 {"resumed": true}` - the stopped round continues, reusing any read it already has. `409` when there is
  no stopped round.
- `retry`: `201 {"round": {...}}` - a new round (trigger `retry`) of a failed latest round, or of an earlier review.
  Not offered for a round that failed at its spending limit (the same document would meet it again).
- Neither is offered, and both answer `409 "Whether the last coding finished is not known yet. It can run again once
  it has been checked."`, while a request of the round may have reached the coding service with its outcome unknown
  and no platform operator has reconciled it.
- D572, the specialty check: before a document's first coding, two reads (and a referee when they disagree)
  decide whether it is the work of one of the practice's specialties. A document it stops reads `other_specialty`;
  its `progress.error.text` is the stop's sentence and, when the check verified the words of another specialty's care
  in the document, `The document says: «...» (page n).` Its `retry` is **Code it**: offered (`can_retry`) to an owner
  or reviewer, it codes the document (never checked again), charged once like any document, recording who and when;
  refused `409 "Only a person at the practice can choose this. Sign in as yourself to choose."` to an automated agent.
  Answers, a date correction and Resume are refused `409 "This document was stopped before coding. Choose Code it or
  Don't code it first."` (Resume: `409` no stopped round). For a `not_coded` document `retry`, answers and a correction
  answer `409 "This document was not coded, by your practice's choice. To code it, upload it again."`

### `POST /api/encounters/<id>/not-coded` (owner or reviewer; D572)

**Don't code it** for a document the specialty check stopped: `200 {"state": "not_coded"}`. Final: the document is
never coded or charged; to code it later, the practice uploads it again. Recorded with who and when; it moves no money,
so a closed practice may still choose it. `403` for a viewer; `409 "Only a person at the practice can choose this. Sign
in as yourself to choose."` for an automated agent; `409 "This document is not waiting for that choice."` for any
document not stopped by the check (a second click included); `409` for a document busy or destroyed; `404` for another
practice's. Reads and answers no document.

### `POST /api/encounters/<id>/addenda` (owner or reviewer; ruling DA-18)

`{"round": 1, "addenda": ["<id>", ...]}` - the round number the page shows and the ids of its `document.addenda` - has a
dictated note coded again together with every addendum signed to it: `201 {"round": {...}}`, the document's next round
(trigger `retry`). It reads the note and then each addendum, oldest first, as they were signed, and so does every round
after it. Decisions stay with the round they were made on, as after a Retry, and the document is not charged again.
Refused, with nothing written: `409 "This coding review has changed. Reload to see the latest."` when the latest round is
another by now (a second press too); `409 "This document has changed since the page showed it, so no new coding review was
started."` when the addenda its codes were made without are others, or there are none; `409` as an answer is refused (a
job that runs, a request whose outcome is not known yet, a document the specialty check stopped or the practice chose not
to code, a closed practice, billing's own reasons); `409` with a sentence of its own when the texts are too long together,
or when a release before addenda coded one of them as a document of its own; `403` for a viewer, and for an automated
agent on real documents: `"On real documents a person codes a note again with its addendum."`

### `POST /api/encounters/<id>/reports` (any member)

`{"kind": "draft|approved", "fmt": "pdf|xlsx", "round": 2}` - `round` is the round number the page shows ->
`201 {id, kind, fmt, filename, generated_at, download_url, current}`, or `200` with the same shape when a report of that
round, kind and format is still current (made from the latest round, no decision on it since, and nothing it prints
changed since - `reports[].current`'s rule): the stored copy is
returned, not made again, and an `export.reused` audit row records the request (release 1, C5). Every stored copy of
that round, kind and format is judged, newest first, and the newest current one is answered, with `current` true, as
`reports[]` lists it: the answer step can be switched off and back on, which makes an older copy of a draft (or of an
approved report whose answers were all typed) the current one again (refutation round 3). A stored Excel file is
answered only while its `export.created` row names the current writer (EXCEL-SPEC D-X-29), and any stored copy only
while it is the file that was made: one that is not (its download answers `409`) stays listed, and is passed over.
A copy current when the request is first read counts toward no limit; a request answered with the copy another request
made while it waited for the document's lock (`200`) has been counted, and so has a report that then cannot be made, as
a refused PDF is (EXCEL-SPEC D-X-28).
A report is recorded as a read when it is downloaded (`member.report_download`). The file is named
`CPT-Studio-<kind>-r<round>-<YYYYMMDDTHHMMSS>.pdf`, or `.xlsx` for the approved report's Excel file: the moment it was
made, as the practice's clock showed it. A new report is the
draft or the approved PDF (owner direction 2026-11-21) or the approved report's Excel file (owner direction D437,
2026-11-26); a draft is never a spreadsheet. Refused: a kind that is not one, or any pair but those three - a draft
`xlsx`, `txt` and `csv` among them (400 "Choose a draft or an approved PDF report, or the approved Excel file."); no
round named (400); `round` is not the latest round's number (409 "This coding
review has changed. Reload to see the latest.", `details` empty - checked before readiness, so a page left open never
downloads a round its member did not see); `409` with `details.blockers` when the export is not available yet; `503`
"The PDF could not be made. Nothing was saved. Try again." when a PDF cannot be made, and "The Excel file could not be
made for this coding review. Nothing was saved. The approved PDF lists the same codes." when the Excel file cannot be
(the same saved state refuses it again, so it invites no retry), and "The file cannot be made right now. Nothing was
saved. Try again later." for either while the key of the stored files is away, or the time zone of the practice or of an
addendum the report tells of cannot be loaded: nothing is stored and no audit row is written.

Every time in a report is in the zone the practice has when the report is made, and names it: "14 Jan 2027, 9:30 PM PST"
(DA-27; an addendum's is told as the addendum itself tells it, and what programs read of a file is UTC). The report's
`export.created` row keeps the zone's name (`zone`). A stored report stays in its zone, those from before DA-27 in UTC:
when the practice chooses another, none becomes earlier and none is made again. An Excel file from before DA-27 stays
listed and downloads as it was, and a request for it makes a new one, as after every change of its writer (EXCEL-SPEC
D-X-29).

The report is made from the saved rows - the latest round, each line with its own current decision - and is stored
once, as made: an immutable export and its `export.created` audit row. Making one reads saved rows only: it changes no
decision, round or state and sends nothing to the coding service. Format `cpt-studio-customer-export@3`, or `@4` for a
report that carries release 3's content (below); a report with none of it - no diagnosis and no answer found in the
document, as for every document coded only with both features off (no round coded with ICD-10 on, no answer found) - is
release 2's report with release 3.1's AMA line on every page and its ® marks and with DA-27's times, and nothing else
changed (the lead's U-Q4; R4-7: `tests/test_physician_report_r3.py` holds it to release 2's own modules with exactly those
changes, `RELEASE_31_PDF`, `RELEASE_31_REPORT` and `report_times.AS_NOW`), still `@3`; turning the features off later does
not make an earlier document's
report release 2's (a round coded with ICD-10 on keeps its diagnoses; answers found stay listed). The draft lists what
the latest round offers of the answers found only with the answer step on for the workspace, as the page shows it:

- **PDF** (`application/pdf`; the doctor-facing report, owner directions 2026-11-21): a searchable US Letter document
  with its fonts embedded, whose every page shows its status (DRAFT · REVIEW REQUIRED, or APPROVED CODES), the
  document's title, its encounter reference and the coding review, and its page number of the total. A draft lists
  every line of the round in stored order with its status, units, modifiers and current decision (who made it and
  when), its evidence (the document's own quoted words with their pages; a line with no citation shows the coding
  review's own quotation, marked as such), its reason and the second check; then what still needs a decision (the
  round's questions and the lines with no saved decision) and the documentation notes. An approved PDF lists only the
  lines whose current decision is an approval, each with who approved it and when, says how many lines of the round it leaves
  out, and has no questions, second checks or notes. An approval by an automated agent says it is not clinical
  approval. A value the record does not hold reads "Not recorded" or "Not given", never a guess; no patient identifier
  is printed (the record has none). No vendor or model name, provider, run, usage or log field reaches it: text the
  coding review wrote passes the same filter as the page. Two PDFs of the same saved state read the same but for their
  Prepared line (when, and by whom, each was made) and the PDF's own date.
- Ruling DA-18: a report made once an addendum was signed to its dictated note says so above its codes, on the first
  page, whenever they were approved: "An addendum to this note was signed on 14 Jan 2027, 9:30 PM PST. The codes in this
  report were made without it." - or, where it lists no code, "The coding review was made without it." Several are said in
  one sentence, each time once.
- A report of a coding review that read the note with its addenda says so in the same place: "The codes in this report
  were made from the note and its addendum signed on 14 Jan 2027, 9:30 PM PST." Then follows the sentence above for one
  signed since. Its review scope names the source "Dictated note with its addendum · revision 2" and the coding review
  "Review 2, with the addendum".
- Beside either sentence the day of the latest approval names the report's zone, "Latest approval (EST)": the
  addendum's time is told in the addendum's own, so an approval of that evening is not read as one of the day after.
- Release 3 (R3-17), `@4`: a Diagnoses (ICD-10-CM) section - each diagnosis's letter (A.. in the coding review's
  order, labels of the report, never the claim's), code, official title, line and release, its status and decision, its
  evidence, and the official list's note in the page's own sentence, a stored state that could not be checked checked
  again as the page does it -, each code line's letters with the second check's where they differ and its CPT-line fact,
  and "The order of the diagnoses and each line's pointers are the coding review's suggestion. The biller sets the
  claim's order and pointers." The approved PDF lists the approved diagnoses only, lettered A.. among themselves, and
  prints "not approved" for a pointer to a diagnosis that is not. The draft lists the answers found in the document as
  the page shows them - each passage the document's own words, each reading under "The coding review read this as:" -
  and who used, changed, marked not right or withdrew which; the approved PDF lists the answers this coding review used
  (found in the document, with the passage's page; typed, with who answered and when; chosen between passages that say
  different things, with who, when and the passages' pages), the lines a chosen answer affects ("Add the chosen reading
  to the record."), and "An answer given by the practice outside the document, or a choice between passages that say
  different things, is not part of the medical record. Where a code depends on one, add it to the record (an
  addendum)." With the answer step off for the workspace and every answer it lists typed, the approved PDF names no
  kind of answer the step gives: beside its answers it says "Typed by the practice", and the sentence is "An answer
  given by the practice outside the document is not part of the medical record. Where a code depends on one, add it to
  the record (an addendum)." A corrected date of service is the date printed, with who corrected it and when in the
  review scope.
  What is printed follows the round's own ICD-10 mode, never the setting in force now.
- **Excel** (`application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`; the approved report only, owner
  direction D437): the approved PDF's lines and values in a spreadsheet, laid out from the report object that PDF is
  drawn from (`studio/physician_xlsx.py`), so an Excel file and a PDF of the same saved state carry the same lines and
  values, Prepared aside. Sheet 1, "Approved codes": row 1 "Synthetic data · Not for billing or claims"; row 2 the
  title, the encounter reference, the coding review and the Prepared time; row 3 empty; row 4 the headers; one row per
  approved code in the PDF's order; an empty row, the AMA's line (release 3.1) and the marker again; rows 1-4 frozen. Its
  columns are a contract once shipped - a later release appends columns and sheets, never renames or reorders them
  (EXCEL-SPEC D-X-26) - but for one name: "Approved at" was "Approved at (UTC)" until DA-27, and each of its cells names
  the zone since. A No. (a number), B CPT® code (text, so a leading zero stays), C Modifiers, D Units (a number of
  up to fifteen digits, else the digits as text, or "Not given"), E Date of service, F Approved by, G Approved at,
  H Review type (an agent's approval only), I Line, J Encounter, K Evidence in the PDF ("Evidence NN", a number
  of that PDF, or "No excerpt"), and - release 3's, empty where the PDF prints none - L Diagnoses (the line's pointers
  as the PDF prints them after "Diagnoses:": a letter and code, "not approved", or the line that names no diagnosis), M
  Second check suggests, N Notes (the claim's limit, the CPT-line fact, "Add the chosen reading to the record."). Sheet
  2, "About this file": the report's facts under the PDF's own labels (status, summary, date of service, insurance,
  specialty, encounter, the two counts, the approval record, the coding review, Prepared, a corrected date of service as
  "Date of service correction", the report format "Excel · cpt-studio-customer-export@3" or "@4", the report
  reference), where the answers this coding review used are, with the PDF's addendum sentence, when it lists any, and a
  sentence on where the evidence is. The PDF's sentence on a signed addendum (ruling DA-18) has a row of its own here,
  "Addendum", and opens row 2 of the two sheets that list codes.
  Sheet 3, "Approved diagnoses" (release 3): one row per approved diagnosis in the
  PDF's order - No. (the number the PDF gives its row and its evidence, on from the codes'), Letter, ICD-10-CM code,
  Official title, Line, ICD-10-CM release, Approved by, Approved at, Review type, Official list note, Encounter -
  then the PDF's sentence on the order and the pointers (or that the report lists no diagnosis). Every sheet ends with
  the AMA's line and the marker. Every text cell is a string, never a formula; dates and times are the PDF's words. A
  value the file always fills - About's values, a code row's date of service and encounter, a diagnosis's code - reads
  "Not recorded" when it prints nothing, where the PDF may print nothing at all. It holds no document title, uploaded
  file name, quotation, reason, or answer's question, passage or typed words: its report reference and its lines tie
  it to its PDF (every approved PDF that prints the same reference and names the same lines in the same order numbers
  its evidence as column K does). A report the sheet cannot carry exactly, or a cell over 32,767 characters, is
  refused (the 503 above), never cut or guessed. Its `export.created` row names its writer (`xlsx-writer@4`; an
  anesthesia round's file `xlsx-writer@5`, the anesthesia build's S6 and the lead's D1152) beside
  the state it was made from, and a stored Excel file is reused only while that is the current writer and the state
  is the state now, so a writer fix - or the AMA line's new words - reaches every stored file on its next request.
- TXT and CSV exports made before 2026-11-21's direction (no more TXT or CSV) are records: they stay listed, with
  their format, and download exactly as they were made (`text/plain` or `text/csv`); none is made again.

The approved report lists only the lines whose current decision is an approval and whose status is `ready` or
`needs_review`, each with who approved it, their kind and when. Units or modifiers the coding review did not give read
"Not given" and "Modifiers: not given".

### `GET /api/encounters/<id>/original` and `?view=1`

Without `view`: the upload as an attachment, exactly as it was uploaded (`404` for a paste; for a dictated note the PDF printed
when it was signed, and with `?format=original` its Word file, for every member of the practice) - except a Word document, whose
download is the PDF its coding review read, the file the in-page view shows (release 1, C6). The Word file itself comes
only with `?format=original`, which the page asks for after warning that it can contain links and embedded content; a
Word document with no converted PDF yet answers the plain download `409` with `details.original_url`, and serves its
Word file only by that address. Each download is recorded with the format it served. Release 4.6 (R46-F): an old Word,
RTF or OpenDocument file is downloaded as a Word document is, and the `409` reads "This document has no PDF copy yet.
Download the original file instead: it can contain links and embedded content." for all four; a photo or scan
downloads as itself, as a PDF does, and its view is the PDF made of it. With `view=1`: what the
in-page viewer shows (the PDF or text, the pasted text, or a Word document's converted PDF), `Content-Disposition:
inline`, `X-Frame-Options: SAMEORIGIN` and `Content-Security-Policy: frame-ancestors 'self'`. A stored file that no longer
matches its sha256 answers `409`; so does a sealed one whose key cannot be had at that moment, with a sentence that says
only to try again later. Release 2 (R2-15): a PDF view of a stored file carries `ETag: "<uuid>"`, derived with
the site's key from the sign-in, the document and the stored file's recorded hash - never a hash itself; a text or a
pasted view carries none. A request naming it in `If-None-Match` (the page sends it only for a copy it holds in its
memory; the weak form `W/"..."` matches, `*` never does) is recorded first, as shown from the page's memory, and answered
`304` with no body and no stored file read; another sign-in, another document, or a newer conversion of a Word document
gets the `200` with the bytes. Both answers stay `no-store`. A Word document's converted view names, on its `200` and
its `304` alike, the stored conversion it serves at that read: `X-CPT-View-Conversion: <uuid>`, the value of the
detail's `document.view_conversion` (integrated refutation round 2, I2-1); no other view and no download carries it.
The page draws the bytes it holds only when they are the conversion the detail it shows names: the click's view is
asked for before the detail is read, and a later round may store another conversion between the two reads, so an
answer naming another is asked again, and one newer than the detail makes the page read the document again (each such
answer is recorded as served: more rows, never fewer). The review page fetches a PDF view itself (same origin, the session's cookie) and
draws it with its pinned PDF library, marking a chosen quote's words on its page; where the browser cannot run that
library, the library does not work or answer in time, it cannot draw the document, or the download fails or stalls, the
page frames this address instead, a new frame at `#page=N` for a quote on another page, and says why. A text view is
shown in a frame of this address and its passages marked there; a frame that does not hold the view (an answer other
than `200`, a body whose positive size is not `document.size`, or an answer the frame refuses to show) is never
searched, and the page says the document could not be downloaded; a frame whose load never ends (stopped, or its body
broken off) is waited for, and nothing new is said (a note from an earlier choice stays until the next one). The rule is
[`CORE-UX-DESIGN.md`](CORE-UX-DESIGN.md) section 8, "Marking a quoted passage"; this endpoint and the contract are
unchanged by it.

### `GET /api/reports/<id>/download`

The stored export, byte for byte, as an attachment with its format's content type (a PDF, an Excel file, or the TXT
and CSV of earlier releases), `Cache-Control: no-store` and no hash header; `404` outside the caller's workspaces. An
export is never made again on download: one made from an earlier round, or before a later decision - or before release
3.1's AMA line, which it then does not carry -, is served exactly as it was made and listed with `current: false`. One
that no longer matches its sha256, or is stored sealed and does not open, answers `409`, as a stored file does
([`ARCHITECTURE.md`](ARCHITECTURE.md) 5.1).

### `GET /api/members` (owners only)

Release 1, C4 (owner decision D15). `{"members": [member]}`, everyone with a membership in the owner's practice -
automated and operator-added accounts included - each:

```json
{"id": "...", "label": "Dr. Maya Rivera", "username": "mrivera", "role": "owner|reviewer|viewer", "active": true,
 "actor_kind": "human|agent", "last_sign_in": "2026-11-24T10:00:00Z", "password_change_required": false}
```

`active` is the person's access to this practice (the membership's: the switch an owner turns). `last_sign_in` is the
latest successful sign-in (null for none); `password_change_required` says a password staff set has not yet been
replaced. No password or hash is ever sent. A reviewer or viewer is answered `403`. `username` is a key the customer
denylist forbids in every other payload; a reader of this one exempts it.

### `POST /api/members/<id>/access` (owners only)

`{"active": false|true}` -> `200 {"member": member}`. It turns that person's access to this practice off or on
(the membership's, never the account's: a person in another practice keeps it). Refused: a body without a boolean
`active` (400), a reviewer or viewer (403), someone of another practice (404), the owner's own access or the practice's
last active owner (409). A person left with no active membership is signed out everywhere, and loses the practice at
their next request. Each change is an audit row naming the owner (`member.access_off`, `member.access_on`).

### `GET /api/practice-time-zone` and `POST /api/practice-time-zone` (owners only)

DA-27: the practice's time zone, whether the practice chose it or has the site's, and the ones on offer
(`studio/zones.py`):

```json
{"time_zone": "America/Los_Angeles", "chosen": false,
 "choices": [{"name": "America/New_York", "label": "Eastern time"}]}
```

`POST {"workspace": <the id of the practice the page shows>, "time_zone": <the name of one on offer>}` sets it and
answers the same. Refused: another name (400), anyone but a person who owns the practice (403), another practice than the
one the person is in now (409: a person in two is in one at a time, and an open page can show the other), a closed
practice (409), a zone this server cannot load (503). A change is an audit
row naming the owner, the zone before and the one after (`practice.time_zone`); choosing the same again writes none.

### Release 4: billing (lane S0's contract; lane BS builds the views)

Every amount is a whole number of US cents; one flat price a document, charged once when its first coding review
finishes (the lead's R4-2), from a prepaid balance that may use credit down to the practice's credit limit (R4-3) or on
a monthly bill (R4-4). There is no payment company (R4-5): an owner asks to add funds and CPT Studio records the payment.
While billing is off (`CPT_STUDIO_BILLING=off`, the default) the session's `billing` is `null` and each endpoint below
answers `404 {"error": "Not found."}`, reading and recording nothing. The frozen request and answer shapes are
`ops/verification/customer-contract.json`'s `billing_session`, `billing`, `billing_funds_request`, `billing_method` and
`billing_refused`; until lane BS lands each route answers `501 {"error": "This is not available yet.", "details": {}}`.

- `GET /api/session` adds `billing`: `method`, `price_cents`, `balance_cents`, `held_cents`, `credit_limit_cents`,
  `credit_used_cents`, `available_cents` and `documents_left` (null for a monthly bill), `state` (`ok`, `low`,
  `paused`), `paused` (`funds`, `bill_overdue` or null), `can_upload`, `can_act` (an owner), `bill`, `unpaid_bill` and
  `funds_request`.
- `GET /api/billing[?before=<cursor>]` (any member): the block, a page of the ledger (each row's kind, the server's text
  and detail, the document it names, its signed amount, whether it is on a bill, and the balance after), the next
  page's cursor, the bills and the requests to add funds. Recorded as `member.billing`, naming the documents shown.
- `GET /api/billing/activity.csv` (any member; a download, outside the client contract): When, What, Document, Amount,
  On the monthly bill, Balance after; recorded as `member.billing_download`.
- A reversal (the lead's R4-19, with the owner's D509): CPT Studio reverses one recorded payment or one bonus, in full,
  with new rows - never an edit. They read as rows of the same `kind` (`payment` or `bonus`) with negative amounts:
  "Payment reversed: entered in error", "Payment reversed: returned unpaid (the check or transfer did not clear)" or
  "Bonus reversed: entered in error", the detail naming the payment or bonus reversed (and, for a payment written in
  parts, what each part takes back and from where); never who reversed it or who asked. Each part is taken back from
  where its money now is: from the balance first when a refund of its bill's charge, written after the payment, moved
  the payment's money there and the balance still holds it - or holds it beneath credit in use, which the reversal
  then puts in use again (the bill and the balance then read as they would had the payment never been recorded) -
  else from the bill, never below nothing paid; money a document charged from the balance spent since, or a later
  payment or bonus, is never taken in its place, and what an earlier reversal took back from the balance was its own
  payment's money - the refunds of that payment's bill written after it, as much as it paid there - never the money
  another payment freed. A bill it makes owe again reads `due` again, with its `pauses_on` the later of
  its own and the reversal's date plus 15 days (a bill on or past its pause day while it owed keeps it); what was paid
  in total, and so the credit limit, counts the payment no more; a funds request whose payment was reversed reads
  `answered: false` again. `unpaid_bill` is the closed bill still owing that pauses uploads first (its `pauses_on`,
  then its month) - the oldest, unless a reversal moved a pause day - and a payment pays the bills owed in that order.
- A closed practice (the lead's R4-20) still reads its billing; CPT Studio can record its payment of what it still
  owes, refund a document charged after it closed, and reverse its payments and bonuses - nothing else.
- `POST /api/billing/funds-request {amount_cents, client_key}` (owners, prepaid): `201 {funds_request, message}`; the
  same `client_key` answers the same request. `403` another role, `400` an amount outside $8-$2,000 or not a multiple
  of the price, `409` a monthly account or a closed practice. Nothing is paid on this site.
- `POST /api/billing/method {method: prepaid|monthly}` (owners): `200 {billing, message}`; `403`, `400`, `409` (the
  same method, a closed practice).
- An upload, an answers send (a change or a corrected date included: each starts the document's next round), a
  resume or a retry refused for billing answers `409 {"error": <the sentence>, "details": {"billing": "funds" |
  "bill_overdue"}}` - only for a document not yet charged, while uploads are paused; a send refused for its shape is
  answered `400` first.

## Known limits

- **The search's letters** (release 2, R2-20; an accepted residual, D-R2-42). The search folds the letters a browser
  lower-cases and PostgreSQL 17 does not, up to Unicode 17.0 (`customer.SEARCH_NEWER`). A browser on a later Unicode
  release can lower-case a letter the server does not fold: its page's own rule then finds a document holding that
  letter in the other case, and the search does not, until `SEARCH_NEWER` is extended. It applies only above 200
  documents, where the page asks the server. `tests/test_lists.py` reads node and the Chromium builds of its host, and
  a committed table of Chromium 153's letters - never a member's browser - so a newer engine there fails the test and
  names its letters.
