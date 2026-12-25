# Prospective declaration: CPT Studio release 6.3 (a5a5b77aadb8 to bad3752da371), an addendum to a signed document, a practice's letterhead, and Dictation on phones and in current Chrome, Edge, Firefox and Safari - blue/green over release 6.2 with the site kept online: two migrations, two nullable columns and one new table, no act step more, no request of coding moved and of Dictation's none but an addendum's own, no coding model moved, no reference data, no new package, four static files moved and one added, the client build moved, no provisioning, no nginx change, billing off, Dictation left on in all ten practices

<!-- DRAFT. It becomes docs/foundation/mutations/20261225-cpt-studio-release-6-3-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). The lead commits it - never the package's preparation. Every upper-case name
in double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read); act_r63.sh refuses the
committed declaration while one is left. The binding lines below - the revision, the pair this act replaces, the act
checkout in parentheses, the package as run, the feature, coding-model, coding-figure, worker-memory, billing and
payment lines (no approval line: billing is off), the three Dictation lines (and NO access line: release 6.3 runs no
access act), the stages, the Baseline block, the database container's line below it and the deltas table (eight rows, the two migrations'
own) - are read by act_r63.sh, pre_app_r63.sh, baseline_diff_r63.sh, post_check_r63.sh and live_check_r63.py in exactly these forms. Written
from release 6.2's draft and its committed declaration (docs/foundation/mutations/20261225-cpt-studio-release-6-2-install.md); the draft's
own consistency is held by tests/t_decl_r63.py and tests/t_docs_r63.py. The package was derived at M0 (REPOINT-r63.md names it);
repoint_r63.py moves it to the third pull request's merge commit on main, from which the revision's placeholders are filled
(PLACEHOLDERS.md). -->

Authority: the owner's order of 2026-12-24 to finish Dictation with agents and no old coded rules (D1304, quoted whole in release 6.0's
declaration); the
rulings recorded for this release (docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md: DA-18, a signed document is corrected
by an addendum, never by changing it; DA-19, a signed document carries its practice's letterhead, which an owner of the account sets, and its
text is copied with one button; DA-20, a doctor dictates in any current browser, on a phone or a tablet too, in place of the design's desktop
Chrome and Edge alone); and D458 (no questions: decide, do, record; money, keys and deletion of data stay the owner's). No key is made, copied
or rotated by this act. Standing authority (AGENTS.md: build, prove, ship, record); the ruled act through the door,
`scripts/run-ruled-mutation.sh`.

## Delta shipped (release 6.2's installed revision to the revision)

`a5a5b77aadb8349f9ed89346dd7a7345e5cb82d9..bad3752da371540c477501a6ecbe90790bb92a3a`: 171 files changed, 22285 insertions(+), 629 deletions(-) - 165 under cpt-studio/ (165 files changed, 20683 insertions(+), 627 deletions(-)), 5 under docs/ and scripts/ci/verify-cpt-studio.sh, which CI runs (git diff --shortstat, read at this fill); 33 files of the application move: 25 of Dictation (4 new, 21 changed, 0 gone), cptstudio/urls.py (addresses), and 7 of studio/: api.py, client_contract.py, console.py, customer.py, disposal.py, record_bundle.py, static/studio/app.js (the addenda on the page of a coded dictated note and beside its files, what is destroyed and handed over with them, one label of the console, the client build); two migrations, dictation.0010_dictation_adds_to and dictation.0011_practice_details, two nullable columns and one new table; no setting; nothing under studio/fable/ or studio/reference/, none of jobs.py, specialty.py, quotecheck.py, pagecheck.py and dates.py of studio/ nor the worker's command; of Dictation's agents their own four instructions stand word for word, with the kinds, the models and the form of a note, and an addendum's two paragraphs are new (instructions.py, steps.py), no requirement or deploy file (the Dockerfile among them); the accuracy test (ops/eval_dictation/) is a tool run by hand, and nothing that serves runs it; first-parent merges #1622 (bad3752da, feat/dictation-accuracy-addenda-20261225, release 6.3's own third: 19 files changed, 1387 insertions(+), 107 deletions(-): "The accuracy test writes addenda too, the agents are told of them exactly, and the recording page's last repairs"), #1621 (e22608f88, feat/dictation-other-browsers-20261225, release 6.3's own second: 16 files changed, 1396 insertions(+), 191 deletions(-): "Dictate in any current browser, on a phone or a tablet too"), #1618 (badb1024d, feat/dictation-addendum-letterhead-20261225, release 6.3's own first: 83 files changed, 3347 insertions(+), 403 deletions(-): "Dictation: an addendum to a signed document, the practice's address on its documents, and Copy text"), #1620 (fa1040802, docs alone: 1 file changed, 248 insertions(+): "Record CPT Studio release 6.2's install and its live check"), #1617 (171d9928b, the accuracy test alone: 75 files changed, 14665 insertions(+), 1 deletion(-): "Keep the accuracy test of Dictation's agents in the repository"), #1619 (9e9ad335e, docs alone: 1 file changed, 1070 insertions(+): "Declare CPT Studio release 6.2's install (0a1c394a7e1d to a5a5b77aadb8): a passkey at each signature, the key of the stored files"), #1616 (6210145ae, docs alone: 1 file changed, 245 insertions(+): "Record CPT Studio release 6.1's install and its live check"); release_r63.json re-derived at the revision by repoint_r63.py - written from DELTAS-r63.md and `git diff --shortstat a5a5b77aadb8... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 6.2 named (DIFF_MERGES: release 6.3's own three, #1618,
feat/dictation-addendum-letterhead-20261225, #1621, feat/dictation-other-browsers-20261225, and the accuracy test's,
feat/dictation-accuracy-addenda-20261225; that test itself, #1617, which nothing that serves runs; and pull requests of documents alone,
release 6.2's declaration (#1619) among them). Nothing outside cpt-studio/ is built or installed by this act.

Why: three things that doctors and practices missed. Whoever found a mistake in a document they had signed could not put it right: a new
document stood beside it, and nothing tied the two. A signed document carried the practice's name and neither address nor phone nor fax. And
Dictation said that it works in desktop Chrome and Edge only. The five things that still stand between Dictation and a real patient
(dictation/owed.py) are as they were, so Dictation stays for made-up patients.

What moves: (1) An addendum (dictation/views.py, compose.py, handoff.py, library.py, reads.py, practice.py, the page; DA-18). On a document
they signed a doctor presses "Add an addendum" and dictates: a document of its own, dated and signed on its own day. Its title is "Addendum: "
and the first one's title, its header the first one's as it was signed, and a line under it names that document, its reference and when it was
signed; nobody changes any of these. The first document stays as it is, byte for byte. Only the doctor who signed a document adds to it, as
often as it takes; an addendum has none of its own and is never sent to coding. Each of the two says of the other and leads to it. (2) What the
agents are sent for an addendum, and for it alone (dictation/agents/instructions.py, steps.py; dictation-agents@2): the signed document without
its header, the addenda to it that are signed, and a text of its own for the one that writes and the one that checks. Every other document's
requests are byte for byte release 6.2's. (3) The letterhead (dictation/letterhead.py, compose.py, render/, the page; DA-19): under "Practice
details" an owner of the account sets the address, at most three lines, a phone and a fax. They print under the practice's name on page 1 of the
PDF and the Word file of what is signed from then on (note-document@5, note-pdf@5, note-docx@5), and what is empty prints nothing. Each change
is a new entry and each signature names the one it printed. The doctor sees the letterhead above what they sign, and one that changed since is
read again before anything is signed. The signed text, which is the text that is coded, holds none of it. (4) "Copy text" puts a signed
document's text on the clipboard as it was signed, for its doctor and, where it was not coded, for every member under "Signed documents"
(dictation/practice.py, signed.js, `/signed/<id>/text`); it is asked for at the press and recorded as a read, as the files are. (5) The coded
page of a dictated note says when an addendum to it was signed, opens its files, and says that the codes are made without it
(studio/customer.py, app.js). (6) Any
current browser, a phone, a tablet (dictation.js, dictation.css, dictation-worklet.js; DA-20): the button opens with the first sound; a
microphone that goes, or another window in front of the page, ends the take where it was, what was said is kept and sent, and the page says so.
(7) What is destroyed and what is handed over: a document's disposal takes the addenda to it, a practice's its letterhead too, and one is
refused while an addendum of its document was coded by itself; a practice's export holds an addendum in its document's folder, and names what it
adds to and the letterhead that a document printed (studio/disposal.py, record_bundle.py, dictation/export.py). (8) The client build,
customer-2026-12-26 to customer-2026-12-27, which app.js and dictation.js name on every request, and one label of the console's
(studio/console.py). (9) The installer (ops/install.py): `text` and `dictation-practice-details` among the words of the routes that a kept log
may name, and nothing else. (10) TWO MIGRATIONS: dictation.0010_dictation_adds_to, one nullable column, `adds_to_id` of dictation_dictation,
with its index and its foreign key to the same table; dictation.0011_practice_details, one new table, dictation_practicedetails, and one
nullable column, `practice_details_id` of dictation_notesignature, with their indexes and their foreign keys. No row is rewritten with them.
With them tests and documents. The files are named in DELTAS-r63.md.

What does not move: everything that writes, asks or reads a request of coding (studio/fable/, studio/jobs.py, studio/specialty.py,
studio/quotecheck.py, studio/pagecheck.py, studio/dates.py and the worker's commands among it);
what Dictation's four agents are told, asked and allowed for every document but an addendum (their own instructions word for word, the
library of 510 kinds and the two models); every coding model; the installer's seven feature settings, its documents at once (8), its
worker's memory (2560m) and the one byte of memory + swap of every container; requirements.txt, the Dockerfile and every file of deploy/;
the sealing of stored files, built and switched off, and the key made for it; and of Dictation the confirmed words, the form of a note, the
passkey at a signature, the hand-off of the signed text to coding, a doctor's Discard and the deletion of a recording after its days where
no hold stands, the 3 US dollars a dictation may cost, one send at a time, an unreadable answer or a busy vendor asked once more and nothing
else ever sent again by itself, the eight states, who may dictate, and made-up patients alone.

Revision to install: `bad3752da371540c477501a6ecbe90790bb92a3a`, the merge commit on main of release 6.3's third pull request
(feat/dictation-accuracy-addenda-20261225, at the final head 546536663479faa98e7bee7aa75c54b7c39d3aab, its tree the final head's on the install paths; the first
two, #1618 and #1621, ancestors of it: REPOINT-r63.md). Release 6.2's installed revision,
the pair this act replaces: `a5a5b77aadb8349f9ed89346dd7a7345e5cb82d9` (installed 2026-12-25, D1319: image cpt-studio:a5a5b77aadb8 =
sha256:bebef15ee2c40e8739b478f6be785ed5ed7347498dae543288a92b453a3ffba4, its web on 127.0.0.1:9150 behind STAGE_9150 since its own app's
blue/green switch, 9151 -> 9150 at 03:48:54Z, app-20261225T035915143501Z.json; read before app by pre_app_r63.sh: the running web's and
worker's revision labels, the web on 127.0.0.1:9150; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r63-act-20261225), every phase through /home/claude/cpt-r63-act-20261225/release/act_r63.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261225-cpt-studio-release-6-3-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision bad3752da371540c477501a6ecbe90790bb92a3a --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r63.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r63.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r63.sh its
own four, a difference a bound stop): act_r63.sh 4019862e16584d80, pre_app_r63.sh 7d372116ada737a4, post_check_r63.sh
82ca701817a539eb, baseline_r63.sh a8e4f2c912f68d0f, baseline_compare_r63.py f08809ece6388b1b,
baseline_diff_r63.sh dbe2dec180e80599, live_check_r63.py fdcc91591f310818, access_report_r63.sh 5383e7159b682e6e,
and the reads made around the act, held_check_r63.sh a0a9ae5af1cc89d6, main_diff_r63.sh e737321ae45bd023 and
switchback_read_r63.sh 067b152e03f63a56; release 6.2's baseline_r62.sh 148ed1ed83877f6a, unchanged, run by
baseline_r63.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r63.sh and post_check_r63.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The
agent's flat file the live check reads is made by release 4.4's own script, run by its path and unchanged (RUNBOOK-r63.md
item 6): it stands in no binding paragraph of release 6.3 and is never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The revision's installer's seven literals - release 6.2's, unchanged: release_r63.json seven_settings; AUTO_ANSWER off,
so no D-F-45 line; neither check's effort given, each the coder's: a container or an installer that names
CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 6.2.)

Coding models before: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
(NO MODEL MOVES: the two lines hold the same nine. The line at install is the model of each coding send as the revision's
installer writes it (install.py CODING_MODELS) into the web, the worker and every one-shot but the image phase's own checks of
the image. The line before is release 6.2's own nine: what release 6.2's post-check read in its web and its worker (2026-12-25, 03:59:51Z),
and what a switch-back gives them again, read from release 6.2's own installer in git. By name: CODER_MODEL is what a send with no name of
its own would take; READER, CHECKER and QUOTE_CHECK are a document's own round, QUOTE_CHECK the second reading of its quotes; SPECIALTY is
the check that a document is the practice's own specialty; ANSWER is the document search, which is off (AUTO_ANSWER); DATE is the bulk
upload's date reads; ANESTHESIA is an anesthesia round's reader, checker and quote check; ANSWERED is the reader and the checker of a round
made after the practice answered a question or corrected the date of service. Dictation's agents are none of the nine: their two models
stand in the code (dictation/agents/steps.py AGENTS: claude-opus-5-6 writes, checks and corrects, claude-haiku-5-5 hears the kind), and
pre_app_r63.sh reads them in the image itself. Held: decl_precheck_r63.sh both lines to release_r63.json before the commit; act_r63.sh the
revision's own nine to the line at install at every phase, so a difference stops the act at its first preflight; post_check_r63.sh app's
receipt's coding_models and the web's and the worker's environment to the line at install after app
- a name missing, a name more or another model is an UNEXPECTED line.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 6.2's, unmoved: 8 documents at once, the installer's own INSTALLED_FIGURES, and the settings' 25 US dollars a
document; the revision's installer gives every container it starts the same, a switch-back's earlier pair too. Read from
release_r63.json coding_figures and held: pre_app_r63.sh to the running web's and worker's environment before app,
post_check_r63.sh to app's receipt's coding.figures and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354561`.
Worker memory at install: `memory=2684354560 memory_swap=2684354561`.
(The two lines are the same: 2560m (the lead's D1097) and, as memory + swap, the one byte more that release 5.2's act gave every container
(R52-3), which leaves the worker no swap and stays through a daemon-reload of the host. The revision's installer keeps WORKER_LIMITS
('2560m', 256, '1g') and the byte; derive_release_r63.py refuses any other pair, at M0 and at the repoint's --final. Held: pre_app_r63.sh the
running worker to the line before app, post_check_r63.sh the worker app starts to the line at install - with the web's, the converter's and
the database's own two numbers, in each of the four the cgroup's memory.swap.max 0 and, in all but the database, MemorySwapMax=1 in the
systemd unit -, decl_precheck_r63.sh both lines to release_r63.json.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by releases 4.3 to 6.2, unchanged here: app's line names both modes live again, under the same authority
file. No "Dictation access at install:" line - release 6.3 runs no access act; act_r63.sh and post_check_r63.sh refuse such a line. All ten
practices have Dictation switched on: five since release 4.2's act, the other five by acts of their own on 2026-12-24 (DA-6), so all ten
since 17:08:30Z that day. They keep it: every r46_access row of the
Baseline reads `on`, and this act writes none.)

The stages: STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` and
STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 6.2's, 994705fe8e61... and 5939fd71656a..., deploy/ unchanged since
release 6.2; quillmd-cpt holds STAGE_9150 before app, written by release 6.2's own app at its S3, 2026-12-25 03:48:54Z;
app's S3 writes STAGE_9151).

## The phases, in order (act_r63.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 6.2's on 9150).
2. `image` - the revision's image `cpt-studio:bad3752da371`, built as the installer builds it, on baseline_diff_r63.sh's BASELINE PASS at
   most 900 s old. Its requirements are release 6.2's, so its requirements (pip) layer is a cache hit only if release 6.2's act-built layer
   survived (COPY's key is the file's bytes and mode), else it is built again from the same pins - pip install against PyPI, WITH the
   network. About 18 s for that layer: the rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said
   which). A download that fails ends this phase alone: nothing of live has changed, and the phase is run again once the network answers,
   after a new preflight and a new BASELINE PASS at most 900 s old.
3. `converter` - the revision's converter (sealed, no network), replacing release 6.2's. After it the lead's free token counts of
   claude-opus-5-6 and claude-haiku-5-5 with the installed key (MODEL_ACCESS_RESULT's condition; no phase, nothing generated, nothing
   written).
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r63.sh, not a phase - PRE-APP PASS: exactly two migrations pending, dictation.0010_dictation_adds_to and
   dictation.0011_practice_details, and neither the table nor a column of theirs there yet; no dictation under way (r61_dictation: none
   being recorded - a piece of its sound less than ten minutes old -, no step of its agents queued or running, no send reserved, sending or
   without an outcome); in the image itself, asked once with no network, no database and no secret, Dictation's library - 51 groups (49
   specialties, general documents, schedules), 510 kinds, release 1 - and its four agents on the two models above, and pypdf 7.4.2 and
   sqlparse 0.6.1; the database's limit as it has stood since 2026-12-22; the serving pair release 6.2's, its coding figures and its
   worker's memory the lines before, its web and its worker each with the key of the stored files; no job queued or running and no send in
   flight) then `app` - `--coding-mode live --authorization-ref
   docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live --speech-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (applies the two, while release 6.2 serves), the
   blue/green switch 9150 -> 9151, the new pair given the nine coding models of the line above beside release 6.2's seven feature settings,
   its web and its worker each the key of the stored files, as release 6.2's have it, 8 documents at once and its worker the 2560m cap, the
   stored states recomputed (none expected to change).
6. `verify` - read-only, holding app's availability gate. It judges no key of the stored files: app's receipt (`files_key` true) and the
   post-check's own reads of the containers do.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase, and no db phase. No phase before `app`
changes the web, the worker or the database. `converter` replaces the container that turns a Word file into a PDF; a conversion asked for in
those few seconds fails as busy and can be retried (ops/INSTALL.md).

## What the owner and members see after the install

**Everybody reloads once.** The client build moves (customer-2026-12-26 -> customer-2026-12-27): a page left open from before the install is
told so at its next request, and works again after a reload. A doctor who is recording at that moment opens the dictation again after the
reload and goes on: every piece of the recording that had reached the server is there, and what had not (a piece is at most 15 seconds) is
said again.

**Coding does not change** for anybody: no button, code, status, price or report of a document moves, and no document is read again. The page
of a coded dictated note gains one line where an addendum to it was signed: when, its PDF and its Word file, and that the codes on the page are
made without it. Live has none yet.

**A signed document can be corrected or added to** (DA-18). On the page of a document they signed, a doctor finds "Add an addendum". They say
what is added or corrected, confirm the words, read what the agents wrote, and sign it, with their passkey where they have one. It is a
document of its own, called "Addendum: " and the first one's title, and prints a line that names the first and when it was signed. The first
stays as it was signed. Each of the two leads to the other, on Dictation's page and under "Signed documents".

**The practice's address, phone and fax print under its name** (DA-19), once an owner of the account has typed them under "Practice details" in
Dictation Studio. Until then a signed document prints the practice's name alone, as before. A document that is already signed stays as it is.

**"Copy text"** puts a signed document's text on the clipboard, exactly as it was signed. The doctor who signed it finds the button on the
document's page in Dictation Studio. Every member finds it under "Signed documents", which lists what was not coded: letters, schedules,
addenda, and some visits and reports. So a coded note's text its doctor alone copies.

**Dictation works in any current Chrome, Edge, Firefox or Safari, on a phone and on a tablet** (DA-20). The button opens a moment later than
before, with the microphone's first sound, so the first words are not lost. A microphone that is unplugged, muted or taken by a call, and
another window in front of the page, end the take where it was: what was said before is kept, and the page says so.

**Nobody sees anything of the key of the stored files.** No file is encrypted yet, and no page says so.

**Made-up patients only.** That does not change: the page asks for the doctor's word on it at each dictation, and nothing but the owner's
two vendor contracts and the open list in dictation/owed.py, five items now, lifts it.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new (GET and HEAD, the GI
  agent's own sign-in and sign-out).
- After install, on the owner's funded Anthropic account, billing off: no request of coding moves, so a document costs what it did, and a
  document's ceiling stays 25 US dollars. No request of Dictation's moves either but an addendum's, which is a dictation like any other and
  is sent the signed document beside its own words; a dictation's ceiling stays 3 US dollars.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  its ACT_MINUTES line: r1's build time, its pip layer built or cached as it says (PIP_LAYER_SECONDS), plus the converter, the pre-app
  reads, app and verify; never the rehearsal's warm rebuild). On live, release 6.2's phases, `files-key` among them, took 12 min 54 s from
  the image's start to verify's end, ten of them app's wait for the old web's connections, which ran to its bound of 600 s (D1319).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 2345 of 2345 passed; summary sha256 c5f08f86e43d6d06` - the whole runner at the revision: tests/run_tests.sh bad3752da371540c477501a6ecbe90790bb92a3a /opt/meddoc-pro/.worktrees/cpt-r63-read-20261225, after the repoint's --apply (REPOINT-RECORD-20261225T090611Z.md) and derive/sha_list_r63.py; and the whole mutation batch at the revision, tests/run_mutants.sh in 4 parts at once (--only, every id in exactly one part, the test database's part beside run_tests.sh, the two kept apart by the package's own lock around that database): 436 of 436 breakages caught by their own check, each restored sha256-equal, their 70 unbroken controls passed, every file of the package unchanged by each part (lead/proof/prove.py, sha256 3d67e670a7dc7ded; /home/claude/cpt-r63-act-20261225/lead/proof/bad3752da371/result.json, sha256 dc1d479df89a0e82; /home/claude/cpt-r63-act-20261225/lead/proof/bad3752da371/console.log, sha256 a9f58fc9921a6c92). For bad3752da371
- CANDIDATE_TREE: main_diff_r63.sh with the revision bad3752da371 against itself: the line after `diff rc` 0 (console /home/claude/cpt-r63-act-20261225/release/act/main-diff-r63-20261225T090632Z.console, sha256 43aea8d5934f2633) - an identity by design: the candidate (act_r63.sh's, release_r63.json's and derive_r63.py's) is since repoint_r63.py's move (REPOINT-RECORD-20261225T090611Z.md) the revision itself, whose tree 443d5413eea3469618dc2c7f69a7bb04bd6c633e is the pull request's final head's, 546536663479faa98e7bee7aa75c54b7c39d3aab; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r63.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the whole suite as CI runs it, on the revision itself: main's own cpt-studio run 51758887738 checked out bad3752da371540c477501a6ecbe90790bb92a3a (tree 443d5413eea3469618dc2c7f69a7bb04bd6c633e), success: the Django suite - Ran 5712, OK (skipped=31); identity - Ran 30, OK; the release 3 list - Ran 438, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1616, OK (skipped=29); verification - Ran 60, OK; ops/test_walk.cjs 126 passed of 140, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r63-act-20261225/lead/ci/cpt-studio-bad3752da371540c477501a6ecbe90790bb92a3a.log, sha256 adb4edbc7e571f05). CI skips every browser test (BROWSER_GATE).
- BROWSER_GATE: run, not carried: here, on the clean head 546536663479, 2026-12-25T08:30:21Z to 2026-12-25T09:03:19Z: the 15 Chromium modules with Playwright, 27 pieces, each its own process and database, 5 at a time: 94 tests, all OK, none skipped (test_lists 64, test_session_news 5, test_dictation_walk 1, test_dictation_page_browser 13, test_ax_browser 1, test_bulk_layout_browser 1, test_d820_browser 1, test_empty_box_browser 1, test_hold_browser 1, test_redraw_browser 1, test_room_browser 1, test_stall_browser 1, test_place_browser 1, test_dictation_passkeys_browser 1, test_dictation_addendum_browser 1; /home/claude/cpt-r52-20261222/logs/r63-browser-5465/RESULT.txt, sha256 38b7dc60bf10484f); ops/test_walk.cjs with Playwright 183 of 183, none skipped, and the page tests 1123 of 1123 in five files (/home/claude/cpt-r52-20261222/logs/r63-browser-5465/js-test_walk.log, sha256 0dc0e19403506e87; js-app.test.log, sha256 07e9ae4a49372f92; js-billing.test.log, sha256 d9f96c10d9abef11; js-bulk.test.log, sha256 a21ebf6cba2d8c95; js-dictation.test.log, sha256 098ba9b9b288be2a; js-main_parity.test.log, sha256 d35afd56b6f5cf2c). All 27 passed at the first time. After its pieces the same run passed 17 of 18 of ops/test_viewer_speed.cjs, which CI does not run: V16 failed (/home/claude/cpt-r52-20261222/logs/r63-browser-5465/js-test_viewer_speed.log, sha256 dbbbe0566c1d91a5). Alone and unchanged on that head it failed 4 times of 8 (/home/claude/cpt-r52-20261222/logs/r63-browser-5465/v16/new-*.log). It is the test's rule, not the page: V16 wants an answer to every repeated request for a converted file, and the browser counts one as cancelled when the page lets go of a download it has read to its end. V16 waits until the page has drawn the new file's own line before it compares the requests, so in each failed run the page had drawn the right file. With the rule corrected it passed 9 of 9 (/home/claude/cpt-r52-20261222/logs/r63-browser-5465/v16/fix-*.log); the corrected test comes with the change after this release, and no file of the application moves for it. The revision's cpt-studio/ is that head's, file for file (git diff --name-only 546536663479 bad3752da371 -- cpt-studio is empty at this fill). Of the same tests, in the two other engines of Playwright, on 546536663479, the microphone one that the test makes: firefox: test_dictation_walk 1 (/home/claude/cpt-dict-devices-20261225/logs/r63-engines-546b/firefox-tests.test_dictation_walk.log, sha256 a69e102de79067b1), test_dictation_addendum_browser 1 (/home/claude/cpt-dict-devices-20261225/logs/r63-engines-546b/firefox-tests.test_dictation_addendum_browser.log, sha256 b38f5df429bbf5c2); webkit: test_dictation_walk 1 (/home/claude/cpt-dict-devices-20261225/logs/r63-engines-546b/webkit-tests.test_dictation_walk.log, sha256 79071e5c31812cf3), test_dictation_addendum_browser 1 (/home/claude/cpt-dict-devices-20261225/logs/r63-engines-546b/webkit-tests.test_dictation_addendum_browser.log, sha256 25252d01f6a02e7f), test_dictation_page_browser 13 (/home/claude/cpt-dict-devices-20261225/logs/r63-engines-546b/webkit-tests.test_dictation_page_browser.log, sha256 6d698087f343797a), all OK, none skipped; none of it on a real phone or tablet. As CI runs the walk, without Playwright: 126 passed of 140, 14 skipped (/home/claude/cpt-r63-act-20261225/lead/ci/cpt-studio-bad3752da371540c477501a6ecbe90790bb92a3a.log, sha256 adb4edbc7e571f05). test_dictation_addendum_browser opens the page of signed documents and the coded document's page with an addendum on them. No browser module presses "Copy text": the page tests hold what the press does (tests/frontend/dictation.test.cjs) and the server's the text it gets (tests/test_dictation_practice.py). None presses the console's button that removes a person's passkeys either: the server's own tests hold it (tests/test_dictation_passkeys.py, tests/test_admin_console.py) (dictation.js, dictation.css, dictation-worklet.js and app.js move, so the browser tests are run on this
  release's own tree, the walk from the first press to the signed file in Chromium, Firefox and WebKit among them: none of release 6.2's is
  carried for them)
- CI_CITATION: read 2026-12-25T10:07:35Z by full SHA (bad3752da371540c477501a6ecbe90790bb92a3a; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r63-act-20261225/lead/ci/main-reading-20261225T100733Z.txt, sha256 3934432650baeb90): CI (push) run 51758887628 (2026-12-25T08:56:13Z to 2026-12-25T09:18:58Z, attempt 1); secrets-scan (push) run 51758887632 (2026-12-25T08:56:13Z to 2026-12-25T08:56:58Z, attempt 1) - each completed/success on that SHA; cpt-studio (push) run 51758887738 (2026-12-25T08:56:13Z to 2026-12-25T10:07:06Z, attempt 1) completed/success on that SHA. The pull request #1622's runs at its final head 546536663479faa98e7bee7aa75c54b7c39d3aab, read 2026-12-25T10:07:28Z by full SHA and by branch (/home/claude/cpt-r63-act-20261225/lead/ci/pr-reading-20261225T100727Z.txt, sha256 851f12937b39e13b): CI (pull_request) run 51755550267 (2026-12-25T08:30:09Z to 2026-12-25T08:55:14Z, attempt 1); cpt-studio (pull_request) run 51755550264 (2026-12-25T08:30:09Z to 2026-12-25T10:07:02Z, attempt 1); secrets-scan (pull_request) run 51755550271 (2026-12-25T08:30:09Z to 2026-12-25T08:30:55Z, attempt 1) - each completed/success; the required checks before the merge of 2026-12-25T08:56:10Z, cpt-studio after it (DECISIONS D1266 point 3 and D1280); they ran on GitHub's test merge 0b74092f64ecd81e344360f14c0cbf29dfcbcf2c, whose tree 443d5413eea3469618dc2c7f69a7bb04bd6c633e is the merge commit's
- REHEARSAL_RESULT: PASS - `rehearsal_r63.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r63-act-20261225/rehearsal-1; the lead's run; r1 built as cpt-r63-test:bad3752da371 from bad3752da371540c477501a6ecbe90790bb92a3a, r0 as cpt-r63-test:a5a5b77aadb8 from release 6.2) after its selftest (09:06:51Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 09:06:51Z, its verdict at 09:12:47Z: REHEARSAL PASS - every GATE line of both logs a PASS, 77 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 14, forward 25, bulk 8, back 17, again 13 gates passed, 0 failed; the load lines m 15, s 98, b 117 and f 214, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 6.2 served with the same nine, its own (D1273); no model moves; the key of the stored files made on the copy by release 6.2's own installer, and read-only in the web and the worker of every pair that served; PIP_LAYER_SECONDS bad3752da371: 18 cached; IMAGE_BUILD_TIME bad3752da371: docker build 4.6 s; ACT_MINUTES 2 (72 s, measured on the test copy: image 4.6 s - r1's build -, PIP_LAYER_SECONDS 18 s added (r1's pip layer: 18 cached); the teardown at 09:12:48Z (the images cpt-r63-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 e1421652d8bfa9e4 and harness/logs/rh.log sha256 993a880d2e5bf081
- PAID_CHECKS_RESULT: none is needed on live: no request of coding moves, and Dictation is for made-up patients alone (PAID-CHECKS.md).
- MODEL_ACCESS_RESULT: both models answered the INSTALLED key in release 6.2's act: claude-opus-5-6 and claude-haiku-5-5, each by the app's own free token count in a throwaway container of release 6.2's image, both COUNTED by 2026-12-25T03:47:55Z (/home/claude/cpt-r62-act-20261225/release/act/model-access-20261225T034751Z.txt, sha256 cba258a9f35287f7). No key was copied or rotated since: no receipt of a secrets phase is later than those counts (the names of the install receipts, read at this fill), and this act runs none. What that does not say is that the account still may at the hour of this act: so a free count naming each of the two is made inside the act, after image and converter and before app, in a container of the revision's image (no document, nothing generated, nothing billed); an unanswered count is made again; refused, or never answered, app does not run. The owner was told of it (OWNER_TOLD). For the revision bad3752da371 (what is known at the commit of the live key's account and the two models.
  **The act has its own condition beside it, before app: one free token count naming claude-opus-5-6 and one naming claude-haiku-5-5, each
  made with the installed key and answered** (RUNBOOK-r63.md item 11.3). Release 6.2's act made both and was answered (2026-12-25,
  03:47:55Z). Made again they show, minutes before the switch, that the installed key still answers and has credit. Either refused or not
  made, app does not run)
- HELD_CHECK_RESULT: held_check_r63.sh a5a5b77aadb8349f9ed89346dd7a7345e5cb82d9 bad3752da371540c477501a6ecbe90790bb92a3a, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-r63-read-20261225, as lead/after_merge.sh reads gives it; held_check_r63.sh a0a9ae5af1cc89d6; its output /home/claude/cpt-r63-act-20261225/release/act/held-check-bad3752da371-20261225T090616Z.txt, sha256 0df1888164e6508f, 72 lines, its stderr empty), its last line `possibly held: 6`: first-parent merges #1622 #1621 #1618 #1620 #1617 #1619 #1616; 119 runtime files (118 under cpt-studio/, the others: scripts/ci/verify-cpt-studio.sh: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 85 files; 67 declarations and reports naming a runtime file of the range - 13 report(s) (not held by kind) and 48 declarations, each with every named revision an ancestor of the running revision, and 5 READ IT lines, each judged by name and NOT HELD (each names of this range cpt-studio/ops/install.py alone): docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done); docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261222-cpt-studio-db-no-swap-one-byte.md (the database's no-swap limit in the form that lasts, done); and one POSSIBLY HELD line, judged by name and NOT HELD: docs/foundation/mutations/20261225-cpt-studio-release-6-2-install.md, whose act ran to its end (verify exit 0 at 2026-12-25T03:59:39Z); of the 4 revisions it names, the one that is no ancestor of the running revision is 6210145ae18b, origin/main as its MAIN_DIFF line read it, that act's own revision with documents alone on top. This range moves of the installer two words of the routes that a kept log may name (6 lines), and none of them names a swap limit, a container's memory or nginx: it overtakes none of the five
- MAIN_DIFF (reading 1): main_diff_r63.sh /opt/meddoc-pro/.worktrees/cpt-r63-read-20261225 bad3752da371540c477501a6ecbe90790bb92a3a origin/main --fetch at 2026-12-25T10:30:41Z: fetch rc 0, origin/main bad3752da371540c477501a6ecbe90790bb92a3a, the line after `diff rc` 0 (console /home/claude/cpt-r63-act-20261225/release/act/main-diff-r63-20261225T103041Z.console, sha256 475d765413cf1698)
- OWNER_TOLD: 2026-12-25T10:10:50Z (line 176033 of the session's transcript, the last message of its turn, 4934 characters, sha256 ba4a72b566e6ac6c74a284ed2b66432827052c261f2253fc2855f30e700d0da3, its text kept at /home/claude/cpt-r63-act-20261225/lead/told/told-1.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 176033, 2026-12-25T10:10:50Z) in the transcript read through line 176155 at this fill (the reader positive-controlled: from line 1 it reads the owner's 3 messages of the session)

## Baseline (read-only, `2026-12-25T10:30:38Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r63.sh are binding)

baseline_r63.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r63.sh, baseline_diff_r63.sh and
post_check_r63.sh hold the declared baseline file to this block byte for byte). Its chain, release 6.2's baseline_r62.sh at
its pin and the chain under it, and baseline_r63.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max
0 and memory.max 536870912, exit 0), and its db_hostconfig row holds the database's numbers as they have stood since 2026-12-22 (memory
536870912, memory_swap 536870913), which pre_app_r63.sh requires:

    read_at 2026-12-25T10:30:38Z
    transaction_read_only on
    encounters 245
    revisions 246
    source_files 239
    contexts 106
    routing_runs 116
    provider_runs 693
    provider_runs_sent 657
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 3338
    reports 209
    jobs 852
    jobs_active 0
    users 23
    memberships 21
    workspaces 10
    login_attempts 275
    reference_sources 10
    reference_facts 81792
    studio_migrations 33
    studio_migration_last 0033_legal_hold
    studio_providerexchange 264
    studio_toolcall 173
    studio_findingconfirmation 0
    studio_passagesource 3
    studio_referencepassage 62
    studio_memberanswer 29
    studio_memberanswerrevocation 6
    studio_operatorgrant 2
    studio_operatorrevocation 1
    studio_workerbeat 2
    column studio_clarification.answer_id present
    column studio_decision.modifiers present
    column studio_encounter.client_key present
    column studio_encountercontext.document_date present
    column studio_memberanswer.question present
    column studio_reportartifact.audience present
    member_answers_standing 23
    member_answers_by_value cannot_confirm 17
    member_answers_by_value not_documented 12
    run_participant anthropic appraisal succeeded 4
    run_participant anthropic coding_checker succeeded 178
    run_participant anthropic coding_reader succeeded 178
    run_participant anthropic date_reader succeeded 3
    run_participant anthropic date_referee succeeded 2
    run_participant anthropic date_viewer succeeded 3
    run_participant anthropic interpretation succeeded 3
    run_participant anthropic quote_check succeeded 2
    run_participant anthropic specialty_pages succeeded 18
    run_participant anthropic specialty_ref succeeded 4
    run_participant anthropic specialty_text succeeded 18
    run_participant astra independent failed 2
    run_participant astra independent not_sent 1
    run_participant astra independent succeeded 44
    run_participant astra peer_review succeeded 46
    run_participant fable independent succeeded 45
    run_participant fable peer_review failed 1
    run_participant fable peer_review succeeded 41
    credits_sum 4.452079999999999826
    usage_keys anthropic cache_creation,cache_creation_input_tokens,cache_read_input_tokens,fallback_credit,inference_geo,input_tokens,iterations,output_tokens,output_tokens_details,server_tool_use,service_tier,speed
    usage_keys astra input_tokens,input_tokens_details,output_tokens,output_tokens_details,total_tokens
    usage_keys corti creditsConsumed
    usage_keys fable cache_creation,cache_creation_input_tokens,cache_read_input_tokens,inference_geo,input_tokens,output_tokens,output_tokens_details,service_tier,speed
    encounter_state awaiting_answer 13
    encounter_state extraction_failed 1
    encounter_state needs_clarification 47
    encounter_state needs_review 10
    encounter_state no_codes 4
    encounter_state other_specialty 2
    encounter_state ready 125
    encounter_state ready_for_review 8
    encounter_state reviewed 35
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 178
    run anthropic coding_reader succeeded t f 178
    run anthropic date_reader succeeded t f 3
    run anthropic date_referee succeeded t f 2
    run anthropic date_viewer succeeded t f 3
    run anthropic interpretation succeeded t f 3
    run anthropic quote_check succeeded t f 2
    run anthropic specialty_pages succeeded t f 18
    run anthropic specialty_ref succeeded t f 4
    run anthropic specialty_text succeeded t f 18
    run astra independent failed t f 2
    run astra independent not_sent f f 1
    run astra independent succeeded f t 7
    run astra independent succeeded t f 37
    run astra peer_review succeeded f t 2
    run astra peer_review succeeded t f 44
    run corti primary not_sent f f 4
    run corti primary succeeded f t 13
    run corti primary succeeded t f 81
    run corti second_review succeeded t f 2
    run fable independent succeeded f t 7
    run fable independent succeeded t f 38
    run fable peer_review failed t f 1
    run fable peer_review succeeded f t 2
    run fable peer_review succeeded t f 39
    job analyze succeeded 89
    job appraise succeeded 3
    job assess succeeded 186
    job astra cancelled 3
    job astra succeeded 45
    job astra_peer succeeded 46
    job code failed 18
    job code succeeded 178
    job date succeeded 3
    job extract succeeded 90
    job fable cancelled 4
    job fable succeeded 45
    job fable_peer cancelled 1
    job fable_peer succeeded 41
    job interpret succeeded 3
    job predict succeeded 94
    job question succeeded 1
    job review2 succeeded 2
    runs_unreconciled_unknown 0
    runs_reserved_or_sending 0
    last_audit coding.round_done 2026-12-22T17:06:13Z 235466
    account amir human t owner t
    account ara human t reviewer t
    account brose human t reviewer t
    account demo-reviewer human t reviewer t
    account kasra human t owner t
    account ops-agent agent t  
    account owner human t owner t
    account owner-anesthesia human t owner t
    account owner-bariatrics human t owner t
    account owner-eyes human t owner t
    account owner-neuro human t owner t
    account owner-ortho human t owner t
    account owner-vein human t owner t
    account penayati human t reviewer t
    account platform-operator human t  
    account ramtin human t owner t
    account review-agent agent t reviewer t
    account review-agent-anesthesia agent t reviewer t
    account review-agent-bariatrics agent t reviewer t
    account review-agent-eyes agent t reviewer t
    account review-agent-neuro agent t reviewer t
    account review-agent-ortho agent t reviewer t
    account review-agent-vein agent t reviewer t
    reference_source cms-anesthesia-base-units-2022 cms-anesthesia-base-units 2022 276 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-hcpcs-modifiers-april2026 cms-hcpcs-modifiers April-2026 383 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-january2026 cms-hcpcs-modifiers January-2026 383 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-july2026 cms-hcpcs-modifiers July-2026 384 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-october2026 cms-hcpcs-modifiers October-2026 384 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-mue-practitioner-2026q1 cms-mue-practitioner 2026-Q1 15060 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2026q2 cms-mue-practitioner 2026-Q2 15095 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2026q3 cms-mue-practitioner 2026-Q3 15162 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2026q4 cms-mue-practitioner 2026-Q4 15212 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-pfs-rvu26d cms-pfs RVU26D 19453 40a09bcd128dd18569a0a01e4fc4cffe
    assessments_by_engine cpt-studio-events@3 6
    assessments_by_engine cpt-studio-validation@10 57
    assessments_by_engine cpt-studio-validation@3 12
    assessments_by_engine cpt-studio-validation@4 46
    assessments_by_engine cpt-studio-validation@5 13
    assessments_by_engine cpt-studio-validation@6 15
    assessments_by_engine cpt-studio-validation@7 8
    assessments_by_engine cpt-studio-validation@8 6
    assessments_by_engine cpt-studio-validation@9 23
    contexts_by_version gemini-context@2 3
    contexts_by_version gi-context@1 12
    contexts_by_version gi-context@2 26
    contexts_by_version gi-context@3 19
    contexts_by_version gi-context@4 35
    contexts_by_version gi-context@5 11
    current_context_by_version gemini-context@2 3
    current_context_by_version gi-context@1 12
    current_context_by_version gi-context@2 24
    current_context_by_version gi-context@3 7
    current_context_by_version gi-context@4 31
    current_context_by_version gi-context@5 11
    current_context_by_version none 157
    routing_by_version gemini-routing@2 3
    routing_by_version gi-routing@10 11
    routing_by_version gi-routing@11 8
    routing_by_version gi-routing@12 11
    routing_by_version gi-routing@3 12
    routing_by_version gi-routing@4 38
    routing_by_version gi-routing@5 7
    routing_by_version gi-routing@6 7
    routing_by_version gi-routing@7 7
    routing_by_version gi-routing@9 12
    studio_eventinventory 3
    studio_interpreterhold 0
    studio_interpreterholdrelease 0
    studio_providerhold 0
    studio_providerholdrelease 0
    column studio_assessment.event_inventory_id present
    column studio_assessment.interpretation present
    column studio_encountercontext.earlier_assessment_id present
    column studio_encountercontext.event_inventory_id present
    column studio_eventinventory.appraisal_run_id present
    jobs_reading appraise succeeded 3
    jobs_reading interpret succeeded 3
    jobs_reading question succeeded 1
    runs_interpreter anthropic appraisal 4
    runs_interpreter anthropic interpretation 3
    assessments_new_path 6
    contexts_new_path 3
    decisions_on_current_assessments approve 52 32
    decisions_on_current_assessments reinstate 1 1
    decisions_on_current_assessments reject 6 6
    decisions_on_current_assessments revoke 2 1
    studio_codinground 196
    studio_codinganswer 30
    studio_codedecision 40
    studio_exportartifact 22
    jobs_code failed 18
    jobs_code succeeded 178
    runs_coding coding_checker succeeded 178
    runs_coding coding_reader succeeded 178
    interpreter_holds_standing 0
    categories 7
    category anesthesia fable-coding@1 present
    category bariatrics-weight-loss fable-coding@1 present
    category gastroenterology gi-profiles@3 present
    category neurosurgery fable-coding@1 present
    category ophthalmology-eyes fable-coding@1 present
    category orthopedic-surgery fable-coding@1 present
    category vascular-surgery-vein fable-coding@1 present
    workspace anesthesia Anesthesia present
    workspace bariatrics-weight-loss Bariatrics_(weight_loss) present
    workspace bariatrics-weight-loss West_Medical present
    workspace gastroenterology Gastroenterology present
    workspace gastroenterology Gastroenterology_Associates_of_Beverly_Hills present
    workspace neurosurgery Neurosurgery present
    workspace ophthalmology-eyes Ophthalmology_(eyes) present
    workspace orthopedic-surgery NeuroSpine present
    workspace orthopedic-surgery Orthopedic_Surgery present
    workspace vascular-surgery-vein Vascular_surgery_(vein) present
    member amir gastroenterology Gastroenterology owner t
    member ara bariatrics-weight-loss West_Medical reviewer t
    member brose orthopedic-surgery NeuroSpine reviewer t
    member demo-reviewer gastroenterology Gastroenterology reviewer t
    member kasra gastroenterology Gastroenterology owner t
    member owner gastroenterology Gastroenterology owner t
    member owner-anesthesia anesthesia Anesthesia owner t
    member owner-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) owner t
    member owner-eyes ophthalmology-eyes Ophthalmology_(eyes) owner t
    member owner-neuro neurosurgery Neurosurgery owner t
    member owner-ortho orthopedic-surgery Orthopedic_Surgery owner t
    member owner-vein vascular-surgery-vein Vascular_surgery_(vein) owner t
    member penayati gastroenterology Gastroenterology_Associates_of_Beverly_Hills reviewer t
    member ramtin gastroenterology Gastroenterology owner t
    member review-agent gastroenterology Gastroenterology reviewer t
    member review-agent-anesthesia anesthesia Anesthesia reviewer t
    member review-agent-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) reviewer t
    member review-agent-eyes ophthalmology-eyes Ophthalmology_(eyes) reviewer t
    member review-agent-neuro neurosurgery Neurosurgery reviewer t
    member review-agent-ortho orthopedic-surgery Orthopedic_Surgery reviewer t
    member review-agent-vein vascular-surgery-vein Vascular_surgery_(vein) reviewer t
    password_hashes_digest c3bb9b420b6c420fea96ad8c7be8f310248b8f60deba2982cfa31936ed1d6936
    operator_grant ops-agent ended
    operator_grant platform-operator standing
    audit_event account.provisioned 15
    audit_event answers.recorded 24
    audit_event assessment.created 186
    audit_event assessment.recompute_queued 12
    audit_event assessment.refreshed 20
    audit_event bulk.date_queued 3
    audit_event bulk.file_sent 5
    audit_event coding.round_done 178
    audit_event coding.round_failed 18
    audit_event coding.round_queued 196
    audit_event context.changed 17
    audit_event decision.recorded 103
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 245
    audit_event encounter.service_date_corrected 2
    audit_event encounter.service_date_needed 1
    audit_event encounter.service_date_read 3
    audit_event export.created 22
    audit_event export.reused 2
    audit_event member.password_changed 7
    audit_event operator.member_added 6
    audit_event operator.password_reset 3
    audit_event operator.specialty_added 2
    audit_event operator.viewed 134
    audit_event operator.workspace_created 3
    audit_event pipeline.resumed 8
    audit_event pipeline.stopped 8
    audit_event provider.count_failed 12
    audit_event provider.counting 394
    audit_event provider.finished 657
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 657
    audit_event quotes.checked 2
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    audit_event specialty.checked 18
    audit_event specialty.code_it 4
    sessions 0
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 1311
    r1_table studio_accessrecordrepeat 97
    r1_table studio_securityevent 50942
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 9
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 0
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870913 shm 134217728
    encounters_coded 156
    encounters_round_state_outside_eight 2
    jobs_code_active 0
    table_rows studio_encounter 245
    table_rows studio_providerrun 693
    table_rows studio_codinground 196
    table_rows studio_accessrecord 1311
    table_bytes studio_encounter 311296
    table_bytes studio_providerrun 20054016
    table_bytes studio_codinground 2318336
    table_bytes studio_accessrecord 1630208
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-24T19:18:27Z
    last_maintenance_weekly 2026-12-23T19:06:11Z
    web_db_connections 4
    web_db_connection_ages 1985,1924,1527,1162
    table_rows studio_codinganswer 30
    table_rows studio_user 23
    table_bytes studio_codinganswer 147456
    table_bytes studio_user 65536
    r3_table studio_diagnosisrelease 3
    r3_table studio_diagnosiscode 294775
    r3_table studio_foundanswer 0
    r3_table studio_foundansweraction 0
    r3_table studio_answerhold 0
    r3_table studio_answerholdrelease 0
    r3_column studio_codinground.diagnoses present
    r3_column studio_codinground.diagnosis_reference present
    r3_column studio_codinground.answer_result present
    r3_column studio_codinground.automatic_from_id present
    r3_column studio_codinganswer.replaces_found_id present
    r3_column studio_codinganswer.chosen_from_id present
    index icd10cm_code_prefix valid:studio_diagnosiscode
    index studio_run_round3 valid:studio_providerrun
    r3_indexes 22
    r3_indexes_invalid 0
    r4_table studio_billingaccount 0
    r4_table studio_billabledocument 0
    r4_table studio_ledgerentry 0
    r4_table studio_monthlybill 0
    r4_table studio_fundsrequest 0
    index studio_funds_request_account valid:studio_fundsrequest
    index studio_ledger_account_bill valid:studio_ledgerentry
    index studio_ledger_account_time valid:studio_ledgerentry
    r4_indexes 23
    r4_indexes_invalid 0
    r4_ledger_reversals 0
    r4_accounts_with_rows 0
    r41_column studio_workspace.added_specialties present
    r41_column studio_codinground.specialty_check present
    r41_column_set studio_workspace.added_specialties 2
    r41_column_set studio_codinground.specialty_check 22
    r41_password_others fedb47faa417f6e44820ff5ceeed0a46dbb7f62c23be07fa05277151b581e9df
    r41_password_set owner-vein usable
    r41_password_set review-agent-vein usable
    r41_password_set owner-bariatrics usable
    r41_password_set review-agent-bariatrics usable
    r41_password_change owner-vein t
    r41_password_change review-agent-vein f
    r41_password_change owner-bariatrics t
    r41_password_change review-agent-bariatrics f
    r42_migrations dictation 9
    r42_migration_last dictation 0009_signature_passkey
    r42_table dictation_audiosegment 0
    r42_table dictation_dictation 0
    r42_table dictation_dictationaccess 10
    r42_table dictation_dictationhold 0
    r42_table dictation_dictationholdrelease 0
    r42_table dictation_dictationjob 0
    r42_table dictation_dictationlink 0
    r42_table dictation_dictationrun 0
    r42_table dictation_notedecision 0
    r42_table dictation_notedraft 0
    r42_table dictation_noteedit 0
    r42_table dictation_notefile 0
    r42_table dictation_notesignature 0
    r42_table dictation_printname 0
    r42_table dictation_transcriptversion 0
    r42_table dictation_vendorcopydeletion 0
    r42_table dictation_vendorcopydeletiondone 0
    r42_content_types dictation 18
    r42_permissions dictation 72
    r42_workspace_id bariatrics-weight-loss 187a392d-29a7-4852-850d-16b61a2eba13
    r42_workspace_id bariatrics-weight-loss 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde
    r42_workspace_id gastroenterology a2ce9b87-5a80-46fa-89f7-8eb30b18e527
    r42_workspace_id gastroenterology ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8
    r42_workspace_id neurosurgery c19e918c-e640-4a8d-b11a-c27723bc861d
    r42_workspace_id orthopedic-surgery 49680997-2a2e-450b-8140-5109105f95bc
    r42_workspace_id orthopedic-surgery 22d897fa-f6b7-4ebf-80ec-d33ba181b236
    r42_workspace_id vascular-surgery-vein a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d
    r42_access anesthesia on
    r42_access bariatrics-weight-loss on
    r42_access bariatrics-weight-loss on
    r42_access gastroenterology on
    r42_access gastroenterology on
    r42_access neurosurgery on
    r42_access ophthalmology-eyes on
    r42_access orthopedic-surgery on
    r42_access orthopedic-surgery on
    r42_access vascular-surgery-vein on
    r42_security_events dictation.sweep 50851
    r42_security_events dictation.access_set 10
    r42_app_role_super cptstudio t
    r42_indexes dictation 64
    r42_indexes_invalid dictation 0
    r43_jobs_date 3
    r43_runs_date 8
    r43_bulk_documents 3
    r43_bulk_states 0
    r43_bulk_events 12
    r43_bulk_rate 0
    r44_column dictation_dictation.choose_mode varchar(10)/not-null/'doctor'::character_varying
    r44_choose_mode_not_doctor 0
    r44_state choosing 0
    r44_job pick_type 0
    r44_job check_table 0
    r44_run pick_type 0
    r44_run check_table 0
    r44_event dictation.type_counting 0
    r44_event dictation.type_count_failed 0
    r44_event dictation.type_sending 0
    r44_event dictation.type_finished 0
    r44_event dictation.type_read_again 0
    r44_event dictation.type_picked 0
    r44_event dictation.type_asked 0
    r44_event dictation.type_waits 0
    r44_event dictation.type_chosen 0
    r44_event dictation.table_checked 0
    r44_event dictation.table_check_resent 0
    r44_event dictation.table_check_resend_refused 0
    r44_event dictation.table_check_requeued 0
    r44_event dictation.note_labels_counted 0
    r44_claimed decisions 0
    r44_claimed edits 0
    r44_template_dictations vein.duplex@3 0
    r45_column studio_codinground.page_facts jsonb/null/none
    r45_column_set studio_codinground.page_facts 30
    r45_drafts_checked 0
    r46_access 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde on
    r46_access 187a392d-29a7-4852-850d-16b61a2eba13 on
    r46_access 22d897fa-f6b7-4ebf-80ec-d33ba181b236 on
    r46_access 49680997-2a2e-450b-8140-5109105f95bc on
    r46_access a2ce9b87-5a80-46fa-89f7-8eb30b18e527 on
    r46_access a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d on
    r46_access ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8 on
    r46_access c19e918c-e640-4a8d-b11a-c27723bc861d on
    r46_access d5b0242e-83cc-44dd-b2c7-d7c3f10996aa on
    r46_access ff9fa40e-fcc2-40b2-87d0-ee74f24089c5 on
    r46_workspace 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde bariatrics-weight-loss
    r46_workspace 187a392d-29a7-4852-850d-16b61a2eba13 bariatrics-weight-loss
    r46_workspace 22d897fa-f6b7-4ebf-80ec-d33ba181b236 orthopedic-surgery
    r46_workspace 49680997-2a2e-450b-8140-5109105f95bc orthopedic-surgery
    r46_workspace a2ce9b87-5a80-46fa-89f7-8eb30b18e527 gastroenterology
    r46_workspace a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d vascular-surgery-vein
    r46_workspace ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8 gastroenterology
    r46_workspace c19e918c-e640-4a8d-b11a-c27723bc861d neurosurgery
    r46_workspace d5b0242e-83cc-44dd-b2c7-d7c3f10996aa anesthesia
    r46_workspace ff9fa40e-fcc2-40b2-87d0-ee74f24089c5 ophthalmology-eyes
    r46_password_others c153d3ddb5c7f4d366f5c469d50d2f92fc7642f0d1d64370db5e3700b1fb0e06
    r46_password_set owner-eyes usable
    r46_password_set review-agent-eyes usable
    r46_password_change owner-eyes f
    r46_password_change review-agent-eyes f
    r48_password_others 006fc64f452d840b0d0ebfadd4b587c7586c4e174c8993b7fc9e68c4d87d151e
    r48_password_set owner-anesthesia usable
    r48_password_set review-agent-anesthesia usable
    r48_password_change owner-anesthesia f
    r48_password_change review-agent-anesthesia f
    r61_table studio_legalhold 0
    r61_table dictation_recordingkey 0
    r61_content_types studio 62
    r61_permissions studio 248
    r61_dictation recording_now 0
    r61_dictation jobs_active 0
    r61_dictation runs_reserved_or_sending 0
    r61_dictation runs_unreconciled_unknown 0
    r61_dictation holds_standing 0
    r62_column dictation_notesignature.passkey_id uuid/null/none
    r62_passkeys for_signing 0
    r62_passkeys signatures 0
    r63_table dictation_practicedetails absent
    r63_column dictation_dictation.adds_to_id absent
    r63_column dictation_notesignature.practice_details_id absent
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-18T06:58:43.560974347Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r63.sh holds it before app
and post_check_r63.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:bad3752da371; converter replaces release
  6.2's converter with the revision's image, its two numbers release 6.2's (1610612736 and 1610612737 bytes).
- app: the migrate applies the two migrations while release 6.2's pair serves, each in a transaction of its own. The first adds the column to
  dictation_dictation, its foreign key and its index, and holds that table against everybody, so no dictation is read or written meanwhile. The
  second makes the new table, adds the column to dictation_notesignature, their foreign keys and their indexes: it holds that table against
  everybody, so no signature is read or written meanwhile, and studio_membership against whoever writes one, as adding a member or changing
  what one may do does, while everybody goes on reading it. At release 6.2's after reading the two tables of Dictation held no row, and
  studio_membership 21. It waits at most 5 s for a lock and tries again, three times at most; the first applied and the second not is a state
  that RUNBOOK-r63.md item 12 names. Django writes the two migrations' rows, one content type and four permissions, the new table's: no
  reference row and no beat row; the stored states recomputed, none changed; no export made. The containers web and worker replaced 9150 ->
  9151, each given the nine names of "Coding models at install:" beside release 6.2's seven feature settings, and in either environment one
  value moved, CPT_STUDIO_RELEASE_SHA, the image's own, which names the revision, and no name is added or taken out:
  CPT_STUDIO_FILES_KEK_FILE=/run/cpt-studio/files-kek.env and the one file it names, /etc/cpt-studio/files-kek.env, bound there read-only,
  are in these two containers and in no other, as in release 6.2's pair. The installer gives them because this host has the file as it was
  made (a regular file, 10150:10150 0400); whether the pair before had it, it asks only of a release that seals, and this one does not
  (CPT_STUDIO_CONCURRENT_DOCUMENTS 8 and CPT_STUDIO_DOCUMENT_CEILING_USD 25 as before); every limit of either container release 6.2's - the
  web 1073741824 and 1073741825, the worker 2684354560 and 2684354561, memory.swap.max 0 in each one's own cgroup; quillmd-cpt's upstream to
  9151 (STAGE_9151); release 6.2's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads, the one of `/signed/` among them - all of
  the automated practice's own, and written after the post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

Eight rows, the two migrations' own, each as baseline_r63.sh prints it, its value before app and after (RUNBOOK-r63.md item 10's awk
reads exactly these eight into EXPECTED):

    r42_migrations dictation 9 11
    r42_migration_last dictation 0009_signature_passkey 0011_practice_details
    r42_content_types dictation 18 19
    r42_permissions dictation 72 76
    r42_indexes dictation 64 68
    r63_table dictation_practicedetails absent 0
    r63_column dictation_dictation.adds_to_id absent uuid/null/none
    r63_column dictation_notesignature.practice_details_id absent int8/null/none

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r63.py's list, which pre_app_r63.sh,
baseline_diff_r63.sh and post_check_r63.sh all carry - are not compared by number; post_check_r63.sh alone sets aside
r4_table studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r63.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r63.sh judges every sweep since the Baseline reading by its content
(thirteen counts, release 6.2's worker's and the revision's alike: the standing ones one set throughout and every other 0). Release 4.3's
r43_bulk_rate - the bulk upload's rate windows - falls with no member's use when the daily maintenance removes the windows older than a day,
so baseline_compare_r63.py before app and post_check_r63.sh after it take it as a count that may only fall (a rise DIFFERS). Every other row
of the reading is unchanged - release 4.2's dictation rows but the declared ones (every table of a dictation, each a count its doctors' use
left), release 6.1's five of Dictation's use (r61_dictation: nothing under way, no outcome unknown, and the vendors' holds that stand) and
its two tables' (r61_table), release 6.2's of its column and of the passkeys (r62_column; r62_passkeys: those set up for signing and the
signatures that name one, both 0), no practice with a key of its stored files (r1_table studio_filekey 0), release 4.3's other five bulk
rows, release 4.4's rows, release 4.5's rows (the count of stored page checks among them), release 4.6's rows (every workspace's Dictation
switch row, all ten `on`, and category, workspace by workspace - r46_access and r46_workspace; the eyes accounts' password rows), release
4.8's rows (the anesthesia accounts' password rows and every other account's digest - r48_password_*), the reference sources and their facts
(10 and 81,792) - and the clinical counts - encounters, documents, rounds, runs, answers, decisions, exports, dictations - identical, and
the members and accounts as before (a password changed in the window is a finding). A dictation begun, spoken into, signed or discarded in
the window moves rows of this kind, as an upload does: it is named and it stops the act, before app and after it, and is never set aside.

## After the install: the live check (ordinary use, not a phase)

After post_check_r63.sh ends `post-check exit 0`: `live_check_r63.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 6.2's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk, read
first as the agent and held to that count; the review dialog's hidden page paragraph; release 4.6's plain page words, its
upload name rule and the shell's accept list; release 4.7's quote check words; release 4.8's anesthesia words; and release 5.1's,
the sentence beside a mark that the second reading placed) - every word cut from the revision's own app.js,
never retyped. Release 6.3's: /api/session with the revision's client header (customer-2026-12-27) 200
and release 6.2's (customer-2026-12-26) 409 client_outdated - a page of release 6.2 left open is told to reload. The shell names the
revision's hashed app.js, which moved, with styles.css, billing.js, bulk.js and bulk.css, and the revision's hashed dictation.js,
dictation-worklet.js and dictation.css, which moved, and signed.js, which is new, are read by their URLs - HEAD, signed out: no page of
Dictation's gate that the agent may open names the first two - each 200 and immutable, those that did not move by release 6.2's own names
(app.js 4717e59061b7, styles.css 100ec5fa47e4, dictation.js fb97746fb80c, dictation-worklet.js bf5eced673c5, dictation.css 1e042aba5891, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f, ops.css cdc57bb4ba2c, ops_session.js eba2fd45af53, signed.js 488ca5deb6d7 - app.js, dictation.js, dictation-worklet.js and dictation.css moved, signed.js new, the others release 6.2's own; each the md5 (first 12) of the revision's blob, recomputed at this fill). Rows are new for two addresses, asked for with GET alone: the practice's details, unknown (404) to the agent and signed
out, as Dictation's others are; and the text of a signed document at an address that names none, which is unknown to the agent and leads a
visitor to the sign-in, as the PDF and the Word file of one do. Release 6.2's rows of the passkeys' four addresses stand, and release 6.1's
five of `/signed/`: signed out, `/signed/` leads to the sign-in and back; as the agent, an active member who may not dictate, it is 200 with
its heading, and with its documents or the words of an empty list, of which only the number is printed; the main page links to it exactly
where it lists one; it names the revision's dictation.css and ops_session.js, and signed.js too; and that ops_session.js, by its hashed
name, is 200 and immutable. The page asked for is recorded as a read, a row of the automated practice's own. The live check opens no
document and sends nothing new as the GI agent, which sends no POST but its own sign-in and sign-out. It does not see a coding model, one of
Dictation's agents, a library or a limit, nor an addendum, a letterhead, a legal hold, a recording's key, a passkey or the key of the stored
files: pre_app_r63.sh and the post-check read those, in the image, in app's receipt, in the containers and in the database. No live walk is
planned: no account the lead can sign in with on live may dictate (release 4.4's act report; D689), and a real doctor's visit is never one
to test with (AGENTS.md: production verification - never a real doctor's visit); what stands for it is the branch's browser tests of
Dictation's page (BROWSER_GATE), the server's own tests, and the agents' own test (D1305, D1307). The post-check log it takes is the newest
post-check-r63-<stamp>.log in act/ (release 4.6's review, R3: a later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r63-act-20261225/release/live_check_r63.py --tree
<act>/cpt-studio --revision bad3752da371540c477501a6ecbe90790bb92a3a --mode live --agent-credentials <the GI agent's flat file> --post-check-log
<the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r63.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 6.2 printed them and two new, the
practice's details and a signed document's text; any 5xx of the new web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; every account's password hash, membership and workspace; the studio and dictation
migrations but the two declared; release 4.2's dictation tables, and their rows but by a doctor's use; every workspace's switch row; release
4.3's bulk rows; release 4.4's, release 4.5's, release 4.6's and release 4.8's rows; every reference source and its facts; the stored codes,
statuses, quotes, citations, page checks, reports and exports (no export made, no stored PDF made again at install); the seven feature
settings; the nine coding models; the coding figures; every static file but app.js, dictation.js, dictation.css and dictation-worklet.js,
and signed.js, which is new; the speech key's copy and the coder's copy (unrotated; read only by the application's own loaders: app's two
checks of their form, the worker, and the two free token counts); every variable of the web's and the worker's environment but
CPT_STUDIO_RELEASE_SHA, the image's own, with no name added and none taken out; the files either is given; every limit of the web, the
worker and the converter; nginx's quillmd vhost and every co-tenant; the database container, its two numbers and its limit among them; every
file of /etc/cpt-studio/, the key of the stored files with its name, its owner and its mode among them; release 6.2's image (kept: the
switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; the free token counts of claude-opus-5-6 and
claude-haiku-5-5 with the installed key answered, and PRE-APP PASS, before app (exactly the two migrations pending, neither the table nor a
column of theirs there yet; no dictation under way; the image's own library, agents and two package versions; the database's numbers
536870912 and 536870913 with memory.swap.max 0; release 6.2's pair on 9150 with 8 documents at once, its worker the declared memory before,
and each of the two with the key of the stored files, no job queued or running, release 4.6's and 4.8's rows as their use left them); verify
ok; post-check exit 0 (the eight declared rows and no other but the set-aside ones; THE KEY OF THE STORED FILES in app's receipt, and in the
web and the worker, each with that one file read-only and the setting that names it, in neither the converter nor the database; THE NINE
CODING MODELS as declared in app's receipt and in both containers, none missing, none more; the seven feature settings in the receipt and
both containers and neither check's effort; the coding figures 8 and 25; pypdf 7.4.2 and sqlparse 0.6.1 in the web and in the worker
themselves; the web's, the worker's and the converter's two numbers one byte apart, memory.swap.max 0 in each one's cgroup and
MemorySwapMax=1 in each one's systemd unit, which a daemon-reload of the host puts back; every workspace's switch row as before; release
6.2's pair replaced 9150 -> 9151); live check exit 0; the access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 6.2's pair serves throughout; the new converter speaks the converter's protocol -
  release 6.2's worker takes any CPT Studio converter that runs: install.py converter_problem with no revision).
- From app on: `act_r63.sh switch-back` to release 6.2's kept pair, its web on 127.0.0.1:9150 (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`); quillmd-cpt back to STAGE_9150. Before it the
  lead asks the members to stay off - all ten practices have Dictation -, takes the read of switchback_read_r63.sh and records the decision
  on it. act_r63.sh refuses it where the decision does not name the newest read, where that read is more than 900 s old or failed halfway,
  and where it found a practice's file key (limit 2). Nothing of the database is undone: the two new columns and the new table stay, and
  release 6.2 does not read them. Release 6.2's pair is given the key of the stored files, as it has it now. Its limits, the ones a person
  would meet told to the owner before the commit:
  1. release 6.2's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer) - Dictation Studio shows, and nothing is transcribed, written,
     checked or corrected until a forward install: whatever asks for it ends as not available, with nothing sent; it
     codes 8 documents at once and runs its worker under 2560m, as before;
  2. WHAT REFUSES IT. (a) An unknown coding run touched since app, until the owner reconciles it on admin.quillmd.com (release 4.2's limit,
     kept); an unknown read of the specialty check or of the quote check does not. (b) A key of the stored files whose file no longer stands
     as it was made (a regular file, 10150:10150 0400), because release 6.2's pair is given it, and in act_r63.sh a practice with a file
     key, of which there is none while the sealing is off. A practice under a legal hold refuses it no more, because release 6.2 reads the
     holds; nor does a batch waiting for its date, because release 6.2 runs the date stage;
  3. NO MODEL MOVES BACK, because none moved. The switch-back gives release 6.2's web and worker the line "Coding models before"
     above, release 6.2's own nine read from its own installer in git - refused before anything starts if they cannot be read -,
     and its receipt records them (`coding_models`): the same nine as the line at install. So it is no way back from
     claude-opus-5-6, which both releases ask for the same sends;
  4. every document queued for coding, or still in its specialty check, stops: the switch-back's close ends its round, and it goes on only
     by a person's Resume, or by Try again where a reading of it had failed. One whose coding reads have begun is finished first - the
     switch-back waits for the worker, up to 60 minutes - and keeps its codes; on a scan its quotes are then not read again, so the ready
     codes that rest on them wait for a person. A document of a bulk upload still waiting for its date of service is not stopped: release
     6.2's worker reads the date and codes it by itself. What a resumed round has paid for is kept: the specialty check's reads, a second
     reading of its quotes, and a first reading, whose second goes to the model that made the first (R49-4). Try again starts a new round,
     which reads the document again, under either release;
  5. A NOTE MADE BY RELEASE 6.3 OPENS UNDER RELEASE 6.2. The form of a note, its kinds, its steps and its states are the same in both, so
     nothing a doctor dictated is lost. A step whose send is out is finished by release 6.3's worker before it stops; one still in line
     is ended by release 6.2's with nothing sent. A dictation in line for its words fails, its recording kept; one in line for its kind
     asks its doctor to choose it, and the writing then ends as not available; one in line for its first writing fails. A document in
     line to be written again or corrected stands in review as it stood. One whose check was in line, a document just written among
     them, stands in review marked "Not checked against your words", and Sign stays off until its doctor presses "I compared it myself"
     or has it checked after a forward install. What was not done can be asked for again after a forward install.
     PASSKEYS ARE ASKED FOR THERE AS HERE: release 6.2 knows them, and the console removes them there too.
     A SIGNED ADDENDUM stays a signed document of its own there, its files open to every member; it is never coded, and the document it adds
     to says nothing of it. ONE NOT SIGNED YET is an ordinary dictation there: it could be signed without the line that names its document,
     and, though no agent writes there, one that its doctor writes themself would be coded too; so its doctor is told to discard it and to
     dictate it again after a forward install. A DOCUMENT IS DISPOSED OF from this revision's checkout for as long as release 6.2 serves, because
     that release's own disposal of one that has an addendum ends with nothing destroyed. THE LETTERHEAD: what was signed keeps what it
     printed; what is signed there prints the practice's name alone, and nobody reads or changes the details until a forward install.
     Release 6.2's page says that it works in desktop Chrome and Edge only, and it was tried in no other browser;
  6. NOTHING STORED OF CODING READS OTHERWISE. No file that writes, asks or reads a request of coding moved, so release 6.2 reads every code,
     quote, reading, box, note of the coder's, page check, report and decision as release 6.3 does, and looks for a paid answer by the same
     words; no anesthesia practice closed. Its page of a coded note says nothing of an addendum to it. An open page reloads once: release
     6.2's web answers a page of release 6.3 with its 409. switchback_read_r63.sh lists the runs and rounds of limits 2 and 4, and the
     dictations of limit 5, by id before the decision, and the addenda not signed yet among them; it counts the signed addenda, the entries
     of practices' details and the signatures that printed one, the passkeys and the signatures that name one.
- The no-swap limit stays through a switch-back: this release's installer makes it, as release 6.2's own does, so release 6.2's web and
  worker are started with the one byte too, and the database keeps its number. The switch-back itself reads no number and no cgroup of the
  database, so a reset of that limit does not hold it up: the limit is restored afterwards.
- An app that did not end exit 0, or whose log has no exit line: its receipt first, then ops/INSTALL.md's Recovery notes for the state it
  names (where release 6.2's pair still serves, first which of the two migrations were applied: RUNBOOK-r63.md item 12) - a new pair that
  already serves is kept and app run again; that second app replaces release 6.3's own pair and moves the web 9151 -> 9150 (STAGE_9150), so
  the post-check's ingress line and app's two lines about the pair and the ports are UNEXPECTED for that reason alone and are judged by hand
  beside the first app's receipt, the live check's rows are read by hand, one for one, and a switch-back then puts release 6.2 on 9151;
  rollback-app, by hand through the door, only for the layouts named there, the database judged row by row first (RUNBOOK-r63.md item 12).

## Known limits

- **Release 6.0's limits on what Dictation's agents write still stand**, because for every document but an addendum no instruction moves,
  and no model, effort or library file at all; they are in its own declaration
  (docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md). The two that weigh most:
- **The agents were tested on made-up dictations, and read by one reader.** No whole note was written in 41 of the 49 specialties. A
  correction inside a whole run, a change asked for in words, and the check of a document that the doctor wrote themself were not tried with
  real sends; no person's voice was in that test. What stands against a mistake there is the check, the doctor's own reading, Sign, and that
  only made-up patients may be dictated.
- **What was tried of an addendum with the agents' real sends**: nothing: no addendum has been written or checked by the real agents yet (nothing was sent to a paid service; by hand with fresh agents on 2026-12-25, on the final wording: twelve made-up addenda (the four of the set and eight more, seven of those with earlier addenda) and five planted documents: every fact right, ten of ten planted mistakes found; five addenda with one mistake each given to the checking agent alone: all found). What stands beside it is the server's own tests, in which the
  agents' answers are made up, the doctor's own reading, and Sign.
- **An agent can be wrong, and code does not judge what it wrote** (DA-5). What the check doubts is put to the doctor; what it misses is
  theirs to see. A line that the doctor typed and then had moved under another heading may be asked about once more.
- **Of the five findings kept there, two still stand** (D1310). Where the end of a send could not be written down, the database having
  failed twice in a row, the page says for some ten minutes that it "has been looked at since" and offers Try again, and for a document Write
  it yourself. The server refuses both until the worker marks the send, and from then on the page says what is so. And where the only line
  of a part without a heading is to be written anew in its place, the card may say "To move at the beginning", or "at the end", though the
  line stays where it is; its words are right.
- **Only the last step refused at a dictation's limit is remembered.** When a check and then a change are refused there, the page offers the
  check again; it is refused again, and nothing is sent.
- **With one document open in two windows, or on two computers, a change already made from one can still stand in the other's box**, and
  sending it again makes it and costs it twice. **One that was not made can be gone from the box**, and Sign then opens without it. So a
  document is worked on in one window.
- **If a hold is set while a doctor has the Dictate screen open, Discard is still there.** Pressed, it loses the sound that had not reached
  the server, and the page says so; on another screen it says that this was the dictation they left.
- **A correction that the agents try by themselves and cannot make has no notice of its own.** After a check they correct once, unasked,
  what it found. Where that gives no answer the doubts stay listed for the doctor to settle, and only where the dictation's limit stopped it
  does the page say so. One that the doctor asked for is always said.
- **The legal hold, the recording's key and a passkey for signing have never been used on live.** None is set and none is made at install;
  what stands for them is the tests, and for the first two release 6.1's rehearsal. A hold does not call back a recording already sent to
  the speech vendor, or a deletion already asked of it. It stops deletions: what a member changes without deleting is not kept as it was.
- **No copy of the database is made before or by this act, and none is made on a schedule**: what a hold keeps is kept on this server alone.
  Should there ever be a backup, it knows only the holds of its own day, so after a restore they are set again before anything serves
  (ops/INSTALL.md, "Restoring the database"); and one from before a recording's deletion holds that recording's key too, if it had one.
- **Until a doctor has set up a passkey, their signature proves what it proved before**: that somebody pressed Sign in their session. Nobody
  is made to set one up while only made-up patients are allowed; from the day real ones are, every signature needs one (DA-16).
- **Whoever has set up a passkey once always needs one to sign**, also after CPT Studio removed it: nobody can turn that off for them.
- **The passkey is asked for at a signature, not at the sign-in**: whoever has the password still signs in and reads.
- **A passkey was set up and used in Chromium with a device that the browser plays, not in Firefox or
  WebKit, and not yet with a person's own phone or computer.** Where the browser cannot use one the page
  says so and names the current browsers, and a doctor who has one cannot sign there. A doctor whose only
  passkey is on another computer cannot sign on this one until they have added a phone or a security key there; otherwise CPT Studio removes
  the passkey and they set up the next with their password.
- **When setting one up fails after the doctor has left that screen, nothing says so**; the list shows no new passkey.
- **After one lost device a doctor sets up every device anew**: the console removes all of a person's passkeys at once, because nothing
  tells which one was lost. That goes for everyone but a platform operator, whose own go with the installer's reset of their second factor.
- **The key of the stored files is held, not used.** What stands for the sealing is the tests. Release 6.2's act made the key and showed that
  the application reads it; this one shows that the new web and worker are given its file. No read of this act tells which key that file holds,
  or that it holds one, because its kind, its owner and its mode alone are judged: before the release that seals, its fingerprint is held
  against release 6.2's files-key receipt and the owner's safe copy. Until the owner has taken their safe copy the key is on this server alone.
  Nothing depends on it yet; were it lost before a file is sealed, the installer would make another.
- **`verify` judges no key of the stored files.** A pair without it passes there; app's receipt and the post-check are what judges it.
- **A report that was damaged on the disk stays in the record beside the new one**: a practice's export that holds it is refused, and a
  document's bundle until its report is made again. Release 6.1 gave the damaged file out without saying so. Live's 22 stored reports were
  all the recorded ones on 2026-12-24.
- **A held practice stays held through a switch-back**, because release 6.2 reads the holds. A release before 6.1 knows none: never run its
  installer while a practice is held.
- **The browser tests open the page of signed documents with one addendum on it, and press no "Copy text"**: what stands for that button is the
  tests of the two pages' code. The empty list, Older and Newest and a damaged file's page are opened by the server's tests alone.
- **Dictation was tried in three browsers' engines on this server, not on a real phone or tablet**: a call, a lock and a headset were played by
  the tests, an iPhone's own microphone question and its passkey sheet by none, and what a real one does nobody has seen yet (DA-20). In
  Firefox and WebKit the microphone of the tests is one that the test makes.
- **Twelve smaller limits of the recording stay as they are**, found by its reviews and accepted on 2026-12-25. (a) Two windows of Safari
  recording side by side: one of them may be left without sound and say so. (b) A headset that gives no sound at all in a pause of three seconds
  shows "No sound comes from your microphone" until the next word. (c) A screen left open on one device while another goes on with the same
  dictation: its next take is refused and said, nothing is mixed. (d) After a Discard that the server refused, "not kept" may be said of a last
  piece that arrived after all, or that was still on its way and is stored a moment later; the clock then shows it. (e) A Finish that fails
  after its screen was left is not said on the new screen; the list shows the dictation as still recording. (f) A Discard whose answer was
  lost, and that the server carries out late, takes with it what was recorded since. (g) "The recording is not reaching the server" may stand
  for a moment while a Discard waits for its answer. (h) At the sixtieth piece, with the connection down at that moment and Finish pressed at
  once, the sentence that the dictation holds the most pieces may not be said; that the recording stopped is said. (i) At a microphone rate of
  192 kHz high tones come out lower than they were; no phone or headset known to us uses it. (j) A piece of a dictation that arrives only
  after its Discard was refused, and after the dictation was opened again: the next take gets the same number, is refused, and that is said.
  (k) A dictation deleted on another device while its last piece is on its way and the doctor is already on the list: that piece goes with the
  dictation, and nothing is said. (l) A piece that was stored, whose answer was lost and that the page sends again just after CPT Studio was
  updated or switched back: the page says it was not kept, though the server has it; the clock after the reload shows it.
- **A document is not coded again together with its addenda** (DA-18): where an addendum changes what was done, no code changes, and the page
  of the coded document says that it was coded without it.
- **Nobody is notified of an addendum**: the list of documents, the approval of one and its downloaded report do not show it, only the coded
  document's page does, when it is opened again. A doctor whose addendum changes what was done tells whoever bills.
- **Only the doctor who signed a document adds to it** (DA-18), so nobody adds to one whose doctor has left the practice.
- **An addendum begun and not signed stands in the doctor's own list alone**: the first document's page does not name it and lets them begin
  another.
- **An addendum prints the first document's header again**, a mistake in it included; the correction stands in its text.
- **After a switch-back an addendum can keep what release 6.2 gave it**: one that its doctor went on with there keeps that release's title and a
  header changed there, and one whose date of birth was emptied there cannot be signed. "Write it again", once this release serves again, gives
  back the title and the header it had. A page of this release still open while release 6.2 serves says under Practice details that Dictation
  is not available, until it is reloaded.
- **Nothing checks an address, a phone or a fax**: they print as an owner of the account typed them, and there is no logo (DA-19).
- **Under Practice details a message may be replaced by a later one or said twice.** Where a Save and the next read both fail, nothing says that
  what was typed may not be saved, though closing the page still asks.
- **A practice's disposal and a document's started at the same moment can stop each other**: the database ends one of them, which is undone
  whole with nothing destroyed and is started again where it is still needed. A certificate may read "Files deleted: 0 of 3" where the
  worker's sweep had taken the files first; none remains.
- **The page of signed documents shows a document's signer alone where this release cannot read its draft**; its files hold the rest. Live
  has no such document: release 6.2 writes the form this release reads.
- **Dictation is for made-up patients alone**, until the five items of dictation/owed.py are done and the contracts with the two vendors are
  signed.
- **That the limit outlives a real daemon-reload has been seen on the database, not yet on the web, the worker or the converter**. The
  host's daemon-reload of 2026-12-22, 20:42:25Z, left the database's at 0. All four read 0 on 2026-12-24 at 06:36:37Z, some twenty minutes
  after the host had restarted many of its services; whether a daemon-reload was among that could not be read (D1306). post_check_r63.sh
  reads in the systemd unit of each of the other three the line a reload puts back, MemorySwapMax=1. Were the database's lifted all the
  same, every reading of the baseline would say so (SWAP RESET).
- **What already stood in the swap file stays there** until it is used or its container is replaced: 4,079,616 bytes of the database's
  memory, as read at release 5.2's act.
- **A document in line at the switch goes on under this release.** pre_app_r63.sh requires no job queued or running, so this is a
  document sent in the minutes between its reading and the switch, against the stay-off. What it has paid for is kept: no request of coding
  moved.
- **So does a dictation begun in those minutes**: its form, its steps and its states are the same in both releases. Its doctor meets the
  reload at the page's next request ("What the owner and members see after the install"); a step of its agents that was under way when the
  old worker stopped is finished by that worker first.
- **The live key's access to the two models** is read once more before app because the read is free and what it guards is every practice:
  were the account refused claude-opus-5-6 or out of credit, coding would stop everywhere, and a switch-back would not help, because release
  6.2 asks the same model. Refused claude-haiku-5-5, a dictation still gets its document, but its doctor has to choose the kind each time.
  No script of the package makes the counts or would say they were not made.
- **Release 6.0's limits on how documents are coded still stand**; they are in its own declaration
  (docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md). Among them: every paid test was made on made-up documents, one run
  each, and no real doctor's document was tried; the bulk upload's date reads and the document search stay on claude-fable-5-2, because
  nobody has tested them on claude-opus-5-6; a damaged PDF can read otherwise than in release 5.1.
- **The switch-back** is read in both releases' code and rehearsed on a test copy. It was never made
  on the live host with this pair.

## What is not claimed

- That Dictation may be used for a real patient.
- That a stored file is encrypted: none is, and this act encrypts none.
- That the agents hear, write or check every kind of the 510 well: release 6.0's declaration says what was tried.
- That CPT Studio's libraries have no fault: the dependency audit names none it knows of on the day of SUITE_RESULT's run, but the
  one set aside by name (Pillow's ImageMath, CVE-2026-137940: nothing here imports it, and no release fixes it yet).
- That any code is better or worse for this release: how codes are made does not move.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so.
- That the live check exercises a dictation, a coding round or an uploaded PDF, or that any check of this act does.

## Stop conditions

Release 6.2's: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act under this declaration (After a PRE-APP STOP) -
among them a migration pending other than the two declared, their table or a column of theirs there already, a dictation under way, a send
of one without an outcome, the image's library or one of its four agents other than declared, its pypdf or sqlparse at another version, and
the database's two numbers other than 536870912 and 536870913; a coding model missing, extra or other than the declared line stops the act
at its first preflight when the revision's installer holds it, and is an UNEXPECTED line of the post-check when app's receipt or either
container does; the free token counts of claude-opus-5-6 and claude-haiku-5-5 with the installed key, either one refused, or not made, stops
the act before app;  an UNEXPECTED line or any exit but 0 in the post-check or the live check keeps the QUIET-HOLD and the stay-off until
judged (a systemd unit without MemorySwapMax=1 is such a line, and by itself no reason to switch back); a 5xx of the new web in its first
hour but /health/ is STOP AND JUDGE; an objection of the owner's to a told item stops the act before the next phase up to app (after app,
the lead decides the switch-back before the live check); MAIN_DIFF 1 stops before the commit or the merge; a baseline reading that
baseline_r63.sh judges SWAP RESET (its exit 5) is restored under its own ruled act before any number of it is used.

## The window

STAY_OFF_FROM Friday 25 December 2026, 10:30 UTC = Friday 25 December 2026, 02:30 Pacific (PST), until the owner is told the install finished; WINDOW Friday 25 December 2026, 10:55 to Friday 25 December 2026, 12:45 UTC = Friday 25 December 2026, 02:55 to Friday 25 December 2026, 04:45 Pacific (PST) (the phases about 2 minutes on the test copy, about 13 on
live by release 6.2's act; the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-24T19:18:27Z and last_maintenance_weekly 2026-12-23T19:06:11Z (baseline_r63.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r63-act-20261225/lead/before-told/baseline-r63-before-told-20261225T100737Z.exit -, its stderr empty, read_at 2026-12-25T10:07:37Z - 3 min 13 s BEFORE the told message (10:10:50Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r63-act-20261225/lead/before-told/baseline-r63-before-told-20261225T100737Z.txt, lines 334 and 335, sha256 75dce4b19ac77f59, its swap limit held): a daily at the same time of day (19:18:27Z) falls outside the WINDOW (2026-12-25T10:55Z to 12:45Z); the weekly ran Wednesday 23 December 2026 19:06Z and falls next on Wednesday 30 December 2026 19:06Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at 2026-12-25T10:10:50Z (line 176033 of the session's transcript, the last message of its turn, 4934 characters, sha256 ba4a72b566e6ac6c74a284ed2b66432827052c261f2253fc2855f30e700d0da3, its text kept at /home/claude/cpt-r63-act-20261225/lead/told/told-1.md); no changing phase up to app starts after the
window's end.
