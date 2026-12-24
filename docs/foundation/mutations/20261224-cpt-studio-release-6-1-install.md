# Prospective declaration: CPT Studio release 6.1 (019b5b58c1be to 0a1c394a7e1d), a practice's signed documents and its legal hold - blue/green over release 6.0 with the site kept online: two migrations, each one new table that stays empty, no request of coding and none of Dictation's agents moved, no coding model moved, no reference data, no new package, four static files and the client build moved, no provisioning, no nginx change, billing off, Dictation left on in all ten practices

<!-- DRAFT. It becomes docs/foundation/mutations/20261224-cpt-studio-release-6-1-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). The lead commits it - never the package's preparation. Every upper-case name
in double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read); act_r61.sh refuses the
committed declaration while one is left. The binding lines below - the revision, the pair this act replaces, the act
checkout in parentheses, the package as run, the feature, coding-model, coding-figure, worker-memory, billing and
payment lines (no approval line: billing is off), the three Dictation lines (and NO access line: release 6.1 runs no
access act), the stages, the Baseline block, the database container's line below it and the deltas table (eleven rows,
the two migrations' own) - are read by act_r61.sh, pre_app_r61.sh, baseline_diff_r61.sh,
post_check_r61.sh and live_check_r61.py in exactly these forms. Written from release 6.0's draft and its committed
declaration (docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md); the draft's own consistency is held
by tests/t_decl_r61.py and tests/t_docs_r61.py. The package was derived at M0 (REPOINT-r61.md names it); repoint_r61.py
moves it to the release PR's merge commit on main, from which the revision's placeholders are filled
(PLACEHOLDERS.md). -->

Authority: the owner's order of 2026-12-24 to finish Dictation with agents and no old coded rules (D1304, quoted whole in release 6.0's
declaration); the ruling recorded for this release (docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md: DA-10, every
signed document opens for the whole practice, the owner's D452; DA-11, a leaving practice's export holds its signed dictations, the owner's
D448; DA-12, a real recording is sent only where the vendor keeps nothing; DA-13, a recording is not scanned for malware; DA-14, a
practice's legal hold stops every deletion of its records; DA-15, a recording has a key of its own, which sleeps until stored files are
sealed); and D458 (no questions: decide, do, record; money, keys and deletion of data stay the owner's). Standing authority (AGENTS.md:
build, prove, ship, record); the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 6.0's installed revision to the revision)

`019b5b58c1becb61bb450e69b460227b19325c0a..0a1c394a7e1d20c831ad882e4bfd99b8fa384e09`: 95 files changed, 3714 insertions(+), 365 deletions(-) - 91 under cpt-studio/ (91 files changed, 2625 insertions(+), 364 deletions(-)) and 4 under docs/ (git diff --shortstat, read at this fill); 41 files of the application move: 21 of Dictation (5 new, 16 changed, 0 gone), cptstudio/urls.py (the page's addresses) and 19 of studio/: api.py, client_contract.py, console.py, customer.py, disposal.py, legal_hold.py, maintenance.py, management/commands/dispose.py, management/commands/export_workspace.py, management/commands/legal_hold.py, migrations/0033_legal_hold.py, models.py, record_bundle.py, session_store.py, static/studio/app.js, static/studio/ops_session.js, templates/studio/index.html, templates/studio/ops_workspace.html, views.py (a practice's signed documents, the legal hold, a leaving practice's export, a key for each recording, why a check or a change was not made, the sessions' lock, the client build); two migrations, dictation.0008_recording_key and studio.0033_legal_hold, each one new table; nothing under studio/fable/ or studio/reference/, none of jobs.py, specialty.py, quotecheck.py, pagecheck.py and dates.py of studio/ nor the worker's command, no instruction, kind or model of Dictation's agents, no requirement, setting or deploy file (the Dockerfile among them); first-parent merges #1610 (0a1c394a7, feat/signed-documents-20261224, release 6.1's own: 93 files changed, 2653 insertions(+), 365 deletions(-)), #1611 (a8f6ae226, docs alone: 2 files changed, 1061 insertions(+): "Declare CPT Studio release 6.0's install (092e31de84f3 to 019b5b58c1be): Dictation by AI agents"); release_r61.json re-derived at the revision by repoint_r61.py - written from DELTAS-r61.md and `git diff --shortstat 019b5b58c1be... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 6.0 named (DIFF_MERGES: release 6.1's own, #1610, feat/signed-documents-20261224, and
pull requests of documents alone, release 6.0's declaration (#1611) among them). Nothing outside cpt-studio/ is built or installed by this
act.

Why: ten things stood between Dictation and a real patient (dictation/owed.py). Four of them are done here: the legal hold, a leaving
practice's export, the members' way to a signed document that is never coded, and the question whether a recording is scanned for malware,
which is decided (DA-13). Two more are built as far as this server allows, and what is left of them stands in the list in new words: a key
of its own for each recording, which sleeps until stored files are sealed, and a send that asks the vendor to keep nothing, which has not
been seen to work on an account that has the contract for it. Six are left, so Dictation stays for made-up patients.

What moves: (1) A page of the practice's signed documents, `/signed/` (dictation/practice.py, its template,
cptstudio/urls.py; DA-10). What the practice's doctors signed that no coded document holds - a letter, a schedule, one
of the eleven other kinds that are never coded, a note whose coding waits - opens there, whenever it was signed, for
every active member as PDF and Word file, whether the practice's Dictation is on or off; each page of the list and
each file is recorded as read before it is served. The main page links to it where there is something in it. (2) The legal hold
(studio/legal_hold.py, the table studio_legalhold; DA-14): while a practice is held nothing of it is deleted. It is set and released by a
ruled act of the installer alone, and the operator's page of the practice shows it. (3) A leaving practice's export holds its signed
dictations, coded or not (dictation/export.py, studio/record_bundle.py; DA-11). (4) A key of its own for each recording
(dictation/recording_key.py, the table dictation_recordingkey; DA-15), built and asleep: stored files are not sealed
on live (FILES_ENCRYPTION is off). Deleting a dictation deletes its recording's key and counts it. (5) The Dictation
page says why a check or a change was not made, where the reason is one the doctor can use, does not offer again the
step that the dictation's limit stopped last, keeps a change that could not be made in its box in the window where
it was asked, and offers no Discard once it has read that the practice is held (dictation.js, dictation.css and
the template; dictation/agents/steps.py keeps the reason with the dictation). (6) A recording's send asks the vendor to keep nothing, but
only where real patients are allowed (dictation/speech/; DA-12): on live, which is for made-up patients, the send is what it was. (7) The
client build, customer-2026-12-24 to customer-2026-12-25, which app.js and dictation.js name on every request; and studio/ops_session.js,
the operator pages' sign-out timer, which the new page uses too. (8) The installer (ops/install.py): the command `legal-hold`;
no way back to a release that reads no hold while a practice is held; the list of tables on which it would grant DELETE has
one name more, that of the recordings' keys (nothing to grant on this host); after a restore the two acts that come
before a pair, `legal-hold` and the ledger's replay, bring the database to the installed release's tables themselves; and `signed` among the
words of the routes a kept log may name. (9) The session store (studio/session_store.py): saving a session that waits on an account - a
checked password waiting for its key at the admin door, or a key being set up - now takes that account's lock first, as every other write
about the account does, so wrong keys sent at the same moment can no longer end in a database deadlock and a server error at the console's
key step. (10) TWO MIGRATIONS, studio.0033_legal_hold and dictation.0008_recording_key. Each makes one new table and nothing else, so no
table in use is locked; no row is written into either at install. With them tests and documents. The files are named in DELTAS-r61.md.

What does not move: everything that writes, asks or reads a request of coding (studio/fable/, studio/jobs.py, studio/specialty.py,
studio/quotecheck.py, studio/pagecheck.py, studio/dates.py and the worker's commands among it);
what Dictation's four agents are told, asked and allowed (dictation/agents/instructions.py, dictation/agents/note.py, the library of 510
kinds and the two models); every coding model; the installer's seven feature settings, its documents at once (8), its worker's memory (2560m)
and the one byte of memory + swap of every container; requirements.txt, the Dockerfile and every file of deploy/; and of Dictation the
recording, the confirmed words, the form of a note, the signature and what it prints, the hand-off of the signed text to coding, a doctor's
Discard and the deletion of a recording after its days where no hold stands, the 3 US dollars a
dictation may cost, one send at a time, an unreadable answer or a busy vendor asked once more and
nothing else ever sent again by itself, the eight states, who may dictate, and made-up patients alone.

Revision to install: `0a1c394a7e1d20c831ad882e4bfd99b8fa384e09`, the merge commit on main of release 6.1's branch (feat/signed-documents-20261224, #1610, at the
final head 084dbf2feecb3af7203b0345039858f5c3c49cd1, its tree the final head's on the install paths: REPOINT-r61.md). Release 6.0's installed
revision, the pair this act replaces: `019b5b58c1becb61bb450e69b460227b19325c0a` (installed 2026-12-24, D1311: image cpt-studio:019b5b58c1be
= sha256:34ac611ed618beb7fa64937e4c1478a45a65e907b233765866e21bc149a280ab, its web on 127.0.0.1:9150 behind STAGE_9150 since its own app's
blue/green switch, 9151 -> 9150 at 16:56:02Z, app-20261224T170625109843Z.json; read before app by pre_app_r61.sh: the running web's and
worker's revision labels, the web on 127.0.0.1:9150; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r61-act-20261224), every phase through /home/claude/cpt-r61-act-20261224/release/act_r61.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261224-cpt-studio-release-6-1-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision 0a1c394a7e1d20c831ad882e4bfd99b8fa384e09 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r61.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r61.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r61.sh its
own four, a difference a bound stop): act_r61.sh 15a99f2256b6e4e6, pre_app_r61.sh 8f516f74f9a227b8, post_check_r61.sh
2542e10d53dbb8a5, baseline_r61.sh 1ea3a5b85ab98fff, baseline_compare_r61.py 31f2e180ff83eb61,
baseline_diff_r61.sh d8d0a9f6e14cc9b0, live_check_r61.py 99daa599f08df266, access_report_r61.sh c24c193b370d3cfb,
and the reads made around the act, held_check_r61.sh c8526da3d4248537, main_diff_r61.sh b6bef8b319d96006 and
switchback_read_r61.sh 59e3466551a78314; release 6.0's baseline_r60.sh 2514414f16f3c0d9, unchanged, run by
baseline_r61.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r61.sh and post_check_r61.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The
agent's flat file the live check reads is made by release 4.4's own script, run by its path and unchanged (RUNBOOK-r61.md
item 6): it stands in no binding paragraph of release 6.1 and is never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The revision's installer's seven literals - release 6.0's, unchanged: release_r61.json seven_settings; AUTO_ANSWER off,
so no D-F-45 line; neither check's effort given, each the coder's: a container or an installer that names
CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 6.0.)

Coding models before: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
(NO MODEL MOVES: the two lines hold the same nine. The line at install is the model of each coding send as the revision's
installer writes it (install.py CODING_MODELS) into the web, the worker and every one-shot but the image phase's own checks of
the image. The line before is release 6.0's own nine: what release 6.0's post-check read in its web and its worker
(2026-12-24, 17:07:06Z), and what a switch-back gives them again, read from release 6.0's own installer in git. By name:
CODER_MODEL is what a send with no name of its own would take; READER, CHECKER and QUOTE_CHECK are a document's own round,
QUOTE_CHECK the second reading of its quotes; SPECIALTY is the check that a document is the practice's own specialty; ANSWER is
the document search, which is off (AUTO_ANSWER); DATE is the bulk upload's date reads; ANESTHESIA is an anesthesia round's
reader, checker and quote check; ANSWERED is the reader and the checker of a round made after the practice answered a question
or corrected the date of service. Dictation's agents are none of the nine: their two models stand in the code
(dictation/agents/steps.py AGENTS: claude-opus-5-6 writes, checks and corrects, claude-haiku-5-5 hears the kind), and
pre_app_r61.sh reads them in the image itself. Held: decl_precheck_r61.sh both lines to release_r61.json before the commit; act_r61.sh the
revision's own nine to the line at install at every phase, so a difference stops the act at its first preflight;
post_check_r61.sh app's receipt's coding_models and the web's and the worker's environment to the line at install after app
- a name missing, a name more or another model is an UNEXPECTED line.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 6.0's, unmoved: 8 documents at once, the installer's own INSTALLED_FIGURES, and the settings' 25 US dollars a
document; the revision's installer gives every container it starts the same, a switch-back's earlier pair too. Read from
release_r61.json coding_figures and held: pre_app_r61.sh to the running web's and worker's environment before app,
post_check_r61.sh to app's receipt's coding.figures and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354561`.
Worker memory at install: `memory=2684354560 memory_swap=2684354561`.
(The two lines are the same: 2560m (the lead's D1097) and, as memory + swap, the one byte more that release 5.2's act gave every container
(R52-3), which leaves the worker no swap and stays through a daemon-reload of the host. The revision's installer keeps WORKER_LIMITS
('2560m', 256, '1g') and the byte; derive_release_r61.py refuses any other pair, at M0 and at the repoint's --final. Held: pre_app_r61.sh the
running worker to the line before app, post_check_r61.sh the worker app starts to the line at install - with the web's, the converter's and
the database's own two numbers, in each of the four the cgroup's memory.swap.max 0 and, in all but the database, MemorySwapMax=1 in the
systemd unit -, decl_precheck_r61.sh both lines to release_r61.json.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by releases 4.3 to 6.0, unchanged here: app's line names both modes live again, under the same authority
file. No "Dictation access at install:" line - release 6.1 runs no access act; act_r61.sh and post_check_r61.sh refuse such a line. All ten
practices have Dictation switched on: five since release 4.2's act, the other five by acts of their own on 2026-12-24 (DA-6), so all ten
since 17:08:30Z that day. They keep it: every r46_access row of the
Baseline reads `on`, and this act writes none.)

The stages: STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` and
STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 6.0's, 994705fe8e61... and 5939fd71656a..., deploy/ unchanged since
release 6.0; quillmd-cpt holds STAGE_9150 before app, written by release 6.0's own app at its S3, 2026-12-24 16:56:02Z;
app's S3 writes STAGE_9151).

## The phases, in order (act_r61.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 6.0's on 9150).
2. `image` - the revision's image `cpt-studio:0a1c394a7e1d`, built as the installer builds it, on baseline_diff_r61.sh's BASELINE PASS at
   most 900 s old. Its requirements are release 6.0's, so its requirements (pip) layer is a cache hit only if release 6.0's act-built layer
   survived (COPY's key is the file's bytes and mode), else it is built again from the same pins - pip install against PyPI, WITH the
   network. About 18 s for that layer: the rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said
   which). A download that fails ends this phase alone: nothing of live has changed, and the phase is run again once the network answers,
   after a new preflight and a new BASELINE PASS at most 900 s old.
3. `converter` - the revision's converter (sealed, no network), replacing release 6.0's. After it, and before the next
   preflight, the lead's free token counts of claude-opus-5-6 and claude-haiku-5-5 with the installed key (MODEL_ACCESS_RESULT's condition;
   no phase, nothing generated, nothing written).
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r61.sh, not a phase - PRE-APP PASS: exactly two migrations pending, studio.0033_legal_hold and dictation.0008_recording_key; no
   dictation under way (r61_dictation: none being recorded - a piece of its sound less than ten minutes old -, no step of its agents queued
   or running, no send reserved, sending or without an outcome); in
   the image itself, asked once with no network, no database and no secret, Dictation's library - 51 groups (49 specialties, general
   documents, schedules), 510 kinds, release 1 - and its four agents on the two models above, the two new tables, and pypdf 7.4.2 and
   sqlparse 0.6.1; the database's limit as it has stood since 2026-12-22; the serving pair release 6.0's, its coding figures and its
   worker's memory the lines before; no job queued or running and no send in flight) then `app` - `--coding-mode live --authorization-ref
   docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live --speech-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (applies the two, while release 6.0 serves), the
   blue/green switch 9150 -> 9151, the new pair given the nine coding models of the line above beside release 6.0's seven feature settings,
   8 documents at once and its worker the 2560m cap, the stored states recomputed (none expected to change).
6. `verify` - read-only, holding app's availability gate.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase, and no db phase. No phase before `app`
touches the web, the worker or the database. `converter` replaces the container that turns a Word file into a PDF; a conversion asked for in
those few seconds fails as busy and can be retried (ops/INSTALL.md).

## What the owner and members see after the install

**Everybody reloads once.** The client build moves (customer-2026-12-24 -> customer-2026-12-25): a page left open from before the install is
told so at its next request, and works again after a reload. A doctor who is recording at that moment opens the dictation again after the
reload and goes on: every piece of the recording that had reached the server is there, and what had not (a piece is at most 15 seconds) is
said again.

**Coding does not change** for anybody: no page of a document, word, button, code, status, price or report of it moves, and no document is
read again.

**Every member of a practice can open what its doctors signed** (DA-10). Until this install a signed letter, a schedule or a
document of the eleven other kinds that are never coded, a therapy discharge summary among them (DELTAS-r61.md, section 6, names
all eleven), opens for its doctor alone, and so does a signed note whose coding waits. After it the main page's menu holds
"Signed documents" wherever the practice has one: a list, newest first, those signed before this install too, each with its
title, its patient and their date of birth, its date of service, who signed it and when, and its PDF and Word file. A note that
was coded stays where it was, under Documents, its files beside it (DA-8). A recording, its words and an unsigned document stay
their doctor's alone; but a leaving practice's export also holds the words each doctor confirmed for a signed dictation.

**A doctor reads why a check or a change was not made**, where the reason is one they can use: the service was busy, it is paused or not
available, or the dictation has reached its limit; otherwise the page says only that it was not made. The step that the limit stopped last
is not offered again. A change that could not be made stays in its box, in the window where it was asked. Before and after they sign a
letter or a schedule, the page says where the practice opens it.

**A practice under a legal hold** - none is, at install - works on as before. Where a deletion date stood its doctors read "Kept for now:
your practice must keep all its records", and they are offered no Discard once the page has read the
hold. The operator sees the hold on that practice's page.

**Made-up patients only.** That does not change: the page asks for the doctor's word on it at each dictation, and nothing but the owner's two
vendor contracts and the open list in dictation/owed.py, six items now, lifts it.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new (GET and HEAD, the GI
  agent's own sign-in and sign-out).
- After install, on the owner's funded Anthropic account, billing off: no request of coding moves, so a document costs what it did, and a
  document's ceiling stays 25 US dollars. No request of Dictation's moves either: a dictation costs what it did, and its ceiling stays 3 US
  dollars.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  its ACT_MINUTES line: r1's build time, its pip layer built or cached as it says (PIP_LAYER_SECONDS), plus the converter,
  the pre-app reads, app and verify; never the rehearsal's warm rebuild). On live, release 6.0's phases took 12 min 42 s from the image's
  start to verify's end, ten of them app's wait for the old web's connections, which ran to its bound of 600 s (D1311).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 2114 of 2114 passed; summary sha256 6bc57c77248448e8` - the whole runner at the revision: tests/run_tests.sh 0a1c394a7e1d20c831ad882e4bfd99b8fa384e09 /opt/meddoc-pro/.worktrees/cpt-r61-read-20261224, after the repoint's --apply (REPOINT-RECORD-20261224T195329Z.md) and derive/sha_list_r61.py; and the whole mutation batch at the revision, tests/run_mutants.sh in 15 parts at once (--only, every id in exactly one part, the test database's part beside run_tests.sh, the two kept apart by the package's own lock around that database): 347 of 347 breakages caught by their own check, each restored sha256-equal, their 39 unbroken controls passed, every file of the package unchanged by each part (lead/proof/prove.py, sha256 44fca8bb1807e919; /home/claude/cpt-r61-act-20261224/lead/proof/0a1c394a7e1d/result.json, sha256 6849c9cc6d5b5d70; /home/claude/cpt-r61-act-20261224/lead/proof/0a1c394a7e1d/console.log, sha256 3db7376db8e7fd30). In the first pass, everything at once, not all of it ended clean: run_tests (repoint_apply exit 124 : ); that was run again whole and alone on the same revision and package, and is what is counted here (lead/proof/again.py, sha256 f1f1e07839f3f9c7; the first logs are under /home/claude/cpt-r61-act-20261224/lead/proof/0a1c394a7e1d/first/). For 0a1c394a7e1d
- CANDIDATE_TREE: main_diff_r61.sh with the revision 0a1c394a7e1d against itself: the line after `diff rc` 0 (console /home/claude/cpt-r61-act-20261224/release/act/main-diff-r61-20261224T195355Z.console, sha256 9250977831fedafb) - an identity by design: the candidate (act_r61.sh's, release_r61.json's and derive_r61.py's) is since repoint_r61.py's move (REPOINT-RECORD-20261224T195329Z.md) the revision itself, whose tree 20f5e06edb9d164227080d9f8b0aa2c3d33fc282 is its own; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r61.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the whole suite as CI runs it, on the revision itself: main's own cpt-studio run 51649426838 checked out 0a1c394a7e1d20c831ad882e4bfd99b8fa384e09 (tree 20f5e06edb9d164227080d9f8b0aa2c3d33fc282), success: the Django suite - Ran 5497, OK (skipped=29); identity - Ran 30, OK; the release 3 list - Ran 438, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1531, OK (skipped=29); verification - Ran 59, OK; ops/test_walk.cjs 126 passed of 140, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r61-act-20261224/lead/ci/cpt-studio-0a1c394a7e1d20c831ad882e4bfd99b8fa384e09.log, sha256 64229bf0ce1e82bc). CI skips every browser test (BROWSER_GATE).
- BROWSER_GATE: run, not carried: here, on the clean head 084dbf2feecb, 2026-12-24T18:25:20Z to 2026-12-24T18:58:32Z: the 13 Chromium modules with Playwright, 24 pieces, each its own process and database, 6 at a time: 91 tests, all OK, none skipped (test_lists 64, test_session_news 5, test_dictation_walk 1, test_dictation_page_browser 12, test_ax_browser 1, test_bulk_layout_browser 1, test_d820_browser 1, test_empty_box_browser 1, test_hold_browser 1, test_redraw_browser 1, test_room_browser 1, test_stall_browser 1, test_place_browser 1; /home/claude/cpt-r52-20261222/logs/dnz-browser-084d/RESULT.txt, sha256 d8ff8b4c8fed6f83); ops/test_walk.cjs with Playwright 183 of 183, none skipped, and the page tests 1040 of 1040 in five files (/home/claude/cpt-r52-20261222/logs/dnz-browser-084d/js-test_walk.log, sha256 fa711d180d3e8a92; js-app.test.log, sha256 ce6f6eeaa1712b03; js-billing.test.log, sha256 0f4010f84f4f0f68; js-bulk.test.log, sha256 5aa9913947a1176f; js-dictation.test.log, sha256 b96cdf595787eece; js-main_parity.test.log, sha256 b507be7d984ccf04). 23 of the 24 pieces passed at the first time; test_lists: one of its 64 tests holds a count of the documents list to 70 ms and read 75.4 ms while five browser pieces ran beside it, so the speed limit was missed under load and no answer was wrong (alone 1 time, passed). The revision's cpt-studio/ is that head's, file for file (git diff --name-only 084dbf2feecb 0a1c394a7e1d -- cpt-studio is empty at this fill). As CI runs the walk, without Playwright: 126 passed of 140, 14 skipped (/home/claude/cpt-r61-act-20261224/lead/ci/cpt-studio-084dbf2feecb3af7203b0345039858f5c3c49cd1.log, sha256 2634caecbc6d2bfe). No browser module opens the page of signed documents, so nothing above is claimed for it: it was looked at by hand in Chromium at 084dbf2feecb (2026-12-24, 18:01Z; /home/claude/cpt-dict-next-20261224/look/look63-084d.log, sha256 64018a6bed091b92), whose cpt-studio/ is the revision's, file for file (dictation.js, dictation.css, app.js and ops_session.js move, so the browser tests are run on this release's own
  tree: none of release 6.0's is carried for them)
- CI_CITATION: read 2026-12-24T21:14:31Z by full SHA (0a1c394a7e1d20c831ad882e4bfd99b8fa384e09; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r61-act-20261224/lead/ci/main-reading-20261224T211429Z.txt, sha256 ca30fabc59f2e332): CI (push) run 51649426809 (2026-12-24T19:04:49Z to 2026-12-24T19:26:44Z, attempt 1); secrets-scan (push) run 51649426951 (2026-12-24T19:04:49Z to 2026-12-24T19:05:29Z, attempt 1) - each completed/success on that SHA; cpt-studio (push) run 51649426838 (2026-12-24T19:04:49Z to 2026-12-24T20:25:38Z, attempt 1) completed/success on that SHA. The pull request #1610's runs at its final head 084dbf2feecb3af7203b0345039858f5c3c49cd1, read 2026-12-24T21:14:25Z by full SHA and by branch (/home/claude/cpt-r61-act-20261224/lead/ci/pr-reading-20261224T211423Z.txt, sha256 315f544e92532da6): CI (pull_request) run 51640020180 (2026-12-24T18:03:31Z to 2026-12-24T18:26:31Z, attempt 1); cpt-studio (pull_request) run 51640020155 (2026-12-24T18:03:31Z to 2026-12-24T19:05:47Z, attempt 1); secrets-scan (pull_request) run 51640020201 (2026-12-24T18:03:31Z to 2026-12-24T18:04:16Z, attempt 1) - each completed/success; the required checks before the merge of 2026-12-24T19:04:45Z, cpt-studio after it (DECISIONS D1266 point 3 and D1280); they ran on GitHub's test merge 4be134d0f1ac23b7ec60c2265b0510e7e7937f0d, whose tree 20f5e06edb9d164227080d9f8b0aa2c3d33fc282 is the merge commit's
- REHEARSAL_RESULT: PASS - `rehearsal_r61.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r61-act-20261224/rehearsal-1; the lead's run; r1 built as cpt-r61-test:0a1c394a7e1d from 0a1c394a7e1d20c831ad882e4bfd99b8fa384e09, r0 as cpt-r61-test:019b5b58c1be from release 6.0) after its selftest (19:55:15Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 19:55:15Z, its verdict at 20:01:10Z: REHEARSAL PASS - every GATE line of both logs a PASS, 76 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 13, forward 25, bulk 8, back 17, again 13 gates passed, 0 failed; the load lines m 15, s 96, b 119 and f 216, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 6.0 served with the same nine, its own (D1273); no model moves; PIP_LAYER_SECONDS 0a1c394a7e1d: 18 cached; IMAGE_BUILD_TIME 0a1c394a7e1d: docker build 5.1 s; ACT_MINUTES 2 (72 s, measured on the test copy: image 5.1 s - r1's build -, PIP_LAYER_SECONDS 18 s added (r1's pip layer: 18 cached); the teardown at 20:01:11Z (the images cpt-r61-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 9e9e05e808e072e2 and harness/logs/rh.log sha256 a888e0a43c0d41dc
- PAID_CHECKS_RESULT: none is needed on live: no request of coding moves, and Dictation is for made-up patients alone (PAID-CHECKS.md).
- MODEL_ACCESS_RESULT: both models answered the INSTALLED key in release 6.0's act: claude-opus-5-6 and claude-haiku-5-5, each by the app's own free token count in a throwaway container of release 6.0's image, both COUNTED by 2026-12-24T16:55:04Z (/home/claude/cpt-r60-act-20261224/release/act/model-access-20261224T165500Z.txt, sha256 9de4ef2c3c3c9aa4). No key was copied or rotated since: no receipt of a secrets phase is later than those counts (the names of the install receipts, read at this fill), and this act runs none. What that does not say is that the account still may at the hour of this act: so a free count naming each of the two is made inside the act, after image and converter and before app, in a container of the revision's image (no document, nothing generated, nothing billed); an unanswered count is made again; refused, or never answered, app does not run. The owner was told of it (OWNER_TOLD). For the revision 0a1c394a7e1d (what is known at the commit of the live key's account and the two models.
  **The act has its own condition beside it, before app: one free token count naming claude-opus-5-6 and one naming claude-haiku-5-5, each
  made with the installed key and answered** (RUNBOOK-r61.md item 11.3). Release 6.0's act made both and was answered
  (2026-12-24, 16:55:00Z). Made again they show, minutes before the switch, that the installed key still answers and has credit. Either
  refused or not made, app does not run)
- HELD_CHECK_RESULT: held_check_r61.sh 019b5b58c1becb61bb450e69b460227b19325c0a 0a1c394a7e1d20c831ad882e4bfd99b8fa384e09, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-r61-read-20261224, as lead/after_merge.sh reads gives it; held_check_r61.sh c8526da3d4248537; its output /home/claude/cpt-r61-act-20261224/release/act/held-check-0a1c394a7e1d-20261224T195346Z.txt, sha256 1492791788a20497, 69 lines, its stderr empty), its last line `possibly held: 5`: first-parent merges #1610 #1611; 49 runtime files (49 under cpt-studio/: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 83 files; 64 declarations and reports naming a runtime file of the range - 13 report(s) (not held by kind) and 46 declarations, each with every named revision an ancestor of the running revision (among them the two merged since release 6.0, both done on 2026-12-24: docs/foundation/mutations/20261224-cpt-studio-dictation-access-five-practices.md, Dictation in the five newer practices; docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md, release 6.0's install), and 5 READ IT lines, each judged by name and NOT HELD (each names of this range cpt-studio/ops/install.py alone): docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done); docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261222-cpt-studio-db-no-swap-one-byte.md (the database's no-swap limit in the form that lasts, done); no POSSIBLY HELD line. This range moves of the installer the legal hold and what goes with it (142 lines), and none of them names a swap limit, a container's memory or nginx: it overtakes none of the five
- MAIN_DIFF (reading 1): main_diff_r61.sh /opt/meddoc-pro/.worktrees/cpt-r61-read-20261224 0a1c394a7e1d20c831ad882e4bfd99b8fa384e09 origin/main --fetch at 2026-12-24T22:15:31Z: fetch rc 0, origin/main 5393a2b95408f7e318aeaff9065a1543628c66b6, the line after `diff rc` 0 (console /home/claude/cpt-r61-act-20261224/release/act/main-diff-r61-20261224T221531Z.console, sha256 0126bcf83efeee5b)
- OWNER_TOLD: 2026-12-24T21:41:44Z (line 140596 of the session's transcript, the last message of its turn, 4436 characters, sha256 c4b64c14def3f120bc1d828cb4f5ced850125766a6579ba544412ffa3bc14986, its text kept at /home/claude/cpt-r61-act-20261224/lead/told/told-1.md) and 2026-12-24T22:11:53Z (line 141114 of the session's transcript, the last message of its turn, 588 characters, sha256 98c31a9661677e878845efb41f48538a37e4ce6739e028b273871d3ec13bd9d2, its text kept at /home/claude/cpt-r61-act-20261224/lead/told/told-2.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 141114, 2026-12-24T22:11:53Z) in the transcript read through line 141136 at this fill (the reader positive-controlled: from line 1 it reads the owner's 3 messages of the session)

## Baseline (read-only, `2026-12-24T22:15:28Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r61.sh are binding)

baseline_r61.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r61.sh, baseline_diff_r61.sh and
post_check_r61.sh hold the declared baseline file to this block byte for byte). Its chain, release 6.0's baseline_r60.sh at
its pin and the chain under it, and baseline_r61.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max
0 and memory.max 536870912, exit 0), and its db_hostconfig row holds the database's numbers as they have stood since 2026-12-22 (memory
536870912, memory_swap 536870913), which pre_app_r61.sh requires:

    read_at 2026-12-24T22:15:28Z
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
    login_attempts 273
    reference_sources 10
    reference_facts 81792
    studio_migrations 32
    studio_migration_last 0032_codinground_page_facts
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
    last_audit coding.round_done 2026-12-22T17:06:13Z 191356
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
    r1_table studio_accessrecord 1307
    r1_table studio_accessrecordrepeat 95
    r1_table studio_securityevent 49477
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 3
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
    table_rows studio_accessrecord 1307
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
    web_db_connections 3
    web_db_connection_ages 452,421,330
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
    r42_migrations dictation 7
    r42_migration_last dictation 0007_choose_mode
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
    r42_content_types dictation 17
    r42_permissions dictation 68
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
    r42_security_events dictation.sweep 49386
    r42_security_events dictation.access_set 10
    r42_app_role_super cptstudio t
    r42_indexes dictation 61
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
    r61_table studio_legalhold absent
    r61_table dictation_recordingkey absent
    r61_content_types studio 61
    r61_permissions studio 244
    r61_dictation recording_now 0
    r61_dictation jobs_active 0
    r61_dictation runs_reserved_or_sending 0
    r61_dictation runs_unreconciled_unknown 0
    r61_dictation holds_standing 0
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-18T06:58:43.560974347Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r61.sh holds it before app
and post_check_r61.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:0a1c394a7e1d; converter replaces release
  6.0's converter with the revision's image, its two numbers release 6.0's (1610612736 and 1610612737 bytes).
- app: the migrate applies the two migrations while release 6.0's pair serves - each makes its one table, empty, with its indexes, and locks
  none in use - and Django writes its own rows for them: two of its migrations, two content types, eight permissions (each in the table
  below); no column, no reference row and no beat row; the stored states
  recomputed, none changed; no export made. The containers web and worker replaced 9150 -> 9151, each given the nine names of "Coding models
  at install:" beside release 6.0's seven feature settings, and nothing moved in either environment but CPT_STUDIO_RELEASE_SHA, the image's
  own, which names the revision (CPT_STUDIO_CONCURRENT_DOCUMENTS 8 and CPT_STUDIO_DOCUMENT_CEILING_USD 25 as before); every limit of either
  container release 6.0's - the web 1073741824 and 1073741825, the worker 2684354560 and 2684354561, memory.swap.max 0 in each one's own
  cgroup; quillmd-cpt's upstream to 9151 (STAGE_9151); release 6.0's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads, the one of `/signed/` among them - all of
  the automated practice's own, and written after the post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

Eleven rows, the two migrations' own, each as baseline_r61.sh prints it, its value before app and after (RUNBOOK-r61.md item 10's awk reads
exactly these eleven into EXPECTED):

    studio_migrations 32 33
    studio_migration_last 0032_codinground_page_facts 0033_legal_hold
    r42_migrations dictation 7 8
    r42_migration_last dictation 0007_choose_mode 0008_recording_key
    r42_content_types dictation 17 18
    r42_permissions dictation 68 72
    r42_indexes dictation 61 63
    r61_table studio_legalhold absent 0
    r61_table dictation_recordingkey absent 0
    r61_content_types studio 61 62
    r61_permissions studio 244 248

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r61.py's list, which pre_app_r61.sh,
baseline_diff_r61.sh and post_check_r61.sh all carry - are not compared by number; post_check_r61.sh alone sets aside
r4_table studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r61.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r61.sh judges every sweep since the Baseline reading by its content
(its standing counts one set throughout and every other count 0; release 6.0's worker writes twelve, the revision's thirteen, the new one
`skipped_legal_hold`). Release 4.3's r43_bulk_rate - the bulk upload's rate windows - falls with no member's use when the daily
maintenance removes the windows older than a day, so baseline_compare_r61.py before app and post_check_r61.sh after it take
it as a count that may only fall (a rise DIFFERS). Every other row of the reading is unchanged - release 4.2's dictation
rows but the declared ones (every table of a dictation, each a count its doctors' use left), release 6.1's own five of
Dictation's use (r61_dictation: nothing under way, no outcome unknown, and the vendors' holds that stand), release 4.3's other five
bulk rows, release 4.4's rows, release 4.5's rows (the count of stored page checks among them), release 4.6's rows (every
workspace's Dictation switch row, all ten `on`, and category, workspace by workspace - r46_access and r46_workspace; the
eyes accounts' password rows), release 4.8's rows (the anesthesia accounts' password rows and every other account's digest -
r48_password_*), the reference sources and their facts (10 and 81,792) - and the clinical counts - encounters, documents,
rounds, runs, answers, decisions, exports, dictations - identical, and the members and accounts as before (a password
changed in the window is a finding). A dictation begun, spoken into, signed or discarded in the window moves rows of this
kind, as an upload does: it is named and it stops the act, before app and after it, and is never set aside.

## After the install: the live check (ordinary use, not a phase)

After post_check_r61.sh ends `post-check exit 0`: `live_check_r61.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 6.0's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk, read
first as the agent and held to that count; the review dialog's hidden page paragraph; release 4.6's plain page words, its
upload name rule and the shell's accept list; release 4.7's quote check words; release 4.8's anesthesia words; and release 5.1's,
the sentence beside a mark that the second reading placed) - every word cut from the revision's own app.js,
never retyped. Release 6.1's: /api/session with the revision's client header (customer-2026-12-25) 200
and release 6.0's (customer-2026-12-24) 409 client_outdated - a page of release 6.0 left open is told to reload. The shell names the
revision's hashed app.js, which moved, with styles.css, billing.js, bulk.js and bulk.css, and the revision's hashed dictation.js and
dictation.css, which moved, are read by their URLs - HEAD, signed out: no page of Dictation's gate that the agent may open names them - each
200 and immutable, those that did not move by release 6.0's own names (app.js dd1ddd66e1c4, styles.css 100ec5fa47e4, dictation.js eb27e3e02e96, dictation.css cf3e0d88b212, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f, ops.css cdc57bb4ba2c, ops_session.js eba2fd45af53 - app.js, dictation.js, dictation.css and ops_session.js moved, the others release 6.0's own; each the md5 (first 12) of the revision's blob, recomputed at this fill).
Five rows are new: signed out, `/signed/` leads to the sign-in and back; as the agent, an active member who may not dictate, it is 200 with its
heading, and with its documents or the words of an empty list, of which only the number is printed; the main page links to it exactly where it
lists one; it names the revision's dictation.css and ops_session.js; and that ops_session.js, by its hashed name, is 200 and immutable. The
page asked for is recorded as a read, a row of the automated practice's own.
The live check opens no document and sends nothing new as the GI agent, which sends no POST but its own sign-in and sign-out. It does not
see a coding model, one of Dictation's agents, a library or a limit, nor a legal hold or a recording's key: pre_app_r61.sh and the post-check
read those, in the image, in app's receipt, in the containers and in the database. No live walk is planned: no account the lead can sign in with
on live may dictate (release 4.4's act report; D689), and a real doctor's visit is never one to test with (AGENTS.md: production
verification - never a real doctor's visit); what stands for it is the branch's browser tests of Dictation's page (BROWSER_GATE), the server's
own tests of the page of signed documents and one look at it by hand (Known limits), and the agents' own test
(D1305, D1307). The post-check log it takes is the newest post-check-r61-<stamp>.log in act/ (release 4.6's review, R3: a later-stamped one
refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r61-act-20261224/release/live_check_r61.py --tree
<act>/cpt-studio --revision 0a1c394a7e1d20c831ad882e4bfd99b8fa384e09 --mode live --agent-credentials <the GI agent's flat file> --post-check-log
<the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r61.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 6.0 printed them
and three new, `/signed/` and its two files (`pdf`, `docx`); any 5xx of the new web in its first hour but /health/
is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; every account's password hash, membership and workspace; the
studio and dictation migrations but the two declared; release 4.2's dictation tables, and their rows but by a doctor's use; every
workspace's switch row; release
4.3's bulk rows; release 4.4's, release 4.5's, release 4.6's and release 4.8's rows; every reference source and its facts;
the stored codes, statuses, quotes, citations, page checks, reports and exports (no export made, no stored PDF made again at
install); the seven feature settings; the nine coding models; the coding figures; every static file but app.js, dictation.js, dictation.css
and ops_session.js; the speech key's copy and the coder's copy (unrotated; read only by the application's own loaders: app's two checks of their
form, the worker, and the two free token counts); every variable of the web's and the worker's environment but CPT_STUDIO_RELEASE_SHA, the
image's own - no name added and none taken out; every limit of the web, the worker and the converter; nginx's quillmd vhost and every
co-tenant; the database container, its two numbers and its limit among them; /etc/cpt-studio/; release 6.0's image (kept: the switch-back's
way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; the free token counts of claude-opus-5-6 and
claude-haiku-5-5 with the installed key answered, and PRE-APP PASS, before app (exactly the two migrations pending; no dictation under way;
the image's own library, agents, two new tables and two package versions; the database's numbers 536870912 and 536870913 with
memory.swap.max 0; release 6.0's pair on 9150 with 8 documents at once and its worker the declared memory before, no job queued or running,
release 4.6's and 4.8's rows as their use left them); verify ok; post-check exit 0 (the eleven declared rows and no other but the set-aside
ones; THE NINE CODING MODELS as declared in app's receipt and in both containers, none missing, none more; the seven feature settings in the
receipt and both containers and neither check's effort; the coding figures 8 and 25; pypdf 7.4.2 and sqlparse 0.6.1 in the web and in the
worker themselves; the web's, the worker's and the converter's two numbers one byte apart, memory.swap.max 0 in each one's cgroup and
MemorySwapMax=1 in each one's systemd unit, which a daemon-reload of the host puts back; every workspace's switch row as before; release
6.0's pair replaced 9150 -> 9151); live check exit 0; the access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 6.0's pair serves throughout; the new converter speaks the converter's protocol -
  release 6.0's worker takes any CPT Studio converter that runs: install.py converter_problem with no revision).
- From app on: `act_r61.sh switch-back` to release 6.0's kept pair, its web on 127.0.0.1:9150 (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`); quillmd-cpt back to STAGE_9150. Before it the
  lead asks the members to stay off - all ten practices have Dictation -, takes the read of switchback_read_r61.sh and records the decision
  on it. act_r61.sh refuses it where the decision does not name the newest read, where that read is more than 900 s old or failed halfway,
  and where it found a recording's key (limit 5). Nothing of the database is undone: the two new tables stay (a hold that was set and
  released leaves its rows), and release 6.0 reads neither. Its limits, the ones a person would meet told to the owner before the commit:
  1. release 6.0's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer) - Dictation Studio shows, and nothing is transcribed, written,
     checked or corrected until a forward install: whatever asks for it ends as not available, with nothing sent; it
     codes 8 documents at once and runs its worker under 2560m, as before;
  2. WHAT REFUSES IT. (a) A practice under a legal hold: release 6.0 reads no hold and would delete what one keeps, so the installer refuses
     before anything is started, says how many practices are held, and says to fix forward. None is held at install, and `--hold on` is
     refused while release 6.0's pair serves. (b) An unknown coding run touched since app, until the owner reconciles it on
     admin.quillmd.com (release 4.2's limit, kept); an unknown read of the specialty check or of the quote check does not. Release 6.0 runs
     the date stage, so a batch waiting for its date never refuses it;
  3. NO MODEL MOVES BACK, because none moved. The switch-back gives release 6.0's web and worker the line "Coding models before"
     above, release 6.0's own nine read from its own installer in git - refused before anything starts if they cannot be read -,
     and its receipt records them (`coding_models`): the same nine as the line at install. So it is no way back from
     claude-opus-5-6, which both releases ask for the same sends;
  4. every document queued for coding, or still in its specialty check, stops: the switch-back's close ends its round, and it goes on only
     by a person's Resume, or by Try again where a reading of it had failed. One whose coding reads have begun is finished first - the
     switch-back waits for the worker, up to 60 minutes - and keeps its codes; on a scan its quotes are then not read again, so the ready
     codes that rest on them wait for a person. A document of a bulk upload still waiting for its date of service is not stopped: release
     6.0's worker reads the date and codes it by itself. What a resumed round has paid for is kept: the specialty check's reads, a second
     reading of its quotes, and a first reading, whose second goes to the model that made the first (R49-4). Try again starts a new round,
     which reads the document again, under either release;
  5. A NOTE MADE BY RELEASE 6.1 OPENS UNDER RELEASE 6.0. The form of a note, its kinds, its steps and its states are the same in both, so
     nothing a doctor dictated is lost. A step whose send is out is finished by release 6.1's worker before it stops; one still in line
     is ended by release 6.0's with nothing sent. A dictation in line for its words fails, its recording kept; one in line for its kind
     asks its doctor to choose it, and the writing then ends as not available; one in line for its first writing fails. A document in
     line to be written again or corrected stands in review as it stood. One whose check was in line, a document just written among
     them, stands in review marked "Not checked against your words", and Sign stays off until its doctor presses "I compared it myself"
     or has it checked after a forward install. What was not done can be asked for again after a forward install. What is not there
     until then: the page of signed documents, so a letter, a schedule or a note whose coding waits opens for its doctor alone again; in a
     practice's export, the signed dictations that were never coded; and the reason why a check or a change was not made - of such a
     document release 6.0's page says that it could not be written again, which is not so. A recording sealed with a key of its own would not
     open there: none is, because stored files are not sealed, and switchback_read_r61.sh reads that there is no such key;
  6. NOTHING STORED OF CODING READS OTHERWISE. No file that writes, asks or reads a request of coding moved, so release 6.0 reads every code,
     quote, reading, box, note of the coder's, page check, report and decision as release 6.1 does, and looks for a paid answer by the same
     words; no anesthesia practice closed. An open page reloads once: release 6.0's web answers a page of release 6.1 with its 409.
     switchback_read_r61.sh lists the runs and rounds of limits 2 and 4, and the dictations of limit 5, by id before the decision.
- The no-swap limit stays through a switch-back: this release's installer makes it, as release 6.0's own does, so release 6.0's web and
  worker are started with the one byte too, and the database keeps its number. The switch-back itself reads no number and no cgroup of the
  database, so a reset of that limit does not hold it up: the limit is restored afterwards.
- An app that did not end exit 0, or whose log has no exit line: its receipt first, then ops/INSTALL.md's Recovery notes for the
  state it names - a new pair that already serves is kept and app run again; that second app replaces release 6.1's own
  pair and moves the web 9151 -> 9150 (STAGE_9150), so the post-check's ingress line and app's two lines about the pair
  and the ports are UNEXPECTED for that reason alone and are judged by hand beside the first app's receipt, the live
  check's rows are read by hand, one for one, and a switch-back then puts release 6.0 on 9151; rollback-app, by hand
  through the door, only for the layouts named there, the database judged row by row first (RUNBOOK-r61.md item 12).

## Known limits

- **Release 6.0's limits on what Dictation's agents write still stand**, because no instruction, model, effort or library file of theirs
  moves; they are in its own declaration (docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md). The two that weigh most:
- **The agents were tested on made-up dictations, and read by one reader.** No whole note was written in 41 of the 49 specialties. A
  correction inside a whole run, a change asked for in words, and the check of a document that the doctor wrote themself were not tried with
  real sends; no person's voice was in that test. What stands against a mistake there is the check, the doctor's own reading, Sign, and that
  only made-up patients may be dictated.
- **An agent can be wrong, and code does not judge what it wrote** (DA-5). What the check doubts is put to the doctor; what it misses is
  theirs to see.
- **Of the five findings kept there, three still stand** (D1310); the other two end here, the second only in the
  window where the change was asked: the page now says why a change was not made, and keeps it in its box there.
  Where the end of a send could not be written down, the database having failed twice in a row, the page says for
  some ten minutes that it "has been looked at since" and offers Try again, and for a document Write it
  yourself. The server refuses both until the worker marks the send, and from then on the page says what is so.
  With a document open in two windows, a line kept open under Change it in one while the other has the document checked again settles, once
  it is saved, the doubt that the new check lists under the same number, if that is about the same line: it
  is then off the list, put right or not, and holds Sign back no more. And where the only line of a part
  without a heading is to be written anew in its place, the card may say "To move at the beginning", or "at the end", though the line stays
  where it is; its words are right.
- **Only the last step refused at a dictation's limit is remembered.** When a check and then a change are refused there, the page offers the
  check again; it is refused again, and nothing is sent.
- **With one document open in two windows, or on two computers, a change already made from one can still stand in the other's box**, and
  sending it again makes it and costs it twice. **One that was not made can be gone from the box**, and Sign then opens without it. So a
  document is worked on in one window.
- **If a hold is set while a doctor has the Dictate screen open, Discard is still there.** Pressed, it loses the sound that had not reached
  the server, and the page may say so on the next patient's screen without naming the dictation.
- **A correction that the agents try by themselves and cannot make has no notice of its own.** After a check they correct once, unasked,
  what it found. Where that gives no answer the doubts stay listed for the doctor to settle, and only where the dictation's limit stopped it
  does the page say so. One that the doctor asked for is always said.
- **The legal hold and the recording's key have never been used on live.** None is set and none is made at install; what stands for them is the
  tests and the rehearsal. A hold does not call back a recording already sent to the speech vendor, or a deletion
  already asked of it. It stops deletions: what a member changes without deleting is not kept as it was.
- **No copy of the database is made before or by this act, and none is made on a schedule**: what a hold keeps is kept on this server alone.
  Should there ever be a backup, it knows only the holds of its own day, so after a restore they are set again before anything serves
  (ops/INSTALL.md, "Restoring the database"); and one from before a recording's deletion holds that recording's key too, if it had one.
- **A held practice closes the way back**: while a hold stands, neither a switch-back nor rollback-app runs, and a fault is put right by a
  forward install. Release 6.0's own installer knows no hold and would not refuse: never run its app while a practice is held.
- **No browser test of the branch opens the page of signed documents**, so BROWSER_GATE claims nothing for it. It was looked at by hand in
  Chromium (2026-12-24, 18:01Z, at 084dbf2fe; three made-up documents; 360, 768 and 1280 px wide), but for the empty list, Older and Newest,
  and a damaged file's page.
- **The page of signed documents shows a document's signer alone where this release cannot read its draft**; its files hold the rest. Live
  has no such document: release 6.0 writes the form this release reads.
- **Dictation is for made-up patients alone**, until the six items of dictation/owed.py are done and the contracts with the two vendors are
  signed.
- **That the limit outlives a real daemon-reload has been seen on the database, not yet on the web, the worker or the converter**. The
  host's daemon-reload of 2026-12-22, 20:42:25Z, left the database's at 0. All four read 0 on 2026-12-24 at 06:36:37Z, some twenty minutes
  after the host had restarted many of its services; whether a daemon-reload was among that could not be read (D1306). post_check_r61.sh
  reads in the systemd unit of each of the other three the line a reload puts back, MemorySwapMax=1. Were the database's lifted all the
  same, every reading of the baseline would say so (SWAP RESET).
- **What already stood in the swap file stays there** until it is used or its container is replaced: 4,079,616 bytes of the database's
  memory, as read at release 5.2's act.
- **A document in line at the switch goes on under this release.** pre_app_r61.sh requires no job queued or running, so this is a
  document sent in the minutes between its reading and the switch, against the stay-off. What it has paid for is kept: no request of coding
  moved.
- **So does a dictation begun in those minutes**: its form, its steps and its states are the same in both releases. Its doctor meets the
  reload at the page's next request ("What the owner and members see after the install"); a step of its agents that was under way when the
  old worker stopped is finished by that worker first.
- **The live key's access to the two models** is read once more before app because the read is free and what it guards is every practice:
  were the account refused claude-opus-5-6 or out of credit, coding would stop everywhere, and a switch-back would not help, because release
  6.0 asks the same model. Refused claude-haiku-5-5, a dictation still gets its document, but its doctor has to choose the kind each time.
  No script of the package makes the counts or would say they were not made.
- **Release 6.0's limits on how documents are coded still stand**; they are in its own declaration
  (docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md). Among them: every paid test was made on made-up documents, one run
  each, and no real doctor's document was tried; the bulk upload's date reads and the document search stay on claude-fable-5-2, because
  nobody has tested them on claude-opus-5-6; a damaged PDF can read otherwise than in release 5.1.
- **The switch-back** is read in both releases' code and rehearsed on a test copy. It was never made
  on the live host with this pair.

## What is not claimed

- That Dictation may be used for a real patient.
- That the agents hear, write or check every kind of the 510 well: release 6.0's declaration says what was tried.
- That CPT Studio's libraries have no fault: the dependency audit names none it knows of on the day of SUITE_RESULT's run, but the
  one set aside by name (Pillow's ImageMath, CVE-2026-137940: nothing here imports it, and no release fixes it yet).
- That any code is better or worse for this release: how codes are made does not move.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so.
- That the live check exercises a dictation, a coding round or an uploaded PDF, or that any check of this act does.

## Stop conditions

Release 6.0's: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act under this declaration (After a PRE-APP STOP) -
among them a migration pending other than the two declared, one of their two tables there already, a dictation under way, a send of one
without an outcome, the image's library or one of its four agents other than declared, its pypdf or sqlparse at another version, and the
database's two numbers other than 536870912 and 536870913; a coding model missing, extra or other than the declared line stops the
act at its first preflight when the revision's installer holds it, and is an UNEXPECTED line of the post-check when app's receipt or either
container does; the free token counts of claude-opus-5-6 and claude-haiku-5-5 with the installed key, either one refused, or not made, stops
the act before app; an UNEXPECTED line or any exit but 0 in the
post-check or the live check keeps the QUIET-HOLD and the stay-off until judged (a systemd unit without MemorySwapMax=1 is such a line, and
by itself no reason to switch back); a 5xx of the new web in its first hour but /health/ is STOP AND JUDGE; an objection of the owner's to a
told item stops the act before the next phase up to app (after app, the lead decides the switch-back before the live check); MAIN_DIFF 1
stops before the commit or the merge; a baseline reading that baseline_r61.sh judges SWAP RESET (its exit 5) is restored under its own ruled
act before any number of it is used.

## The window

STAY_OFF_FROM Thursday 24 December 2026, 22:15 UTC = Thursday 24 December 2026, 14:15 Pacific (PST), until the owner is told the install finished; WINDOW Thursday 24 December 2026, 22:20 to Friday 25 December 2026, 00:20 UTC = Thursday 24 December 2026, 14:20 to Thursday 24 December 2026, 16:20 Pacific (PST) (the phases about 2 minutes on the test copy, about 13 on
live by release 6.0's act; the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-24T19:18:27Z and last_maintenance_weekly 2026-12-23T19:06:11Z (baseline_r61.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r61-act-20261224/lead/before-told/baseline-r61-before-told-20261224T214112Z.exit -, its stderr empty, read_at 2026-12-24T21:41:12Z - 32 s BEFORE the told message (21:41:44Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r61-act-20261224/lead/before-told/baseline-r61-before-told-20261224T214112Z.txt, lines 334 and 335, sha256 3ad57e1e8e27d031, its swap limit held): a daily at the same time of day (19:18:27Z) falls outside the WINDOW (2026-12-24T22:20Z to 00:20Z); the weekly ran Wednesday 23 December 2026 19:06Z and falls next on Wednesday 30 December 2026 19:06Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at 2026-12-24T21:41:44Z (line 140596 of the session's transcript, the last message of its turn, 4436 characters, sha256 c4b64c14def3f120bc1d828cb4f5ced850125766a6579ba544412ffa3bc14986, its text kept at /home/claude/cpt-r61-act-20261224/lead/told/told-1.md) and 2026-12-24T22:11:53Z (line 141114 of the session's transcript, the last message of its turn, 588 characters, sha256 98c31a9661677e878845efb41f48538a37e4ce6739e028b273871d3ec13bd9d2, its text kept at /home/claude/cpt-r61-act-20261224/lead/told/told-2.md); no changing phase up to app starts after the
window's end.
