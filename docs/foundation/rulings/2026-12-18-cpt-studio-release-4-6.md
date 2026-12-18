# CPT Studio — release 4.6: page warnings in plain words, an account refusal shown as what it is, and the common upload formats — 2026-12-18

Recorded by the receiving session (b2984a7a) per AGENTS.md, in the first commit of `feat/cpt-r46-quote-check-20261218`,
before any code. The working record is the lead's decision log (D1062, D1070-D1078) and the build plan of 2026-12-18
(`BUILD-PLAN-r46`). Every document named here is synthetic.

## The owner's messages, verbatim (2026-12-17, live problems he raised as high priority)

> i got a small high priorty go check it the rose note it ask questions i did anwser but when it tries to retry coiding
> again it says The coding service is busy. Try again in a few minutes.

> ok another thing they uploaded word and iamge i belive and i see this error Page 1 has no text the viewer can search
> (it may be a scanned image), so nothing is marked. Page 1 is shown. The quotes for this code come from pages 1–3,
> which show their words as drawn shapes, and the coding service did not locate them in the file, so they were not
> checked against it. Compare them with the pages before approving. can we wfix this as another high priorty task?

> buse AI

> Yes does it make hard or what? i want custoemr able to uplado atleast the famous formats

## Rulings

**R46-0 — the order (the lead's D1078).** The work is shipped in two releases so the quick parts reach customers
first. Release 4.6: the page warnings in plain words (R46-6), an account refusal held and shown as what it is (R46-7),
the common upload formats (R46-F), and more documents coded at once where the account's limits allow (R46-C).
Release 4.7: the owner's AI check (D1071) - one Fable second reading of the quotes that come from pages without a text
layer - with the speed changes that touch every request (D1076: the instructions cached, the first reading started
beside the specialty check). Anesthesia follows as 4.8.

**R46-6 — words.** Every page sentence is short and plain: "a scan or photo of a page" for a picture page, "its words
are an image" for drawn text. "Matched to the file" is said only of what the API cited or could not cite; a reading of
a page image is never called a match with the file. Every action ("compare ... before approving") is kept, every
placeholder kept, and the viewer reads the server's own page warnings instead of building its own sentence.

**R46-7 — an account refusal.** A token count is held only on positive evidence that the ACCOUNT refused it: the API's
status and error type (401, 402, 403, 404, the account error types, a 429 that is not a rate limit), its documented
spend-cap code, or - for a 400 invalid_request_error only - a free control count with no document in it refused as
well. The API's prose is never matched. A document's own 400 is never held. The member is told plainly that coding is
paused for the account; the operator releases the hold, with a note, before anything is sent again (D39's precedent).
Dictation's count is not in this release.

**R46-F — the common formats (the owner's D1075).** Uploads accept, beside PDF, Word (.docx) and plain text: old Word
(.doc), RTF and OpenDocument text (.odt), converted as .docx is today; and photos and scans - JPEG, PNG, HEIC/HEIF, TIFF
(every page) and WebP - each made into PDF pages before coding, in a bounded child, upright (the photo's orientation
applied), under a size and pixel ceiling (a decompression bomb is refused, never decoded). A file is accepted only
when its own bytes and its name's suffix agree; the original is kept exactly as uploaded. A picture page reaches the
page check as a picture, so its warnings stand until 4.7's check.

**R46-C — documents at once (D1076).** The worker's documents-at-once figure rises from 4 to 8 only if the funded
organization's limits, read from a paid response's own rate-limit headers, leave room for it; otherwise it stays 4.

**Unchanged.** No code, unit, modifier or quote a coder writes is changed by anything here (D390 (c)); every existing
request stays byte-identical; no migration.
