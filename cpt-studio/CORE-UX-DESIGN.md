# CPT Studio customer interface - design contract

First written for the core repair and customer interface build (session a12d8fb3, 2026-11-03); revised 2026-11-20 for
the Fable coding build (DECISIONS D351-D352; the build specification's sections 6-9). Code and tests cite it by section,
so the numbering is kept; sections that described the removed pipeline say so in one line. The JSON is
[`API.md`](API.md)'s; this file is the page's copy and DOM contract and the access model around it.

## 0. Rules for the customer surface

1. Synthetic data only: every upload carries the synthetic attestation; banners say so; exports say SYNTHETIC at both
   ends.
2. Plain English for a physician's office.
3. One page build at a time: the page names its build on every API call (client contract `customer-2026-12-31`) and
   asks the member to reload when the server is newer.
4. No inline script, handler or style attribute from server text; same-origin script tags only, each listed in the
   page's template (release 4, lane S0's amendment of the plan's R4-5: `app.js`, then lane CB's `billing.js`; for a
   document viewed as a PDF the page also loads the pinned PDF library, same-origin modules named on `<body>`; section
   8); server text is escaped (`escapeHtml`) before it reaches the DOM, and a PDF's own text reaches it as text only.
5. Keyboard and screen-reader use: every control is a button, link or labelled field; focus is kept across the page's
   redraws; status messages are announced (`role="status"`).
6. Customer-facing text never names a vendor or model (Corti, Astra, Fable, OpenAI, Anthropic, Claude, Gemini, Google,
   model ids), tokens, credits, costs, sha256, request ids, "provider", "participant", "peer review", "trace" or a rule
   id. It says "the coding review", "the second check" and "the coding service". Release 4 (the lead's R4-3 and R4-6,
   lane S0's amendment): an AI cost is never shown, and a practice's own price is - "The price of this document is
   $8.00." - with its balance, bill, bonus and refund. Its credit is named only in the lead's words, "Using credit: $X
   of $Y" and "credit limit": in the page's text, and in a ledger row's text and detail as the server writes them (the
   billing JSON's ledger and the activity CSV's What column: "Credit limit changed by CPT Studio"); never "credits",
   in no other JSON value or header, and in a key only as the session block's `credit_limit_cents` and
   `credit_used_cents` (the shared list reads the word whole, and a key's `credit_` is not it). No payment company
   exists, so "provider" is never used for one either. The shared list is
   `ops/verification/customer-denylist.json`; text the coding review wrote passes the server's display filter
   (`customer.shown`), which replaces such names with "the system".
7. Never invent a human reviewer or a certification: an agent's approval is labelled agent-executed everywhere.

## 1. What the page does

Upload or paste a document with its date of service and insurance -> watch the coding review read and check it ->
answer its questions (a new round) -> approve or reject each code -> download the draft or the approved report as a PDF,
and the approved report also as an Excel file (owner direction D437; TXT and CSV files made before 2026-11-21 stay listed
under Earlier downloads).

Release 3 (FEATURES-SPEC R3-15 to R3-17), in every workspace category as release 3 installs it (`all`, D-X-92;
a narrower scope is a list of specialties): the coding review also lists the
diagnoses (ICD-10-CM), each decided as a code is, with the official list's note; and, once the answer step is on
(`AUTO_ANSWER`, which release 3 installs `off`: D-X-140), it may find the answers to its own
questions in the document, which the member uses, rejects, changes or chooses between - nothing is used for him by
default. An owner or a reviewer may correct the date of service. Outside the features' scope, and with both features
off, the page and the reports are release 2's.

## 2. Where it lives

`studio/templates/studio/index.html` (the shell and its dialogs), `studio/static/studio/app.js` (the page),
`studio/static/studio/styles.css` (the owner-approved stylesheet: its first 32,785 bytes are pinned and stay
byte-identical; additions define no new tokens), `studio/static/studio/lib/pdfjs-6.5.438/` (the PDF library the viewer
draws a PDF with: the legacy build of pdfjs-dist 6.5.438, which carries core-js 3.51.0 stand-ins for the newest built-ins
it calls; only the files its `MANIFEST.json` lists with their npm path and sha256, the licences of pdf.js, its decoders
and fonts, and core-js beside them). `tests/test_frontend.py` and `tests/frontend/app.test.cjs` hold them to this contract; `ops/walk.cjs` checks it on
the deployed site.

## 3. Readers

Removed with the earlier pipeline (D351-D352): the coding service reads the original document itself.

## 4. Review overlay

Removed with the earlier pipeline: a decision is a `CodeDecision` row on one code line of one round
(`studio/decisions.py`).
The earlier tables, the reviewer's chosen modifier among them, stay as legacy records.

## 5. Access, the operator console and exports

- A workspace member reads the customer surface only. The complete record - runs, models, usage, costs, hashes, the
  coding review's whole answers - is a platform operator's, under `/ops/` (`studio/operator.py`).
- An operator is a user holding an `OperatorGrant` that no `OperatorRevocation` ended, recorded only by the
  `grant_operator` command from a reason file; no workspace role confers it. Everyone else gets exactly an unknown URL's
  404 under `/ops/`. An operator with no membership signs in on the usual page and lands on `/ops/`; one who is also a
  member signs in as the member.
- The console's own address is admin.quillmd.com (owner direction 2026-11-23, D396): its sign-in admits operators only
  (anyone else is refused exactly like a wrong password, with a pointer to the doctors' sign-in) and lands on `/ops/`,
  an operator who is also a member included; a signed-out visitor there is sent to the sign-in (and back to the page
  asked for), never to an unexplained 404. That host serves no doctor app and no API, and accepts a form only from
  itself. cpt.quillmd.com/ops/ keeps answering
  operators while both addresses serve.
- A practice's time zone (DA-27): every time on a page is told in it and names it, in the form the server prints
  (14 Jan 2027, 9:30 PM PST; `formatTimestamp`). A browser that does not know the zone tells UTC and says so. Dates
  of service and of birth are not times and never move, and the bill counts in UTC. An owner sets it on the Team page,
  under the people: the zones by their plain names and Save, after which the page's times are drawn in it at once.
  CPT Studio sets it on the practice's console page.
- The operator console also runs CPT Studio (owner direction 2026-11-22, D395; `studio/console.py`): people and roles
  (add, reset a password shown once, change a role, access off and on; operator accounts and grants are never changed
  there), workspaces for an existing specialty, spending from the recorded usage, and the activity log. The doctor
  app's page, payloads and DOM contract are unchanged by it.
- Exports (`cpt-studio-customer-export@3`): a draft (every code with status, units, modifiers, reason, the second check
  and quotes with pages) or the approved codes (each with who approved it, their kind and when). The PDF (owner
  directive 2026-11-21; `studio/physician_report.py`, `studio/physician_pdf.py`) is the report for the doctor; the
  approved report also comes as an Excel file with the same lines (owner direction D437, `studio/physician_xlsx.py`; no
  TXT or CSV is made). A download names the round the page shows (`{kind, fmt, round}`: a draft or approved `pdf`, or
  the approved `xlsx`; any other pair is refused, 400) and is refused as changed when that is not the latest; a file
  that cannot be made is refused (503, nothing stored). A download serves the stored bytes; an export from
  an earlier round, or made before a decision recorded after it on the same round, is marked earlier (`current: false`;
  the page says "made before a later decision or coding review") - release 3: also one whose recorded state is no longer
  the state (the lead's D-X-84): CPT Studio withdrew a found answer of the document since, an ICD-10-CM release was
  installed since for a round whose notes are checked again on reading, or - a draft whose round offers answers found,
  or an approved report whose answers were all typed - the answer step was switched on or off since; a withdrawal or an
  install in flight while it was made counts once it
  commits. The page's sentence names the release-1 causes only; laneU NEEDS asks the lead for words true of these
  (refutation round 2, repairs-4: spec 2.8). Release 3.1 (R4-7; its refutation, complete-0 and -1): also one drawn
  before the AMA's line, or before its words changed - every report made before release 3.1 among them, and the TXT and
  CSV records -, so the download button never hands out a report without the line; the same sentence is shown for it.
  Ruling DA-18: also one made before an addendum was signed to the document's dictated note. A report made after it says
  so above its codes, which were made without it; one of a review that read the note with its addenda says that.
- Release 3 (R3-17; the lead's U-Q4): a report that carries release 3's content - a diagnosis, a line's pointers or
  CPT-line fact, an answer found in the document or chosen between passages, a corrected date of service - is
  `cpt-studio-customer-export@4`; one with none of it is release 2's, `@3`, with release 3.1's AMA line and ® marks
  alone besides (R4-7), which is every report of a document coded only with both features off
  (tests/test_physician_report_r3.py measures it against release 2's own modules with exactly those changes); turning
  the features off later does not change a report of a document coded while one was on. `@4` adds the Diagnoses
  (ICD-10-CM) section (letter, code, official title, line, release, status, decision, evidence and the official list's
  note in the page's sentence; the approved report lists the approved diagnoses only, lettered A.. among themselves),
  each code line's letters and the second check's where they differ, its CPT-line fact, and "The order of the diagnoses
  and each line's pointers are the coding review's suggestion. The biller sets the claim's order and pointers."; the
  draft's answers found in the document (each passage the document's words, each reading under "The coding review read
  this as:", who acted on which), the approved report's "Answers this coding review used" with the addendum sentence and
  "Add the chosen reading to the record." on the lines a chosen answer affects (with the answer step off for the
  workspace and every answer typed: "Typed by the practice", and the sentence without the choice between passages);
  the corrected date. The letters label
  the report, never the claim. record.json (the bundle) and the practice export carry the diagnoses with their notes and
  decisions, the answers found with their passages, readings and acts, the answers' kinds and the corrected date, keys
  always present (`studio/record_bundle.py`). What any of them shows follows the round's own ICD-10 mode, never the
  setting in force now (section 6).

## 6. Flow

- Upload: a file (PDF, DOCX, TXT) or pasted text, an optional title, the date of service, the insurance (`#insurance`:
  Medicare / Medicaid / Commercial or other / Not sure) and the synthetic attestation. A repeated submit of one attempt
  opens the document it already made.
- Upload many (the bulk upload, `static/studio/bulk.js` and `bulk.css`): a view of its own, `#bulk` ("Upload many", a
  menu entry the registry adds before Team; the upload dialog links it, `#uploadManyLink`), drawn into the registry's
  place `section#bulk` and asking the server only through the registry's api. An owner or reviewer chooses up to the
  files a batch takes - the server's (`GET /api/bulk`'s `limit`: 20, the owner's D636) - PDFs (`#bulkFiles`, or a drop on
  `.bulk-drop`); choosing more takes none, said in the status place before anything is sent ("A batch takes at most 20
  files: choose up to 20 now and upload the rest as the next batch."); a file that is no PDF by its name, empty or over
  15 MB is listed as not taken. One batch at a time a person until it finishes (D636, on every file of a batch: REFUTE-10's
  R10S-2): while another batch of theirs, in any practice, is still read or coded (`GET /api/bulk`'s `running`: a batch's
  own work - what a person asked of one document since, its date or its reads again from its card, a later round, a
  Resume, is that document's own and never makes its batch run again: the lead's D652 (2)), choosing
  and uploading files are out of use - the chooser, Upload, Try again and Upload these again; the page's own batch, or the
  one it keeps, goes on (R10-PAGE-6) - files chosen or dropped then are each named with why, and a press then is said
  (R10-PAGE-1, R10-PAGE-2); the status place's news line says one fixed sentence ("The next batch can be uploaded once
  yours is read and coded." - as short as the line's other sentences, so it fits its two lines at every font size:
  R10-PAGE-4 - or, for the page's own batch or the one it keeps, a file of it uploaded and some of it left to go on (kept,
  or its Try again or Upload these again held back by that alone), "This batch goes on once your other batch is read and
  coded.", said too at a press on its files - one finished, stopped, full or of a closed practice is the next batch's
  sentence: REFUTE-12's R12-PAGE-3 - and a kept batch is offered to go on "once no other
  batch of yours is being read or coded": REFUTE-11's R11-PAGE-3; the drop zone out of use keeps its look at rest under
  the pointer and a drag, R11-PAGE-4, and a choice that draws the chooser out of use leads the focus to its heading,
  R11-PAGE-2); the page reads every 5 s meanwhile, and once it has finished they are in use again and the sentence goes -
  only their in-use states and the line's words change (D626 (A)). Insurance is the same for all (`select[name=bulkInsurance]`) or chosen per file (`radio[name=bulkMode]`;
  Not sure allowed); the attestation (`#bulkAttest`) is required. Upload (`[data-bulk=upload]`) posts the files one at
  a time, at most one a second, each under its own attempt key and naming the practice the batch was started in; a
  file refused on its own is marked so and the batch goes on; billing's refusal, the batch's limits (another batch of
  theirs still read or coded; a batch holding the files a batch takes - its rest is the next batch's, chosen once this
  one has finished, never sent as another batch), the end of the session, access to the practice ended, a role that no
  longer uploads, a closed practice, another person's batch or a server that cannot be reached stops it, and every file not uploaded is listed with why
  (`.bulk-missing`), to be tried again where it can be (`[data-bulk=retry]`: the same files, the same keys). The batch
  is kept in the tab's session storage, one batch a person (its id, practice and person, each file's key, state and
  insurance under a fingerprint - never a name), so after a sign-in or a reload the view offers that person to go on
  with it (`.bulk-restored`; `[data-bulk=forget]` starts a new batch instead): the same files chosen again go on in the
  same batch with the same keys and insurance, the uploaded ones never sent again - whether or not the files chosen
  match it, only Start a new batch starts another (a batch of another practice is kept for when that practice is the
  person's again). A file the practice already holds is listed as not uploaded, its document linked, and goes again
  only when the person chooses Upload these again anyway (`[data-bulk=again]`). Insurance the same for all keeps its
  one select in use and the rows show it; chosen for each file, the one select is drawn out of use. The page uploads,
  shows each file's progress in a fixed list and offers Stop - nothing else (the lead's D630): each file's row shows its
  name, its state shown whole - why it was not uploaded; its date and where it came from (two readings agreed, a third
  reading chose it, a person, or corrected on the document) - in the room its longest words need from the first draw,
  its document linked, and a Stop of its own (`[data-bulk=stopfile]`, named "Stop <file>"), in use only while a Stop
  reaches the file (the server's one Stop of its document); the list is read every 5 s while something moves (each
  batch in the practice it was started in; marked as polls: never the person's activity; a read applied only when it is
  the newest asked). The view's upper part is drawn in parts, by the person's acts alone (`#bulkTop` holds
  `#bulkChoose`, `#bulkSettings`, `#bulkBatch` - its buttons `#bulkActions`, every one drawn with the card and in use
  only while it can act, then its rows - and `#bulkGoing`): Stop after this file (`[data-bulk=stop]`) is in use while
  the files go; once they are sent, Stop this batch (`[data-bulk=stopreads]`) stops every file of it still being read,
  coded, or held for a paused reading as its batch's own work (never what a person asked of one file since: that file's
  own Stop reaches it), and says how many it stopped and what it could not - and how many of its files are read or coded
  at a person's request on their own pages, each stopped there - or held, taken over from their cards (REFUTE-13's
  R13S-2) -, and never "stopped there" where the person's role no longer lets them, which it says instead (R13S-3)
  (REFUTE-12's R12S-3, R12-PAGE-2: "Nothing of this batch was
  being read or coded" was said of them). A file held for a paused reading says so in its row and its card - read again
  by itself in its turn once reading resumes (its batch's own once no other batch of its person's runs and no newer one
  may still be sent - one not stopped, not full, a file of which was sent within the last 15 minutes (stored, or refused
  on its own: its "Upload these again anyway" still to choose - REFUTE-13's R13S-1), a member's idle
  limit and longer than any wait this page tells its person: so an upload paused part-way goes on when its person goes
  on, and one left longer holds it no longer; one a person took over from its card at once - REFUTE-12's R12-PAGE-4,
  R12S-1), coded if its date is settled - its row's words no longer than they were before repair 11, so its three lines
  hold them at Chrome's Large font size (R12-PAGE-1). The status place's foot holds
  the last act's outcome whole (`#bulkStatus`: only an act writes it), a read's news in a line of its own (`#bulkNews`:
  one short sentence, written only when it changed), how many of the practice's files wait for a person's date
  (`#bulkNeed`: the way to the documents list showing just those, at its Need your date status) and Show the new list
  (`[data-bulk=show]`). Of a document it uploaded, the page sends nothing but its Stop: a date the readings could not
  settle is given on the document's own page (below). Four page-wide principles hold everywhere in `bulk.js` (the lead's D612, each
  swept by a test): (1) the focus moves only as the direct result of the person's own act - an act whose own control it
  puts out of use or takes away leads it on (to the status place for an act sent to the server, never a button a second
  Enter would press; the file chooser after Choose other files; the part's heading otherwise) - never because of a poll
  or a read, and every focus the page gives passes `preventScroll`; (2) no read draws anything again (A, below), so what
  the person chose stays as they left it; (3) every Stop is the server's one Stop, of a batch or of a document, each
  file's outcome said in its own row and in the status place, a refusal in its own words, and a batch with nothing to
  stop said so in the server's words; (4) the person's batches still going that the page does not hold (a reload,
  another tab, a sign-in, Choose other files), or holds but whose own card offers no Stop yet, are listed from the
  server with a Stop each - in every practice where they may stop them, named when it is not the page's (`.bulk-going`,
  `[data-bulk=stopbatch]`). Five more (the lead's D621, each swept by a test): (5) one act at a time - from the press
  until its answer and its own read, every control of the view is out of use (an upload's own Stop after this file
  apart), the focus on one of them led to the status place, which says which act is sent; a request not answered in
  45 s (a file's upload, 3 minutes) is said as not known; (6) every act's outcome and its failure is said in that act's
  own words in the status place, kept in sight at the screen's foot (static where the screen is too short for it, at
  300% and 400% zoom), a control the focus moves to scrolled to above it, never under it; (7) each control follows its
  state alone - a Stop in use only while a Stop reaches what it stops, an ended batch's Stop out of use and named as it
  was drawn; (8) now (A); (9) the server records a batch's Stop and refuses its later files, the uploading page
  stopping on it. The lead's D626: (A) nothing but the person's own act changes the page's layout - a read draws
  nothing, inserts, removes, shows, hides or resizes nothing: it writes words only in places whose room was set when
  they were drawn, and nothing scrolls the page; (B) every refusal and failure of an act is said in the status place;
  (C) the server records a batch's Stop for the batch itself, whether or not a file of it is stored yet, and the going
  card tells each batch apart - its start to the minute, its practice, how many files - each Stop named by its batch.
  The lead's D629: (10) every word the page writes is in sight in full - no place scrolls within, clips, cuts or leaves
  a word to a tooltip; (11) no layout width comes from a text - every grid column can shrink to nothing, every text
  wraps; (12) of a document it uploaded the page sends nothing but its Stop, so no act of it can send a document's date
  (structural since D630); (13) every control's accessible name begins with its visible label. Swept in real Chromium
  (`tests/test_bulk_layout_browser.py`): at 320, 360, 390 and 430 px on phones, 1280x800, and 1280x800 at 300% and
  400% zoom. A member who cannot upload reads the list without its controls. Every server string is escaped.
- The document's own page and its date (the lead's D630, the owner's D566): a batch's document whose date the readings
  settled - and a single upload's whose specialty check read the date nobody typed - says on its page where the date
  came from - read from the note, the readings that agreed and the note's own
  words, or entered by a person - and is corrected there at no charge; one they could not settle (the third reading
  unsure, or a reading that could not be made) waits there, for a person who reviews in its practice, in a "Needs your
  date" card (`[data-date-card]`, which `bulk.js` draws first in the review column through the registry's part, so
  nothing a read redraws sits above it): why it waits; the date a reading suggests with the note's words, the first of
  the readings' dates to pick in one click (`[data-card=pick]`), each named by its reading and with what the pages said
  of its event - the person's own date, a whole date typed on that document's card before the page drew it anew,
  on a line of its own below the card's acts (`#needOwnLine`, kept on every card that takes a date, so nothing moves when
  it is drawn and the readings' dates keep their places), saying what it is ("You typed 11/14/2026 before this file
  changed.", `#needOwn`, `[data-chosen=own]`), put back exactly as typed by one press that leaves the focus on it - never a
  pressed suggestion, nor another document's (the lead's D813 (2)); a date box (`#needDate`) - a text box of the person's typing alone, month/day/year, a whole date
  or nothing, a number pad on a phone, nothing remembered: no picker, no default - empty on every draw (the lead's D799:
  filled with the suggestion - the third reading's unsure pick - one press sent a date the person never chose, on path
  after path of refutation rounds 10-15; the lead's D809: filled with the person's own date carried into a card the page
  drew anew, a press aimed at what stood there sent it - round 16); a chip that fills or replaces the box is never
  silent: pressed (`aria-pressed`), said in the card's live region (`#needSaid`: "Date set to ...", "Date changed from
  ... to ..."), and the date named on Code it ("Code it for ...");
  Code it (`[data-card=code]`), Don't code it (`[data-card=skip]`, never charged) and, where a reading can be made
  again, Read again (`[data-card=again]`) - each the server's own confirm, leave out or read again (POST
  /api/bulk/dates, its locks, rules, sentences and access), every control of the card out of use until it is answered,
  its outcome said whole in the card's status place (`#needStatus`), the page reading the document again once it moved
  on - a refusal because it waits for no date any more (`not_waiting`: its reading resumed, say) too, so the page shows
  it as it stands, its reading and that reading's Stop (REFUTE-13's R13-CARD-3), the refusal said where the card was
  (`[data-date-note]`, the focus on it) on every draw until the person moves on (REFUTE-14's R14-PAGE-1: it was said for
  11 ms, the colleague's date then shown "entered by a person" with nothing of the refusal); an end landing while the
  person is on another page is said where they are, its document named (the page's toast: R13-PAGE-1), ends landing
  together said together, never the first replaced unsaid (R14-PAGE-2), and a late one there promising no read the page
  does not make there (R14-PAGE-3). No read of
  the document takes the card away or changes it (a held file's poll that finds its reading resumed, say):
  a card in sight is drawn again as it was until the person's own act - the page keeps its element as it is
  (`[data-keep]`), with what is typed in part and the focus (every control of the card has an id) - and a press then
  meets the server's own answer; a page drawn anew draws the document as it stands. While the card is shown the page
  offers no other act (the lead's D652 (1); REFUTE-11's R11-CARD-1): no Stop, Resume or Retry is drawn beside it - Don't
  code it is a held file's stop - and an answer of one pressed before the card was drawn is read as a poll's, drawing
  nothing; no read draws the page beside a card but a route's and the card's own act's, whoever asks it (REFUTE-12's
  R12-CARD-1: a file made on another document, its read no poll, drew the page under the typing); a card's act in flight
  keeps the card out of use, with its words, wherever the page draws it anew (a route away and back) - its box showing
  the date being sent and the person's own date kept, and the room its late words take (REFUTE-12's R12-CARD-2,
  R12-CARD-3). While any control of the card is in use - the person may be typing - no read draws the page at all, the
  card's own act's neither (the lead's D637, enforced where `app.js` applies its reads: REFUTE-13's R13-CARD-1 - the
  act's own read drew the card anew under a correction's keys); so the card's act keeps its controls out of use until
  its own read has drawn the document as it stands, or 45 seconds have passed - in use again then, its news saying to
  reload; a read that lands later is told to it, drawing nothing - and one overtaken by a newer read told to the card
  draws what that read found (R13-PAGE-2). A card's act puts in use and writes in its own card alone - the one drawn
  anew while it goes - never a card a route drew after its answer, for the person's next act (R14-CARD-4: the first
  act's end put the second's card back in use while the second went). A card drawn anew carries only what the person typed
  - their own chip, last, on a line of its own below the card's acts, never into its box; never a pick, nor the reading's
  date, nor a date a chip filled on the card, however it came back into the box - Undo, Redo, edited back, its digits
  typed again: that chip's choice, shown pressed and sent as it (D652 (3); R11S-2; D809; D813 (2); the lead's D817 (B):
  REFUTE-17's R17-CARD-3) - on every path,
  the card drawn when its document waits again after a press refused as it waited no more included (REFUTE-15's
  R15-CARD-1). Code it with the box empty sends nothing: it says to give the date of service first - a reading's date to
  choose only where one is offered - and puts the focus in the box, after a double press too (D799; D809 (3), (4)); those
  words are cleared once met, their room kept, so nothing moves on a pick - so no date reaches the server that the person
  did not put in the box, and no draw of the card puts one there, whatever draws it under a press or when; the server
  records how the date was chosen, with the record of the press that sent it - the drawing of the card it was sent from
  and the one the date entered the box in, the time since the page last drew the card anew (none where a route drew it)
  and since a chip filled the box on that drawing (none where none did), the input of the press that click ends - every
  press heard is kept in the order it began, each with its own input, and a click takes the oldest press of its own
  pointer and uses it up, whatever it pressed, so a key refused on the page never counts for a later click, two taps
  queued behind a long task keep their own records, and a press that ends without a click (a touch turned into a scroll,
  a long press) never credits a later one (the lead's D836 (B): REFUTE-19's R19-REC-2); a held Space is one press - its
  auto-repeats begin none - and a screen reader's activation is known by the mouse's signs alone, never by a touch's or a
  pen's press still waiting (the lead's D840 (A), (B): REFUTE-20's R20-REC-1, R20-REC-3) - and its repeat flag, Code it's
  words - and refuses one whose Code it did not name its date or whose date entered the box in
  another drawing (the lead's D813 (4); D817 (C): REFUTE-17's R17-REC-1, R17-REC-2). Don't code it and Read again send the
  same record of their press, kept on their own rows and never judged (the lead's D817 (G): the quiet time's evidence sees
  every act of the card). A date later than today where the person is sends nothing either: Code it names
  none, and says the server's sentence (D813 (5)). Code it is out of a page translation's reach (`translate="no"`, the
  `notranslate` class) and its words are written only when they change - never replaced under a press with the same words
  - so a translated page sends what it names (the lead's D817 (D): REFUTE-17's R17-REC-3, R17S-1, R17-PAGEMERGE-1); and a
  press whose Code it does not name the box's date - local midnight passed since the words were written, a fill the page
  did not hear - sends nothing: Code it names the date and the card says to check it and press again, the focus in the box;
  the next press sends it (the lead's D817 (E): R17-REC-4, R17-PAGEMERGE-2). So does a press whose Code it words were
  written between its pointerdown or key and its click - an earlier click's relabel or a chip's fill - and a press that
  began before a painted frame had shown the page's last write of them (each write unpainted until the frame's
  requestAnimationFrame, then a task: behind a long task Chromium dispatches a press made before the write after it -
  the lead's D836 (A), REFUTE-19's R19-REC-1); the box's change writes nothing (D827 (A)); and nothing inside Code it
  takes a press (`pointer-events: none`), so a translator's element never swallows one unsaid (the lead's D820 (2):
  brief 7's B1, B3). The page keeps its own record of Code it's words (`data-day`, the date they name) and
  writes them only when that changes, never over what a translator put there: at a press, words that are not the page's
  own last-written words send nothing and say "Nothing was sent: something changed Code it's words - usually page
  translation - so the date could not be confirmed. Turn translation off for this site, then press Code it again." in a
  room of its own, counted in lines and fixed at the press - in the Tab order while it says them, so the keys reach and
  scroll it when a translator's longer words outgrow it, a status place heard whole (D820 (3); D827 (E); D836 (C),
  R19-PAGEMERGE-4) - its room and its Tab stop given up once the place says anything else (D840 (C), R20-PAGEMERGE-4);
  the page's own words naming another or no date keep D817 (E). When the page draws the card anew - a poll, its act's own read, after
  any refusal, another document - nothing of it has the focus: the focus lands on its note, or its heading
  (`[data-land]`; `app.js` never puts it back into a part's kept element), so a held Enter, a key's repeat or typing in
  flight acts on nothing of it (D813 (1)); and around every draw of a bulk document's page - the page's own, and a
  route's (with the point the route was pressed on: D822, below) - a chip's fill and the card's words, no
  control that fills or sends - nor the live copy's link drawn in Bring it back's place (D840 (C), R20-CARD-2) - stands
  where, or within 16 px (a finger's reach) of where, a control of another kind stood
  on the screen a moment before, measured before the page writes anything of the document: the page keeps a room
  (`[data-room]`) above the card's controls, or below what it drew in the card's place - the coding page's Stop is drawn
  away from where Code it stood, the card the reading's poll draws away from the reading's Stop - grown from what stood at
  that draw alone: from nothing where what the page draws in the card's place changed, kept while it is drawn again
  unchanged, so never taller than the screen and the controls it moves and never added up round after round; kept while
  the person stays on the page (taking no place until it is grown), the browser's scroll anchoring off there (D813 (3);
  the lead's D817 (A): REFUTE-17's R17-CARD-1, -2, -4, -5; `tests/test_redraw_browser.py` and
  `tests/test_room_browser.py` measure it at phone and desktop sizes, 200% zoom and 16 and 18 px minimum fonts, and meet
  every gesture against a redraw). After a ROUTE, the card is kept from the one control the route was pressed on - its
  point with 12 px around it, every control that fills or sends kept 16 px from that box - never from every control of
  the list that stood (the lead's D822, D827 (D): that rule drew the card's controls below the screen's foot on every
  list route), so Code it is in view after most routes. The second click of one gesture (`event.detail` > 1) is no choice on the card's four
  acts, nor on the coding page's Stop the card's act draws in its place (the house's rule, as the exports' and billing's;
  D809 (5)). A stray press on Don't code it is recoverable: a left-out document's own page draws Bring it back in the
  card's place (`[data-card=back]`), below the room and kept away from where another kind stood, for a person who
  reviews in its open practice, durably - no time limit, no finish - and, while its file stands as another live document
  of the practice's, that document's link instead ("Open the other document", for any reader: a bring-back would be
  refused as a duplicate - the lead's D836 (C), R19-PAGEMERGE-2 - its sentence the progress message's alone, said once:
  D840 (C), R20-PAGEMERGE-3); it reopens the card with its box EMPTY (the readings'
  dates offered again, never filled), never codes, and a file held for a paused reading comes back stopped, read again
  only at the person's own Read again (the lead's D820 Q2); a stray press on a page's Stop stays what it was on release
  4.2: recoverable (Resume). `tests/test_empty_box_browser.py` meets every path that can put Code it under a pointer, a
  finger or the focus - a route from the list, the card's own read, a poll, a hold released, online again, another tab,
  an export ending, a failure, a session warning closing, a dialog's second opening, the card drawn after its press was
  refused as it waited no more, and the card drawn anew by the page after a press refused as it waits no more or as
  changed with a date typed or picked (D809) - with a double click, two quick taps, a slow second press, a press aimed at
  what stood there, a held key and a later press, at 16 and 18 px minimum fonts too: nothing is sent unless the person
  picked or typed a date on that card, and a date a chip put in the box is said and named on Code it. Every place a read or a late answer writes in keeps its room in lines (lh), so the room
  grows with the text at any minimum font size (R11-CARD-2) - each holding its longest words at an 18 or 20 px minimum
  font where the page's own sweeps reach: a going batch's counts two lines at every width (R13-PAGE-3), a card under
  380 px wide its news three lines and its late words six (R13-PAGE-4). One document at a time, never a
  list: the documents list filters to them (Need your date). These hooks are drawn
  by `bulk.js` at run time (its markup is run by `tests/frontend/bulk.test.cjs`) and no walk uses them, so they are not
  part of section 8's contract, which `tests/test_frontend.py` holds to the pages `app.js` and the templates draw.
- Processing: the page polls the encounter; the member may leave and come back. Stop, Resume and Retry appear only when
  the server offers them (`progress.can_stop`, `can_resume`, `can_retry`).
- Questions: answering sends every answer at once and starts a new round, which reads the document again with every
  answer so far.
- Release 3, answers found in the document (R3-16; D-F-33, D-F-35, D-X-66, D-X-73): under a question, "Found in the
  document" with each passage as a button that opens its page and marks its words, then "The coding review read this
  as: ..." apart, and Use / Not right, neither pre-selected; "Not found in the document."; for a conflict with at least
  two located passages that all fit an answer, "The document says different things:" with each passage as an option,
  then "Not documented" and "Other" (his own words) - one passage only is shown as help, never as an option. His answer
  box is never pre-filled. "Use all found answers" names each accepted one. Earlier answers keep Change and Not right on
  a found answer while no job runs, a withdrawn one says "Withdrawn by CPT Studio on {date}. Answer this question
  yourself.", a chosen one is labelled "Chosen between passages that say different things". "Send changes" sends a
  change, a Not right or a corrected date with no typed answer, beside the earlier answers and the date, whenever no job
  runs and one waits. A Use refused by the operator's hold says "Answers found in the document are paused; answer the
  question yourself." and keeps saying it across the page's reload. The automatic round's banner: "This coding review
  used {n} answers found in the document. You can change any of them below.", n the round's own count of the answers it
  was coded with (`round.found_used`), a withdrawn one included; the progress step "Looking for answers in the
  document".
- Release 3, diagnoses and the date of service (R3-16; D-X-54, the lead's U-Q1): a round's diagnoses are shown by the
  round's own ICD-10 mode, fixed when the round was made, with their pointers on each code line and the official list's
  note; they are decided as codes are, with the diagnosis attestation. Once ICD-10 is turned off for the workspace, a
  round coded with it on keeps showing them, with their decision buttons, and keeps its corrected date, so the document
  can always be finished; the setting in force governs only the rounds made from then on (decisions-3's U-Q1), and with
  it the date's correction, which goes into the next round. "Correct the date of service" is offered to an owner
  or a reviewer with ICD-10 on, on a document with a coding round (never an earlier review), while no job runs; the
  corrected date reads "Date of service corrected by {who} on
  {date}: {corrected} ({how}: {typed})." - {how} "entered at upload", "read from the note" or, on a
  batch file's card, "entered by a person" (`date_read.source`), as the reports and the operator console say it
  (REFUTE-12's R12-MERGE-3, REFUTE-13's R13-MERGE-2). The lists show the document with its corrected date, sort it by
  that and find it by that.
- Decisions: Approve opens the review dialog with the attestation; Reject asks for an optional note; Undo revokes. A
  decision is made on a line and names the round the page shows (`{round, line, code, action, acknowledgement,
  note}`); an Undo also names the decision it undoes (`decision`: the id the page shows for it), and a row whose
  decision has no id offers no Undo. What a dialog's act names - the document, the round, the line, its code - is fixed
  when the dialog opens, and leaving the document closes it, as it does a box that asks for a confirmation: nothing it
  asked for is done. Two lines can be decided at once: an answer closes, frees
  and writes into the dialog only while it names the same decision (document, coding review, line, code and action),
  opened again meanwhile or not, and a refusal whose dialog is gone is said by the toast, its code first. One opened
  again closes on the act's record only where the page, read again, shows the line decided.
  When the server answers 409 (the coding review or the decision changed), the dialog closes, the page says nothing was
  recorded and reads the document again - nothing is sent twice. A download refused the same way (409 with no blockers)
  closes the export dialog and reads the document
  again; a refusal with blockers stays in the dialog. The export dialog opened again while that read runs says "This
  coding review has changed. The page is loading the latest; the downloads are offered again once it has." and offers
  nothing; once the read has ended it is drawn as opened on the read the page then has, so its download names the latest
  round. The refused download's own guard is released first, so no other choice waits on that read.
- An addendum signed to the dictated note a document was made of (ruling DA-18) is read by no coding review until a person
  has the note coded again with it, so the page says it wherever the document's codes are met, and refuses nothing for it.
  {when} is Dictation Studio's own stamp, a date and a time with its zone. The heading's notice (`p#addendaNotice`, with the addenda's files) and, first in `#reviewPages`,
  which describes it, the review dialog: "An addendum to this document was signed on {when}. The codes on this page are made
  without it." Where there is no code: "The coding review is made without it.", and no second sentence where the coding
  failed or was stopped. The word that an act was recorded names besides, for 12 s, each addendum the act's own dialog did
  not name when it was opened - or, of an act without a dialog, the page it was pressed on. A document's row, in every
  list: "Addendum signed {when}", drawn by the stylesheet from `data-addendum` as the upload time is from `data-uploaded`,
  so no search reads it. The Overview's `#addendaSince`, before `#finishedSince` and drawn as it is, asked for where the
  shell has `#signedNav`: how many documents have an addendum signed in the last {n} days, the newest five and when each was
  signed; nothing when there is none. It looks back seven days, or as many whole days as reach the member's newest sign-in
  that old, so each is told of for seven days from their first sign-in after it was signed. Both notices open
  the others they were given ("and 4 more") in a `<details>` beside their `role="status"`, never in it, or all would be
  spoken at once; what is beyond those is a number, for the addenda with a link to `/signed/`. The export dialog of a
  dictated note reads the document again as it opens, so a report made before an addendum is not handed out as the current
  one. The line of an earlier download of such a document: "made before a later decision, coding review or addendum".
- The note is coded again with its addenda (ruling DA-18) on the button in `p#addendaNotice`, drawn where the server offers
  it (`document.can_code_addenda`): "Code again with the addendum" - "the addenda" where there are more, those it was coded
  with before among them, for all are read. The confirm box comes first: what the new review reads, that these codes and the
  decisions on them leave the page when it starts, how many of them are approved, and that answers typed and not sent are
  lost, where there are any. It sends the round and the addenda the page showed as the box opened; a refusal is said in the
  server's words, and after a 409 the document is read again. The review
  it starts is told as "Coding review 2, with the addendum" - one after it says what started it, as ever -, and a notice of
  its own (`p#addendaCoded`, above the other) says that the review is made from the note and its addendum, with when it was
  signed and its files. An addendum signed later is told of below it, with the button again.
- Downloads: while the server makes the file, every option of the export dialog waits (disabled), the chosen one says
  so ("Preparing PDF…" on a PDF button, with `aria-busy`) and `#exportStatus` says the file is being prepared. Only the
  server's 201 makes the page say the file is ready ("Your PDF is ready. Downloading <filename>.") and start the
  download; the options wait until the download has ended, then come back, and once the page has read the document
  again the dialog lists the new file under "Earlier downloads". A refusal with blockers, or a PDF that could not be made (503, "The PDF could not be made.
  Nothing was saved. Try again."), shows the server's sentence in `#exportError` and gives the options back for a
  retry (a notice instead when the dialog was closed meanwhile); nothing is said to be ready and nothing is downloaded.
  The dialog opened again while a file is being made or downloads says so, its options waiting until the download
  has ended: on the file's own document that it is being prepared, or ready and downloading; on another document
  "Another download is still on its way. Wait a moment, then choose again."
- One gesture makes one file: the second click of a double click (`event.detail` > 1) is not a choice, and once a file
  is made its option waits (disabled) for at least a second and until the dialog has been drawn from the document read
  again; then it is offered again, with the focus back on it when nothing else holds the focus.
- An open export dialog follows every read of its document (the poll, the read after an act or a download) while the
  read is of the round it was opened on: an approval recorded or the round finishing changes its options and its status
  at once. A read that lands while a file is being made leaves the dialog as it is until the file is made; a status that
  says a file was just made keeps saying it; a read that changes nothing in the dialog writes nothing to it. Reads are
  applied in the order the page asked for them: one that answers after a later read was shown changes nothing, and its
  failure says nothing.

## 7. The customer encounter contract

[`API.md`](API.md), `GET /api/encounters/<id>`: every key listed there, nothing else; `ops/verification/customer-contract.json`
is the machine-readable copy.

## 8. DOM contract (the walk depends on these exact hooks)

The encounter view has two columns.

Left, the document:
- `#documentViewer[data-view-url]` - the viewer of `document.view_url`, which keeps that address in `data-view-url`. For a
  PDF (or a Word document's converted PDF) it is a scrolling region (`div.pdf-viewer[role=region]`) the page draws the
  PDF's pages in with the pinned PDF library: every page as `.pdf-page[data-page]`, fitted to the region's width at the
  zoom chosen, drawn only near the visible area (the others are placeholders of their size) and redrawn when the width,
  the zoom or the screen's pixel ratio changes, each with its canvas and a transparent, selectable text layer
  (`.pdf-text`; an overprint copy's span is `span[data-overprint="1"]`). The toolbar holds `#viewerPage` ("Page N of M")
  and, once the pages are drawn, the zoom `#viewerZoom` (`button[data-zoom=out|in|fit]`, "Zoom out", "Zoom in", "Fit
  width", and the level `#zoomLevel`, "100%"), then the file name (`.viewer-name`, its full text also its `title`): at
  least 12 characters wide (all of it where it is shorter), and where the toolbar cannot hold it beside the page and the
  zoom it takes a row of its own. Where the library cannot run or cannot draw the document, the browser's own viewer is
  framed in the region instead (`[data-mode=frame]`, `data-fallback` saying why). For a text it is an
  iframe of the text. Under it, `#viewerMark` (`role=status`, polite) says what choosing a quote marked; under that, the
  note that a PDF is a Word document's converted PDF; then `#downloadOriginal` ("Download original") for an upload.
- `#quotesPanel` ("Quoted passages") - every quote of every line as `button.quote[data-code][data-line][data-page]`;
  choosing one (or a row's own quote) opens its page and marks its words there (below). The chosen button stays
  selected (`.selected`, `aria-current`) until another is chosen.

Right, top to bottom:
- `section.progress-panel[data-phase]` - the steps `.progress-step[data-step=reading|checking|finished][data-state]`
  (Reading, Checking, Finished; states done, active, waiting, failed, stopped) and the Stop, Resume and Retry buttons
  when offered. Phase titles: Waiting to start, Reading your document, Checking the codes a second time, Coding review
  finished, The coding review could not finish, The coding review was stopped.
- `section#questionsPanel` ("Questions for you") - one `.question-row[data-question]` per question with a labelled
  `<textarea>`, and `#sendAnswers`. The doctor who dictated and signed the note reads above them that an answer can also go
  into the record of the note, with a link that begins an addendum to it (`document.own_note`; ruling DA-18).
- `ol#codesList > li.code-row[data-line][data-code][data-status]` (id `code-<line>`; one row per line, so two lines of
  one code are two rows) - `.code-number`, `.code-units` ("1 unit", "2 units", "0 units" as the coding review wrote it,
  or "Units not given" when it gave none), `.code-modifiers` ("No modifier" for none, "Modifier XS", "Modifiers 25, 59",
  or "Modifiers not given"), the status badge `.status`, `.code-reason`, `.code-check` (the second check's verdict and
  reason), `.code-quotes`, and only the buttons `allowed_actions` names, as
  `button[data-decision][data-code][data-line]` (id `act-<line>-<action>`; Approve, Reject, Undo). A row the page cannot
  name by its line is shown but offers no decision.
- `section#notesPanel` ("Documentation notes": the coding review's notes about the documentation, then each comment of
  the second check that could not be tied to one line) and the export button, `button[data-action=export]` ("Download"),
  offered whenever a draft or the approved codes can be made or an earlier download exists.
- Release 3 (R3-16; the hooks lane M's walk drives): `section#diagnosesSection` ("Diagnoses (ICD-10-CM)"), after the
  codes and never inside `ol#codesList` (the walk counts that list against `codes.length`), its rows
  `ol.diagnoses-list > li.code-row[data-line=D<n>|E<n>]` with the codes' decision buttons; on a code row,
  `p.code-pointers` ("Diagnoses: A K63.5 · B Z12.11", "Second check suggests: ..."); `section.date-panel` with
  `button[data-action=correct-date]` and, once opened, `input#correctDate`; under a question, `.found-box` with each
  passage a `button.code-quote[data-quote][data-view-page]`, `.found-reading`, the picks `button[data-found-pick=use|
  reject][data-question]` (`aria-pressed`, neither pressed at first) and, for a conflict, `input[data-found-choice]`
  radios; `button[data-action=use-all]`; in `section#answersPanel`, `button[data-answer-change]` and
  `button[data-answer-reject]`; `button[data-action=send-changes]` beside the earlier answers and the date;
  `p.found-banner` for the automatic round. The progress panel's phase `answering` reads "Looking for answers in the
  document".

Status badges: Ready for approval (green), Needs your answer (amber), Needs your review (amber outline), Not supported
(gray); once decided, Approved (green) or Rejected (gray).

The review dialog: `#reviewDialog` with `#reviewLine` (the line's units and modifiers), `#reviewAcknowledgement` (the
label holding the checkbox `#reviewAckBox` and the session's `acknowledgement`, which the member confirms by ticking
it), `#reviewNote` and `#saveReview` (enabled once the box is ticked). The upload dialog: `#uploadDialog` with
`#uploadFile`, `#pasteText`, `#serviceDate`, `#insurance`, `#syntheticAttestation` and `#startReview`. The export
dialog: `#exportDialog`, its copy presenting the PDF as the report for the doctor;
`#exportStatus` (`role=status`: what can be downloaded, then the file being prepared and made); `#exportOptions` with
one `.export-group` per kind - "Draft report" and "Approved report" - each holding its PDF,
`button.button.primary.export-pdf[data-export-kind][data-export-fmt=pdf]` ("Download PDF", full width; "Preparing
PDF…" with `aria-busy` while it is made; named "Download PDF (draft report)" or "Download PDF (approved report)" by
`aria-label`, the words shown first, so the two are told apart by name), described by the `p.export-pdf-note` under it
(draft: every code with its status, any saved decision, the evidence and what still needs a decision; approved: only
approved codes, with who approved them and when); the approved group also holds its Excel file (D437),
`button.button.secondary.export-xlsx[data-export-kind=approved][data-export-fmt=xlsx]` ("Download Excel", full width;
"Preparing Excel…" with `aria-busy` while it is made; named "Download Excel (approved report)"), described by
`p.export-pdf-note#exportXlsxNote` ("The same approved codes as the PDF, in a spreadsheet (.xlsx)."), enabled exactly
when the approved PDF is - the draft group never has one;
for the approved group, why it waits (`.export-blockers`, one list under both). A group's PDF is enabled by the readiness
(`readiness.draft`, `readiness.approved`); each `.export-group` is a `role=group` named by its label
(`aria-labelledby`). The draft's line says what it holds, saved decisions included (a draft holds the decisions saved so
far, approvals among them). Downloads made earlier are listed under "Earlier downloads"
(`.report-list .report-item`: the file's link, then its kind, format - PDF, Excel, or the CSV or TXT of earlier
releases - and time); `#exportError` (`role=alert`) holds the server's sentence when a download is refused.

### Marking a quoted passage (the owner's direction of 2026-11-20, DECISIONS D368)

The one statement of the rule; the code is `locateQuote` and `pageText` (PDF) and `findPassages` (text) in
`studio/static/studio/app.js`, and the docs elsewhere point here. The walk's own judge (section 9) states the same rule
apart from the page script.

- **A page's text** is its text items as the PDF library reads them, joined in order, with three steps: an item drawn
  again over an earlier one to look bold is an overprint copy and is left out (R1: its string, after NFKC, holds a
  character that is not white space and is the string of an earlier item of the page - any earlier item; the two items'
  font heights, `hypot(transform[2], transform[3])`, agree within 1%; and its origin lies within max(1, 0.2 x its font
  height) PDF units of that item's origin, in a straight line); a line break follows every item the library ends a line
  with (`hasEOL`); and Unicode format characters (`\p{Cf}`) are dropped, as the library already drops them. An overprint
  copy is never marked, and its span in the text layer says so (`data-overprint="1"`). Finding the copies costs time in
  proportion to the page's items (a page of 20,000 items is prepared in about 0.2 seconds).
- **A quote is located by its own characters only** in that text: white space is ignored entirely, format characters are
  dropped and Unicode NFKC applies, on both sides, and a match is exact-case first, case-blind only where there is no
  exact-case occurrence, and always of whole characters (`Intl.Segmenter` grapheme clusters, joined again wherever NFKC
  combines two of them, so that NFKC of the page's text is exactly its characters' NFKC). No fuzzy or nearest match, no
  word list: nothing in the rule reads what the words mean, only Unicode character classes, NFKC and the items' geometry.
- **Word edges.** At each end of a match a word edge is asked for, in this order, read in the page's text above (copies
  left out, line breaks in) as the page writes it, not after NFKC:
  1. *Separate drawings* (R2b). Where the match's end lies between the last character of one item and the first
     character of the next item that gives a character, with nothing between them, that end is an edge - unless the next
     item visibly continues the first: both have a finite transform and a width above 0, their font heights agree within
     5%, and the next one's origin lies at the first one's end (along the first one's text direction within 0.25 x its
     font height of its width, across it within 0.1 x its height; the library gives the width as the advance along the
     text, rotated or not). So a footnote marker raised or smaller and glued to a word, the jump back of fake bold and an
     overstrike glued after a line's end are edges, while a word drawn in two fonts ("pain" then a bold "less") stays one
     word. An item with no such geometry meets an edge on each side.
  2. *Letters and digits* (R2, R2c). Otherwise, where the quote's character at that end is a letter or a digit
     (`\p{L}`, `\p{N}`), the page's code point beside the match must not be a letter, a digit or a combining mark
     (`\p{L}`, `\p{N}`, `\p{M}`); the start and the end of a page are edges. A Han ideograph (`\p{Ideographic}`) or a
     hiragana character is a word of its own, as Unicode's default word boundaries (UAX #29) have it: it never joins a
     word on the page and never asks for an edge in the quote; katakana stays a word part. So "pain" is not counted inside
     "painless", nor "polyp" inside "polypectomy", while "糖尿病" is found in running Chinese text.
  3. *Numbers* (R2a). Then a number's own separator keeps its digits in one word (UAX #29 WB11, WB12): the 21 code points
     Unicode 16.0 calls MidNum, MidNumLet or Single_Quote (U+0027 U+002C U+002E U+003B U+037E U+0589 U+060C U+060D U+066C
     U+07F8 U+2018 U+2019 U+2024 U+2044 U+FE50 U+FE52 U+FE54 U+FF07 U+FF0C U+FF0E U+FF1B) between two digits (`\p{Nd}`). A
     match is turned away where the quote begins with a digit and the page has a separator and a digit before it, where
     the quote begins with a separator and a digit and the page has a digit before it, and the same at the end. So "1 cm"
     is not counted inside "2.1 cm", "500 mL" inside "1,500 mL", "Hemoglobin 12" inside "12.5", nor "2." inside "2.5 mg",
     while the list number "1." is found and "1990" in "1990's". The quote's characters are asked as folded (NFKC), the
     page's as written; reading stops at an edge of step 1.
  White space inside the quote stays ignored, so a quote whose words the page runs together into one whole word ("not
  able" for "notable") is still found. A place turned away is passed over by one character only, so a word right after
  it is still found.
- **Pages.** It is looked for on the quote's page. Only where it is not there, on that page and the next joined, keeping
  only a passage that starts on the quote's page and runs onto the next (the marked part on each page is shown; the edges
  are read on each page; a character never spans two pages). Nothing is ever marked on another page; a quote found only on another page is not marked. A
  quote with no page is looked for on every page, and its pages are named. Each page's prepared text is made once per
  document and reused; a quote with no page reads and prepares the pages in slices, so the page never stops answering
  for long.
- **What the matcher marks is whole characters of the text as the library reads it**, which is not always the text as
  drawn: two letters a PDF declares for one drawn ligature are two characters (only the word-edge rule keeps a mark from
  beginning or ending between them), and a spacing accent drawn over a letter is a character of its own (the letter can
  be marked without it). A letter keeps a combining accent the PDF draws as an item of its own.
- **Marks and notes.** Every occurrence found is marked (`mark.pdf-mark[data-occurrence]`, role mark, around exactly the
  matched characters of the text layer, in the page's lime beneath the drawing) and counted in the note: "Marked on page
  2.", "These words appear 2 times on page 1. Each is marked.", "Marked on page 1, continuing onto page 2." Where nothing
  is found (and no place was given: the next point), nothing is marked and the page still opens: "These exact words are
  not in the searchable words of page N, so nothing is marked. Page N is shown." (with no page: "... of this document, so
  nothing is marked."); where the
  quote's page has no searchable text at all (no character after folding, copies left out, whatever the next page
  holds): "Page N has no words that can be searched, so nothing is marked. Page N is shown." - and, release 4.6
  (R46-6, settlement 1.l), where the document's own page check (`document.page_check`) warns of that page, why: "Page
  N's words are an image that cannot be searched, ..." (a `drawn_text` warning) or "Page N is a scan or photo of a page
  that cannot be searched, ..." (a `picture` warning), never a guess made in the page (with no page, where the whole
  document has none: "This document has no words that can be searched, so nothing is marked."). Never a partial
  match.
- **A quote the page's text does not hold, placed by the second reading** (release 5.1, R51-3 and R51-4; the code is
  `isPlace`, `placeQuote` and `placeBox`). A scan, or words drawn as an image, gives the matcher nothing to find. Where the
  quote's exact words are not found and the second reading of the page image gave the quote's place
  (`page_note.places`, beside a read that found the quote: left, top, right, bottom in whole thousandths of the page as
  shown, from its top left corner, at most half the page tall or a tenth of it wide; anything else is no place), a box is
  painted there, on the quote's own page and no other: 4
  thousandths wider on each side, inside the page, a light fill under the drawing with an outline, so it covers no word.
  It takes no pointer and is hidden from assistive technology; the note says it, and whose the mark is: "Marked on page
  N, where the second reading of the page image found this quote. The mark is that reading's, not a match to the file."
  `data-mark-status` is `placed`. Words that are found keep their marks, whatever place came with them; without a place,
  and in the browser's own viewer, nothing changes. The box stays, goes, is painted again and is scrolled to as the marks
  are (the next point).
- The mark stays until another quote is chosen or the document changes (a newer coding review clears it with the
  passage chosen); it is painted again whenever its page is drawn again (a new width or zoom, scrolled back into view),
  and a read of the document that only changes the codes never reloads the viewer. A read that names another stored
  conversion of a Word document does (`document.view_conversion`, integrated refutation round 1, viewer-0: a later round
  that converts the file again serves another PDF at the same address); the viewer is drawn afresh, its kept copy asked
  for with its tag (304 the same bytes, 200 new ones), so a round's codes are never shown beside another round's
  conversion. A later round that reads back the same stored conversion (a clean Word file's answers or retry round)
  names the same one, so the viewer, its zoom and the member's place in it stay (integrated refutation round 2,
  viewer-1). When
  another quote is chosen, what was shown of the one before goes at once, before anything is waited on - its marks on
  every drawn page, the viewer's mark
  state and the note - and nothing of it is painted on a page drawn while the new quote's pages are read; a quote whose
  pages are already read is shown in the same moment. Scrolling to it respects `prefers-reduced-motion`; where the pages
  are wider than the viewer (a zoom above fit width), the first mark is brought into view across too (by the least
  distance that shows all of it with a 12 px gap, or with its start 12 px from the viewer's start where it is wider than
  the viewer). A zoom, a new width or a new pixel ratio while the view is still moving to a quote, or before its page is
  drawn, keeps the quote: the view is sent to it again. The member's own scrolling (a wheel, a touch, a scroll key, a
  pointer on the viewer) ends that, so nothing moves the view later unasked.
- **Zoom.** "Zoom out", "Zoom in" and "Fit width" step through 75%, 100% (the page fitted to the viewer's width), 125%,
  150%, 200% and 300%; a page wider than the viewer scrolls across inside it, the page at the top of the view stays at
  the top, and the text layer and the marks follow at every step. A new width keeps the zoom (relative to the new fitted
  width); a step that can go no further is `aria-disabled`, so the focus stays on it.
- **The browser's own viewer.** Where the PDF is not drawn in the page, the browser's own viewer is framed instead and a
  quote opens its page there: a quote on another page than the frame was opened at gets a new frame at `#page=N` (the
  browser's viewer opens the page only as its frame loads); the same page, or no page, keeps the frame. Nothing is
  marked, and the note says why, then the quote's page, never what the frame shows: "Marking needs a newer browser. The
  quote is on page N." where this browser lacks what marking needs (`pdfCapable`); "The marking tool did not work here,
  so nothing is marked. The quote is on page N." where the library or its worker does not load or start, or has not
  within 20 seconds, or its worker fails once started, or, once the document has opened, the library has not answered
  for 20 seconds while the viewer waits on it; "This document cannot be drawn here, so nothing is marked. The quote is on
  page N." where the library refuses the document, finds no page in it, or fails on a page's drawing or text; "The
  document took too long to load here, so nothing is marked. The quote is on page N." where the download stops moving
  for 20 seconds before the document opens (that timer stops once it has opened); "The document could not be downloaded
  for marking, so nothing is marked. The quote is on page N." where the download fails (an answer that is not 2xx, a
  fetch that fails, a body that breaks off). With no page, the reason sentence alone. The viewer keeps the reason on
  `#documentViewer` (`data-fallback`: `browser`, `library`, `document`, `slow` or `download`), and the note names the
  page of the quote being chosen. The time limits count only the time the page is visible (a hidden tab draws nothing),
  except the stalled download's 20 seconds, which run from the last data received whether the page is visible or not.
  A library that failed or timed out, or whose worker failed, is tried again for the next document opened, at fresh
  addresses (`?attempt=2`, `3`, ..., for the module and its worker: the browser remembers a module that failed to load, by
  its address, for the life of the page); the document that failed stays framed.
- **The viewer's own worker, download and watchdog.** The viewer starts the library's worker itself (a module worker at
  the worker's address), waits for the worker to say it is ready, and only then hands it to the library as its port, so
  the library never starts a worker of its own or its stand-in on the page's thread; closing the document ends the
  worker (a worker made ready ahead, holding no document, becomes the next document's own: release 2 below). The viewer
  downloads the view address itself (same origin, the browser's default credentials), chunk by chunk (each chunk
  restarts the stalled download's timer), into one array it gives the library; an abort (the viewer closed, or framed
  for another reason) rejects as a failure does. The download is the page's own request whatever drew the viewer, a
  poll's redraw included, so it is marked a poll (`X-CPT-Poll: 1`): never the member's activity, since the member's own
  act that opened the document has counted already (refutation r2, finding 18), and a frame's load (the browser's own
  viewer) is never counted by the server either (`studio.sessions.automatic`). Once the document has opened, one watchdog per viewer watches every wait on the
  library (the pages fetched, a page drawn, a page's text read, a text layer rendered): a wait is given up only when the
  library has not answered for 20 seconds of visible time, counted from the later of its last answer and the start of the
  wait, where an answer is any message from the viewer's worker or any of these waits settling. So a scan whose pages
  take long to decode (JPEG 2000 above all), with the worker busy on other pages, is waited for and marked, while a
  worker that has stopped still gives the library's note about 20 seconds later. A page released from the view is no
  longer waited on.
- **Browsers that mark** (measured in Chromium only, with each candidate built-in deleted in the page and in the
  library's worker before the library loaded - its `typeof` read before and after, so a deletion that did not apply
  could not pass - then the preview's PDFs and the walk's gi-02 opened and every quote chosen; Firefox and Safari were
  not run, and their versions are MDN's browser-compat-data for what the measurement found needed): Chrome and Edge
  119+, Firefox 125+ (so ESR 128 and 140, not 115), Safari 17.4+ on macOS, iOS
  and iPadOS, Samsung Internet 25+. The floor is set by what the legacy library calls with no stand-in
  (`Promise.withResolvers`, `ArrayBuffer.prototype.transferToFixedLength`, `Array.prototype.at`; `structuredClone` and
  `Object.hasOwn` on paths the test documents did not take) and by the matcher's `Intl.Segmenter` (Firefox 125). The
  legacy build puts back itself, when missing, what else it calls (each seen present again once it had run, and with
  each one deleted the documents drew and marked exactly as before): Map and WeakMap
  `getOrInsert` and `getOrInsertComputed`, `Math.sumPrecise`, `Promise.try`, Uint8Array `fromBase64`, `toBase64`,
  `toHex`, `setFromBase64` and `setFromHex`, `Iterator` with its `map`, `filter`, `toArray`, `flatMap`, `forEach`,
  `some`, `every` and `find`, the seven new Set methods, `URL.parse`, and Response and Blob `bytes()`; it does not put
  back `Uint8Array.fromHex`, `Iterator.from`, `Iterator.prototype.reduce`, `Array.prototype.findLast` and
  `findLastIndex` or `Float16Array`, which the documents never needed (the library does not call them on the viewer's
  paths, or tests for them first). Older browsers get the browser's own viewer and the newer-browser note, without
  downloading the library.
- **Drawing.** The pages near the view are drawn one at a time, the page a quote waits to be shown on first, and none is
  started while the view scrolls: the library's worker decodes one page's images at a time and answers as each page is
  done, a page only passed by a continuous scroll is never decoded, and a page asked for at a new size while it is
  drawn finishes and is then drawn again from what was decoded. Pages away from the view are released and the library lets go of what
  it decoded to draw them (a 40-page 300 dpi scan scrolled to the end and back stays near 300 MB, against 1.5 GB before); a change of the screen's
  pixel ratio with no change of size redraws the canvases at the new ratio; in forced colours (Windows contrast themes)
  the drawn page keeps its own white ground, so it stays legible and the mark visible, while the note and the page label
  keep the forced colours; in the desktop layout the quoted passages keep their approved share of the column (at most
  36%), however long the document.
- A text document keeps its own rule (`findPassages`, as `findPassage`: runs of white space count as one space, exact
  case before case-blind, no word edges): every occurrence is marked inside the text's frame (marked, not selected: the
  marks stay while a selection would not) and the note says how many, or that the exact words could not be found. The
  frame is searched only when it holds the document (`frameHolds`): its current document must have had its own load,
  be readable, answered 200 where the browser tells the answer, and of the document's exact size (`document.size`)
  where the browser tells a positive body size. Each load of the frame paints the chosen quote again, so the marks and
  the note follow what the frame holds (a reload from the frame's own menu included), and a quote chosen while the
  frame loads clears the earlier note until that load. Otherwise - the edge's own "temporarily unavailable" page while
  the app restarts, which the frame shows, or an answer the frame refuses to show - nothing is searched,
  `data-mark-status` is `unavailable` with `data-fallback="download"`, and the note is the 'download' sentence ("The
  document could not be downloaded for marking, so nothing is marked."). The walk fails such a reading.
- It reads no meaning, adds no word list or code rule, and never holds or changes a code (owner condition D358). The
  viewer keeps what it marked on `#documentViewer` (`data-marked`, `data-mark-status`, `data-mark-pages`,
  `data-mark-count`) for the walk.
- The library runs with no eval, no WebAssembly (so the policy needs neither `'unsafe-eval'` nor `'wasm-unsafe-eval'`:
  JPEG 2000 and JBIG2 images use its plain-JavaScript decoders, colour profiles fall back to the device colour spaces),
  no document scripting, no XFA and no layer of links or form fields (form fields' appearances are drawn on the page); it
  is given only the bytes the viewer downloaded from the same-origin view address, and parses them in the viewer's own
  worker. The one place each legacy file could build a function from a string is
  core-js's lookup of the global object, `Function("return this")`, reached only where `globalThis`, `window`, `self`
  and `global` are all missing (never in a browser), and the policy would refuse it anyway; `tests/test_frontend.py`
  allows that occurrence by its exact bytes.
- The text layer is placed by the page's own CSS: `position:absolute; inset:0` over the page, and each span's font size
  and transform computed (`calc()`, `var()`) from the custom properties and percentage offsets the library writes inline.
  The library's CSS `round()` sizes for the layer, which Chrome and Edge before 125 ignore, are not needed (measured: the
  marks do not move without them). What a browser at the floor may lack only changes looks, never a mark:
  `scrollbar-gutter` (Safari before 18.2), `overscroll-behavior`, `color-mix()` in the selection colour,
  `forced-color-adjust`.

**Known limits** (recorded, not defects):
- Only pages near the visible area are drawn, so only their text is in the page: a screen reader reads the text of the
  pages near the view, not of the whole document at once (the marked words are role mark on the drawn page), and the
  browser's find in page (Ctrl+F) sees only the drawn pages' text, so its "no match" says nothing of the other pages;
  "Download original" opens the whole document where its own viewer searches every page.
- A copy the library joins to the text beside it is no item of its own, so it is not found as an overprint copy: fake
  bold drawn inside a line in the line's own font, or a line-printer overstrike where only the bold part is drawn again.
  Those words then read twice: a quote of just those words is counted at two places in one spot, and a passage that runs
  across them is not found. The same holds for a copy the library splits into items otherwise than its original. A
  browser's print of text with a CSS text shadow (even an invisible one) draws the shadow as such a copy.
- Thai, Lao, Khmer and Myanmar are written without spaces between words, and their letters are word parts, so a run of
  them reads as one word and a quote inside such a run is not found. Katakana is a word part too, so it joins Latin
  letters and digits written against it (CTスキャン, 5ミリ): a quote that starts or ends where they meet is not found.
- A single page whose images take more than 20 seconds to decode, with no other answer from the library meanwhile, is
  taken as the marking tool not working.
- On a dark fill the highlight is faint: the drawing is multiplied over the mark like a highlighter, so a dark band
  darkens the lime with it (white text on a dark band shows the mark mainly as a tint of the glyphs).
- Words the page shows as an image (a scanned page) or drawn by a form field's appearance are not in the searchable
  text: a page with no searchable text says so (and why, where the document's page check warns of that page: release
  4.6); a page with some text says the exact words are not in its searchable words.
- A quote with no page on a very long PDF reads and prepares every page once (in slices: no main-thread task above about
  60 ms measured at 100, 300 and 600 pages); the coding review's PDF limit of 600 pages bounds it.
- Text documents: the case-blind fallback lowers one UTF-16 unit at a time, so case that depends on context (a Greek
  final sigma) or astral letters (Deseret) is not matched case-blind; quotes are cited from the document, so the
  exact-case match normally comes first.

Recorded in round 6 under the stop rule (D381: a wrong mark or a false message that a normal document and a cited
sentence can bring about is repaired; the rest is recorded here):
- A page printed by a web browser (Chrome or Edge "Save as PDF") is searched in the order the browser drew it, which is
  not always reading order: floated labels are drawn before the rest of the page, and text the page moves or makes
  translucent (superscripts and subscripts as the common web style sheets set them, `position: relative` badges,
  translucent or transformed spans) after it. A quote that runs across such text is not found (the note says the words
  are not in the page's searchable text; the browser's own find does not find them there either), and a count can leave
  out an occurrence that runs across it.
- A superscript or subscript digit written as a character (¹ ² ³ ₂), not drawn raised or smaller, is a word part like
  any digit: a quote that ends or starts right at one (a footnote marker typed after a word) is not found, and an
  occurrence glued to one is not counted. A quote that includes it is found.
- In letter-spaced text (a gap of about a tenth of the font size or more between letters, as some web styles space out
  capitals) the library writes a space between every two letters, so R2 and R2a see no word or number edge inside it: a
  quote that starts or ends inside such a word or number is marked inside it ("2.5 mg" inside a spaced "12.5 MG") and
  counted at each spaced copy. Whole words and sentences are not affected.
- Where a browser slants a font that has no italic face, R2b measures across the slanted letters, so an italic run
  that ends inside a word ("<i>polyp</i>ectomy") is an edge there and "polyp" is counted inside "polypectomy";
  italic set from inside a word ("polyp<i>ectomy</i>") is read with a line break before the italic run, so each part
  is found alone. Whole italic words are not affected.
- The word edges are R2's, not Unicode's word boundaries: the Arabic decimal separator (٫) is not a number separator, an
  underscore is an edge (Unicode joins words across it), and a letter drawn at another size (a drop cap) is an edge. A
  quote that begins with a number separator, a space and a digit right after a digit on the page (", 4.0") is turned
  away; no cited sentence has that shape.
- R1's grid takes one cell size for a page, from its largest item, so a page of many identical small items with one
  very large item prepares slowly (8 s measured for 20,000 items around one item 10,000 units high).
- The note says what was marked as soon as the quote is found; its page is drawn after it (about a second on ordinary
  documents, several seconds on JPEG 2000 scans), so the page can be blank under the note for that time. A not-found
  quote's page is drawn in its turn among the pages near the view. Where that one page takes more than 20 seconds, the
  note becomes the marking tool's sentence (the 20-second limit above).
- When the member scrolls with pauses over 150 ms, the page drawn at each pause is the oldest still near the view, often
  the one above it, and a page let go before it is drawn has still been decoded by the worker (it does not stop a decode
  it has begun): on heavy JPEG 2000 scans a quote chosen right after such a scroll waits for that backlog (up to half a
  minute measured). While the view keeps scrolling, nothing is drawn.
- A quote whose words take a while to find (no page on a long PDF, or a page of a heavy scan still decoding) moves the
  view to its words when they are found, even if the member scrolled meanwhile. After a quote's scroll the page label
  names the page at the middle of the view, which for a quote in a page's last lines (a footer; the last lines on a
  phone) can be the next page.
- Zoom in and back out within 150 ms can leave a drawn page's canvas at the earlier size, stretched (blurred, the marks
  in place), until its next drawing. (Release 1 only: a viewer closed while its worker was starting set the library
  aside 20 seconds later, so the next document downloaded it again; release 2 keeps it, R2-11.) A worker that says it is
  ready and then stops before the document opens is named as a stalled download ('slow') rather than the marking tool
  ('library').
- In the browser's own viewer the quoted passages' lead still says choosing marks the words; the note after each choice
  says why nothing is marked. An overprint copy stays in the drawn page's text for assistive technology, so a screen
  reader reads fake-bold words twice (once marked).
- Text documents: a text whose accented letters are stored decomposed (a letter then a combining accent, as some copies
  out of PDFs give it) is searched as stored, while the coding review read it composed, so a quote with such a letter is
  not found and the note says the exact words could not be found, though the frame shows them.
- Text documents (round 7, D382): a frame load the browser stops (Esc, the Stop button) or whose body breaks off never
  brings its load, so the viewer waits: it marks nothing and says nothing until the page is opened again, and the
  frame shows what arrived. After the member reloads only the frame (its own menu), an earlier choice's note stays
  until that reload's load comes (a moment, normally), and stays on, over the unmarked text, if it never comes, until
  the next choice (round 8). A body of size 0 is read as a size the browser did not tell (no view the app serves is
  empty).

### Release 2: the page's speed (RELEASE-2-SPEC R2-10 to R2-18 and R2-22)

The page keeps release 1's words, look and read records, but for "Show more documents"; what changes is when it asks
and what it keeps. Each part works on release 1's server answers too: a list without `next` or `total` is one whole
list, a view without a tag is never kept, and a shell with an empty `data-session-json` means the session is read first.

- **The lists, a page at a time** (R2-22). Overview, Documents and the Review queue each ask for their own first page
  (`GET /api/encounters?list=recent|documents|queue`): the Overview's five, else pages of 50, newest first. Rows, empty
  states and descriptions keep their words; the description's number is the list's `total` (else the rows on the page),
  and a `total` also sets that list's own sidebar number. `#listMore` (`div.list-more`) follows `#documentsTable`: empty,
  and watched, while up to three pages load by themselves as it comes within 600 px of the window; once those are used up,
  or one has failed, it holds "Show more documents" (`button[data-action=more-documents]`), and from then on only the
  button loads more, while more rows follow. A load that fails says why there, the button staying. A browser without
  IntersectionObserver shows the button from 51 documents. New rows are appended through a `template`. Every page names
  the practice it was read in: a later page or a search of another practice than the list's first page, and a first
  page of another practice than the page shows (the member's access changed while the page was open), is never drawn -
  nothing appended, no number set - the session is read again, and the route is drawn afresh once it names another
  practice (integrated refutation rounds 1 and 2, exact-0 and exact-1); a page and a session of the same practice read
  no session, and a session that cannot be read draws nothing more.
- **The search** (`#documentSearch`; R2-22, the critics' C2). Up to 200 documents (the first page's `total`), the first
  input loads any pages not yet loaded, one at a time, each recorded as a later page, and the search runs in the page with
  release 1's rule - a row stays when its text, lower-cased, holds the words - inside the keystroke, with no request per
  key. Above 200, the rows shown are filtered at once and the server is asked (`POST /api/encounters/search`, the words in
  the body only, with the CSRF header) after a 300 ms pause, one search at a time, the newest words winning, and only
  while documents that could match may lie beyond the page; the list's own pages then load nothing more by themselves.
  Once the list's last page is on the page, the whole list is searched there and nothing more is asked: a search answer
  shown keeps its rows as it showed them (asked after the list's pages, a document only it holds first), and a refused
  search is no longer said.
  `#searchEmpty` says "No documents match your search." only when nothing more can match, and "Loading documents…"
  while a load or a search could still bring a match; a refused search (429) says why under the list, never "no match".
  Clearing the box shows the list's rows again. The list lives in page memory only and goes with every route and at
  sign-out.
- **Opening a document** (R2-10, R2-12 to R2-14, R2-16, R2-17). The entrance fade plays on a page load's first view
  only (`main[data-entrance]`, removed at the first route after it); the review never fades. A document chosen in a list
  keeps the list shown, unscrolled, until its review is drawn or 150 ms have passed; from anywhere else the loading line
  shows at once. The page shell carries the session (`<body data-session-json>`), so a page load asks no
  `/api/session`, and a document refreshes it at most once a minute. One worker of the PDF library is made ready ahead,
  500 ms after the first route and 600 ms after a viewer closes or draws a page, when the browser is idle, holding no
  document: the next document takes it as its own, so each document still has its own worker, ended with its viewer.
  None is made on Save-Data, where the viewer cannot run, or after two failures. Once a worker has started in the page,
  the view is downloaded beside the library instead of after it; and where the list said a row opens as a PDF of at
  most 1 MiB (`opens_pdf`), or the page keeps its bytes, the view is asked for with the click itself, no later than the
  details (never on a hover or a list). Page 1 is drawn at once, its text read beside its drawing.
- **A re-open from page memory** (R2-15). A PDF the page opened is kept in its memory under the tag the server gave it
  (a quoted UUID; anything else is no tag): at most six documents and 24 MiB, the least recently viewed going first, and
  never a Blob, the Cache API, IndexedDB or Web Storage. A re-open sends the tag (`If-None-Match`) and draws the kept
  bytes only when the server answers 304, which it records as it records any view; any other answer, or a failed
  request, drops the copy and overwrites it, and the page's own abort (a route away, a second click) leaves it kept.
  A document whose detail names no PDF view (a Word file a later round refused, integrated refutation round 1: I1-1)
  keeps no copy, whichever of its answers comes first: the view's 404, or the detail, which lets the click's view go
  (I1-16, viewer-2), and the detail that comes after the member has left the document (the route's abort kept the
  copy; integrated refutation round 2, viewer-2); and when the open page's poll brings the refusal, no view is asked and
  the copy goes too.
- **The conversion drawn is the one the detail names** (integrated refutation round 2, I2-1, viewer-0). A Word
  document's view answers (the `200` and the `304` alike) name the stored conversion they serve, and the page draws
  the bytes it holds only when that is the conversion its detail names (`document.view_conversion`): the click's view
  is asked for before the detail is read, and a later round may store another conversion between the two reads. An
  early answer of another conversion is asked again (with the kept tag: the server answers `200` with the conversion it
  now serves); an answer newer than the detail (asked after it) makes the page read the document again, as a poll, and
  that read's redraw asks afresh; a poll that names another conversion while the view comes redraws the viewer whole.
  Each answer is recorded as served, so such an opening writes more `member.inline` rows than one - never fewer.
- **Wiped at every end** (R2-18). The sign-out, the idle end and the cap, a 401 or a forced password change wherever
  the page meets it (the view's own download, a download the page saves, and the load of either viewer's frame, the
  text's or the browser's own PDF viewer's: the site's refusals forbid framing, so the browser does not let the page read
  a refused frame, and the page then asks the server for the session, marked a poll, whose 401 or 403 is the end; the
  text viewer's frame otherwise says what it holds as before), another tab's sign-out, a document refused with 404 (on
  its first read, a poll or a refresh, the page out of date or not, or after the member has left it, sparing only the
  view the route now shown is opening, and that view's own open), and the page left (`pagehide`, the back-forward cache
  included) each drop the view asked for with the click, overwrite and drop the kept copies, and end the worker made
  ready ahead. A document that opens across an end keeps no copy of it, unless the end spared its view. A forced
  password change met at a download the page saves leaves the page where it is, and no worker is made ready ahead after
  it. A first read refused because the page is out of date drops the click's view too.
- **The pages outside the app tell its tabs** (integrated refutation round 1, session-0). The sign-in page and the
  account page load `session_news.js`, which posts on the tabs' own channel (the BroadcastChannel, else the
  localStorage key the tabs already share) the page's session at load (none on the sign-in page), and the account
  page's "Sign out everywhere" as its session signed out when that form is sent. A tab of that session leaves at once;
  a tab of another session asks the server which session it is in (marked a poll), and a 401 there, or another
  member's session (their sign-in, a forced password change included, lands on the account page), is an end, wiped as
  above. An end made with no page of this browser's (another browser's sign-out everywhere) is heard at the tab's next
  request, or when this browser next reaches the sign-in page.

Release 4 (lane S0's contract, `/home/claude/cpt-r4-20261130/s0/CONTRACT.md` section D; lane CU draws them, lane CB
fills them): every hook above is kept; the page adds the registry `window.CPTStudio` (`api`, `session`, `onSession`,
`registerView`, `slot`, `toast`, `confirm`, and since DA-27 `stamp`, which tells a moment in the page's own words) and
four places for the billing script, each an element the page draws
empty - `#billingLine` (the sidebar's line), `#overviewBilling` (the Overview's notice), `#uploadPrice` (the upload
dialog's price line and refusal) and the view `#billing` (its menu entry in every role's menu). The billing script
draws money from the server's figures only.

## 9. Install and verify

`ops/install.py` installs a revision (`ops/INSTALL.md`). `ops/walk.cjs` then drives the real page with a synthetic
document at desktop width and at 390 px (no horizontal scroll): upload, poll to done, the DOM contract above and the JSON
contract, every quote chosen and judged by the walk's own search, an answer when one is asked, one approval through the
dialog (the History naming the line with its code), both reports downloaded as PDFs, read by the walk's own PDF reading
(every page marked synthetic with its status, every code named) and fetched twice to equal bytes (each request naming
the round shown), the approval undone through the row's Undo (naming the decision shown), the denylist scan over every
JSON body and the DOM (the PDF reports' wording is scanned by `ops/scan_customer.py`, which reads a phrase a line
break cuts as one and sets aside only the printed quotations of the document), and every `/ops/` path refused to the customer.

The walk never takes the viewer's word for a quote (DECISIONS D368, rounds 3 and 5). It reads every PDF it judges
itself, in Node, with the pinned library the page draws with (`studio/static/studio/lib/pdfjs-6.5.438`, its legacy build,
with the page's options: no eval, no XFA, no WebAssembly; in Node the library always runs its worker as its stand-in in
the walk's own process): the bytes it uploaded, or - for a Word file, whose view is the PDF it was converted to, and for
an encounter it did not upload - the view address, fetched in the page with its own signed-in session (a GET of the same
origin). From that reading (the page count, each page's box, rotation and user unit, and each page's text items exactly
as `getTextContent()` gives them to the page; equal, item for item, to what the library reads in the page, on every
fixture) it makes its own text of every page - R1's overprint copies left out, format characters dropped, a line break
after every item marked `hasEOL` - and runs the rule of section 8 itself, R2 with R2a, R2b and R2c. Nothing of its text
comes from the viewer's text layer.

It then holds the viewer to its own reading:
- the viewer's pages (`.pdf-page`) are the document's page count;
- each drawn page's text layer is the document's text: its spans, in order, are the items the library's text layer puts
  in the page (one span per item whose string is not '', a `<br>` after each item marked `hasEOL`), so a layer read from
  another page, or with a span dropped or changed, fails;
- the overprint flags (`data-overprint="1"`) are exactly the walk's own R1 copies, both ways: a flag on a span that is not
  a copy (which would hide its words) and a copy without its flag (whose words would count twice) both fail;
- the marks are exactly its own occurrences (count, place and case, so a case-blind match beside an exact one, a dropped
  occurrence or a "not found" over words that are there all fail), its count and pages agree, and the note is the rule's
  sentence, character for character; nothing is marked on another page or inside a character;
- every marked span lies where its item is drawn: computed from the item's transform at the viewer's scale (the page
  box's CSS width over the page's width at scale 1) with the page's rotation, box and user unit from the walk's own
  reading, its centre lies along the item's run (within 0.5 of the font's height of its origin and its origin plus its
  width) and within 0.25 of the height of where the library's text layer puts it across the run (the origin less the
  font's ascent, measured as the text layer measures it, plus half the span's height). Measured in Chromium on every
  fixture of round 5 (upright, turned 90, 180 and 270, turned text at 90 and 45 degrees, slanted and mirrored text, a
  CropBox with its own origin, /UserUnit 2, Times and Courier, four pages, faint scans): 0 outside the run, -0.09 to +0.06
  of the height across; the text layer moved 8 pt or 22 px down, a line up or scaled 6% larger lies 0.26 to 2.3 heights
  away.

Every page a quote requires drawn (a page with a mark or one of the walk's occurrences, or the page shown for a quote not
found) must be painted (its canvas opaque), and is checked as the member sees it (B5). The viewer draws only the pages
near what it shows and lets the others go, so each such page is brought back into view and read again, drawn, right
before it is looked at; that reading is the one judged. Screenshots of the page's box (the viewer scrolled over it as
needed, its scroll put back) are compared with its canvas pixels, both reduced to 4 x 4 CSS px
blocks, outside the marks. Over the blocks where the canvas draws no ink the screen may differ by at most 2 luminance
levels on average (measured 0 on drawn vector pages and 0.03 on scans; a page shown through an ancestor at opacity 0.03,
or a scan whose paper the screen turns white, 0.8 to 16.7); over the blocks where it draws ink (8 levels darker than its
paper or more), where there are four or more, the screen must show at least 0.6 of that ink (measured 1.000 to 1.001; the
canvas at opacity 0.04 or 0.02, screened, lightened, filtered to opacity 0, under an opaque text layer or an ancestor at
opacity 0.03 shows 0 to 0.36). A page whose own reading has text must show ink - at least 0.0002 of its canvas's pixels
(a white canvas shows none) - and a marked page ink under its marks, at least 0.05 of the pixels there (B6: measured 0.26
to 0.47 on every fixture and on faint scans, ink 190 on paper 240 at 150, 200 and 300 dpi, serif and sans; a mark over
blank paper shows 0). A pixel is ink when its luminance is at most the paper's (the canvas's most common luminance) less
max(8, 0.35 x (the paper less the page's 2nd-percentile luminance)): darker than the paper by a share of the page's own
contrast, so faint scanned ink counts and a clean scan's noise does not.

After every quote is chosen, the last one the walk judged marked is chosen again where another is now marked, and judged
again on its page drawn again at the new scale after Zoom in (`#viewerZoom [data-zoom="in"]`) and after Fit width
(`[data-zoom="fit"]`): marks, alignment, drawn and seen, as above. In the browser's own viewer it requires the reason
sentence the viewer gives - 'browser', 'library', 'document', 'slow' or 'download' ("The document could not be downloaded
for marking, so nothing is marked.") - and " The quote is on page N.", and a new frame whenever the quote's page differs
from the frame's. A text document is judged by the walk's own copy of its rule (`findPassages`). Counted; and where the
PDF viewer drew the document or the text viewer showed it, at least one of its quotes must be marked, since the walk's
documents quote their own words (so a text viewer that marks none of them fails, whatever its frame holds).

A caller with the document's bytes passes them: `chooseQuotes(page, enc, { bytes })`; without them the walk fetches the
view address in the page. `judgeQuote(quote, reading)` and `quoteMarkChecks(chosen)` need nothing more than what
`chooseQuotes` returns (each reading carries the walk's own reading of the document, `reading.document`, and the redraws
ride on the array as `chosen.redraws`).

Known limits of the walk: a page whose only ink lies under its marks is seen through its paper only; a page whose text is
all invisible (drawn in render mode 3 over nothing) has text and no ink, and is failed (on the safe side); a span of a
vertical font is not placed, and is counted out of the alignment check; the screenshot comparison covers the parts of
the page the viewer can scroll into view. Recorded in round 6: the walk checks where the marks are, not how they look
(a style that cancels the mark's colour passes); on a dense page the ink under the marks (B6) is met by any drawing of
text, so a canvas drawn a line off, slightly larger or from a page with the same layout passes, while the text layer,
the marks and their places are held to the walk's own reading; the walk and the suites run at a device pixel ratio of 1
only (the viewer was measured at 1, 1.25, 1.5 and 2); a faint scan with a dark edge or band over about 2% of the page
(black scanner backing, a dark border) sets the ink threshold so low that the ink under the marks is not seen, and a
correct page fails (on the safe side); in Node the library cannot load its standard fonts, so for a PDF using Symbol or
ZapfDingbats without embedding them the walk's reading names those fonts otherwise than the page's (the text and its
places are equal); and an item whose text direction has zero length is a continuation for the walk and an edge for the
viewer, which the library never gives (it gives such an item no width). The suite's text scan of the library for code
built from strings and its stylesheet token pin read the spellings a minifier and a person write, not escaped or
commented forms; the page's policy refuses code built from strings whatever its spelling. Recorded in round 8: for a
text document the walk judges each quote against what the frame holds when the viewer has answered, so a viewer that
answers before its frame holds the document is judged against that frame (the rule that at least one quote is marked
still fails a run where none is); and that rule can fail a correct viewer on a round whose every quote is a
model-written evidence quote not found word for word (the coding service cites the walk's documents, so their quotes
are found).

## 10. Read-bind rules; 11. Read-hold registers

Removed with the earlier pipeline (D351-D352).
