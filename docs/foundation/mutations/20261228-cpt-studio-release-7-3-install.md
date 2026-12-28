# Prospective declaration: CPT Studio release 7.3 (5707f72373d4 to f0c8cc5120d5), a dictated document that its doctor changed by hand after the check says so and can be checked once more, a time zone for each practice, and PostgreSQL 17.12 for the database - blue/green over release 7.2 with the site kept online, but for the few seconds in which the database's container is replaced, right before the switch; two migrations that add one column each and write no row, no reference data, no coding model moved, no request of coding moved, no new package and nothing of the image's making moved, no provisioning, no nginx change, billing off, Dictation left on in all ten practices

<!-- DRAFT. It becomes docs/foundation/mutations/20261228-cpt-studio-release-7-3-install.md, in the directory the ruled-act gate reads; the
lead commits it, never the package's preparation. Every upper-case name in double braces is a placeholder (PLACEHOLDERS.md says who fills it and
from what read); act_r73.sh refuses the committed declaration while one is left. The lines that end in one value between backquotes, the act
checkout in parentheses, the package paragraph, the stages, the Baseline block, the database container's line below it and the deltas heading
with the six rows under it are read by the scripts in exactly these forms (no approval line: billing is off; NO access line: release 7.3 runs no
access act). Written from release 7.2's draft and its committed declaration; tests/t_decl_r73.py and tests/t_docs_r73.py hold it to the scripts.
The package was derived at M0 (REPOINT-r73.md names it); repoint_r73.py moves it to the merge commit
on main of the last of its three pull requests, from which the revision's placeholders are filled. -->

Authority: DA-26 and DA-27 of the ruling docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md. Both are the session's, within
what the owner decided of Dictation: a repair goes into what the agents are told, and no rule of code judges a document (D568, D1300). The time
zone of a practice stands under the owner's orders of 12 and 24 December, as its row in docs/foundation/RULINGS.md says. PostgreSQL's newer
version is an update within the same major one, as the system's packages were in release 7.1, and needs no word of its own; the first message
tells the owner that the site is without its database for a few seconds. **No try on the live models stands behind the new words of the agent
that checks**: the owner's word for money ("test it", D1370) covered the accuracy test and none after it. PAID_CHECKS_RESULT below says what was
tried in its place, and the first message tells the owner so. And D458 (no questions: decide, do, record; money, keys and deletion of data stay
the owner's): this act pays nothing to a provider, makes, copies or rotates no key and deletes no data. Standing authority (AGENTS.md: build,
prove, ship, record); the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 7.2's installed revision to the revision)

`5707f72373d4130f22ce74851124afeb274f044f..f0c8cc5120d505c78a1ef3606c875e2230c10027`: 138 files changed, 6840 insertions(+), 964 deletions(-) - 127 under cpt-studio/ (127 files changed, 4996 insertions(+), 923 deletions(-)), 7 under docs/, and 4 of CI's own (.github/workflows/cpt-studio-scan.yml, .github/workflows/cpt-studio.yml, scripts/ci/cpt-studio-packages.sh, scripts/ci/verify-cpt-studio.sh: the weekly look for waiting updates asks about the database's image and the installer's helper too; of them the list of an image's packages alone is run on this server, by the lead in the act) (git diff --shortstat, read at this fill); 37 files of the application move: 17 of dictation/ (agents/instructions.py, agents/steps.py, agents/visit_words.py, compose.py, export.py, handoff.py, migrations/0013_dictation_time_zone.py, models.py, practice.py, printzone.py, reads.py, render/note_document.py, render/note_pdf.py, static/dictation/dictation.js, views.py, views_note.py, views_passkeys.py); 18 of studio/ (api.py, apps.py, bulk.py, client_contract.py, console.py, customer.py, exports.py, migrations/0034_workspace_time_zone.py, models.py, physician_pdf.py, physician_report.py, physician_xlsx.py, record_bundle.py, static/studio/app.js, static/studio/bulk.js, templates/studio/ops_workspace.html, templates/studio/ops_workspaces.html, zones.py); 2 of cptstudio/ (settings.py, urls.py), of settings.py a comment alone; what they bring stands with the pull requests, below. Of Dictation's agents the second reader has more instructions, for a dictation and for a visit, the writer, the corrector and the one that finds the kind have theirs as they were; the second reader and the corrector are told besides, among what the doctor decided, which line was typed anew or taken out after it had been pointed out; kept under dictation-agents@7 where it was dictation-agents@6; the installer: 39 of its names, 23 of them new: the database's image, PostgreSQL 17.12 for 17.11, the phase db-update that puts it in place and proves it, and what app and verify ask of it; the image that its root helper runs in, a newer build, python:3.14-slim; one word of its account of the log, and that image asks for the data of the time zones; 2 migrations (dictation.0013_dictation_time_zone and studio.0034_workspace_time_zone), each one column (studio_workspace.time_zone and dictation_dictation.time_zone), and no table; 2 addresses more (api/practice-time-zone and ops/workspaces/<uuid:workspace_id>/practice-time-zone); 2 audit events of a new name (operator.workspace_time_zone and practice.time_zone); no setting, no requirement and nothing of deploy/; no file of CMS's, the sixteen as release 7.2 left them; 3 files of the pages (dictation/dictation.js, studio/app.js and studio/bulk.js); the client build customer-2026-12-31 where it was customer-2026-12-30, which 4 programs of ops/ name that no phase of the act runs (dev_preview_server.cjs, scan_customer.py, verify_login.py, walk.cjs); of what coding asks nothing: no file of studio/fable/ and none of studio/reference/; none of quotecheck.py, pagecheck.py and decisions.py of studio/, nor of what stores, seals and opens a file; Dictation's kinds, models and the form of a note as they were; beside all this tests, papers (ops/INSTALL.md, the manual, among them) and what the tests of ops/ compare with; first-parent merges, release 7.3's own: #1669 (a776072c1, feat/dictation-changed-20261228: after a change by hand Dictation says that its check came before it and offers another, and the check asks where something typed looks like a slip: 16 files changed, 382 insertions(+), 84 deletions(-)), #1670 (020ba4a28, feat/db-1712-20261228: the database's program goes from PostgreSQL 17.11 to 17.12, by a phase of the installer's own: 13 files changed, 2281 insertions(+), 74 deletions(-)), #1671 (f0c8cc512, feat/practice-zone-20261228: each practice has its own time zone, and its pages and new reports tell their times in it: 113 files changed, 2650 insertions(+), 708 deletions(-)); and #1668 (263eb0eda, documents alone: 1 file changed, 314 insertions(+): "Record CPT Studio release 7.2's install and its live check"), #1667 (447b2c356, tests alone: 8 files changed, 89 insertions(+), 101 deletions(-): "Run the four longest browser tests in parts, and correct what DA-25 says of the time zone"), #1666 (5b95279b8, documents alone: 1 file changed, 1 insertion(+), 1 deletion(-): "List the packages of the image that serves since release 7.2"), #1665 (4d8b390e5, documents alone: 1 file changed, 1127 insertions(+): "Declare CPT Studio release 7.2's install (d19a2f51d066 to 5707f72373d4): the dates of a dictated schedule, and LibreOffice's second start"); release_r73.json re-derived at the revision by repoint_r73.py - written from DELTAS-r73.md and `git diff --shortstat 5707f72373d4... <rev>` at the revision (DIFF_STAT), its first-parent
merges since release 7.2 named (DIFF_MERGES: release 7.3's own three, feat/dictation-changed-20261228 (#1669), merged by itself, and then
feat/db-1712-20261228 (#1670) and feat/practice-zone-20261228 (#1671), merged in this order, one right after the other, as one declared
batch; release 7.2's declaration (#1665), its act report (#1668) and the list of its image's packages (#1666), documents alone; and the
longest browser tests in parts (#1667), tests alone). Nothing outside cpt-studio/ is built or installed by this act: the weekly look for
waiting updates (.github/workflows/cpt-studio-scan.yml, scripts/ci/cpt-studio-packages.sh) runs at GitHub and reads three lists now,
docs/foundation/live-packages.txt and, beside it, db-packages.txt and helper-packages.txt. The act runs that script once on this server too,
right after `image` and ended before the next phase: two short containers of the new image list its packages, a third, of Debian's own
image, asks what waits, and the answer lies in act/. It changes nothing of the site and stops nothing.

Why: "Checked against your words." went on standing over a dictated document whose doctor had typed a line anew after the check, though the
check had not read that line, and the page offered no other one. And the agent that checks was told never to call wrong what the doctor typed:
250 mg typed where 25 mg had been dictated stood under those words up to the signature (DA-26; found in our own tests, on made-up documents).
Until now Dictation printed Pacific time for every practice, and the coding pages and the reports printed UTC, in which no office here counts;
and a recording begun in New York between midnight and three in the morning carried the day before (DA-27). And the database runs PostgreSQL
17.11, while 17.12 has been out since 2026-11-12, with repairs of its security and of data that could be lost or read wrongly. Nobody but CPT
Studio's own programs signs in to this database, it can be reached from this server alone, and it uses none of the parts whose stored data those
faults could have damaged (read on 2026-12-28): so it was no emergency, and it goes with this release.

What moves: (1) **A document changed by hand after its check says so and can be checked once more** (dictation/compose.py,
dictation/static/dictation/dictation.js; DA-26). The server tells the page whether the doctor changed anything that the one that checks is given
- a line, the title, a heading, a line added, deleted or moved - after the check that stands. The page then says "Checked against your words
before you changed it.", and beside Sign, once nothing else is open there, "You changed it after the check." with the button "Check again",
which has the document read once more as it stands, for two to three cents. It is an offer: signing waits for nothing, nothing is sent unless
somebody presses it, and what it finds is shown and corrected by nobody else. A check asked for this way that is not made takes nothing from the
one that stands; until now it turned Sign off. (2) **The agent that checks asks about what looks like a slip of the hand**
(dictation/agents/instructions.py and visit_words.py, dictation-agents@7), in a dictation, an addendum and a recorded visit: a dose ten times
the one that was said, the other side, a drug whose name is nearly the same, a "no" that is gone. It is a question to the doctor and never a
correction. What may as well be a change of mind is not asked about, nor again what the doctor has answered, which is told to every later check
and correction; but a new slip is a new question, in the same line too. No code compares a dose, a side or a date (D1300). (3) **The database
runs PostgreSQL 17.12** (ops/install.py POSTGRES_IMAGE), put in by a phase of the installer made for it, `db-update`: the same data, the same
volume, the same limits and settings; `app` refuses until it has run. The weekly look for waiting updates asks about the database's image and
about the one in which the installer's root helper runs as well. That helper's own image is a newer one too (HELPER_IMAGE: python:3.14-slim).
(4) **Each practice has a time zone of its own** (studio/zones.py; DA-27), and from the switch on the coding pages tell every time in it, by its
name, and no longer in UTC: "28 Dec 2026, 3:38 AM PST" where they told "28 Dec 2026, 11:38 UTC". An owner sets it on the Team page, CPT Studio
on its console, which asks for one where a practice is made; on offer are the eight zones of the United States, and never UTC; a practice that
has chosen none has the site's, Pacific time, and so has every one of the ten at the install, for the act chooses none for anybody. A report
carries the zone it was made in; and a dictated document keeps the one it was started in, whatever is chosen later, so that nothing signed comes
to say another time than its paper (one exception, after a switch-back: Rollback, limit 6). For that there are **two migrations, one column
each**: studio 0034 (`time_zone` of a practice, empty where none was chosen) and dictation 0013 (`time_zone` of a dictated document, '' in all
that there are: the site's); two addresses (`/api/practice-time-zone` for an owner, and one of the console), two kinds of audit event, and a
client build of its own (customer-2026-12-31). The image phase asks the new image whether it can load every zone, and refuses it where it
cannot. With them tests and documents. The files are named in DELTAS-r73.md.

What does not move: **every request of coding, byte for byte; and of Dictation every request of the agent that hears the kind and of the one
that writes.** request_texts_r73.py has release 7.2's image and this one make the requests of a made-up note, before app and after it, nothing
sent, and holds all 240 of the coders and all 20 of the specialty check to be the same bytes, the ones that ask for a date nobody typed among
them. The one that checks is told three sentences more; and it and the one that corrects are told, among what the doctor decided, which line
they typed anew or took out after it had been pointed out. No model, no step, no form of an agent's answer, no price and no kind of document
moves. The coding models stay, and the words, the two sheets of changed codes, CMS's files and its entries of the codes. How a stored file is
sealed and opened stays, and so does its key: the web and the worker have the key's file, read-only, as release 7.2's have it, the converter and
the database never. What is stored, what one machine reads from another and the bill, with its months and due days, stay in UTC; a report made
before stays as it was made and is given out as before; and the operator's console keeps the operator's zone. Two columns are new and nothing
else of the database's form; no setting moves. requirements.txt and every file of deploy/, the Dockerfile among them, are release 7.2's. Of the
installer nothing moves but the database's part and the image of its root helper, and with them the image phase's question about the time zones
and the access log's word for the two new addresses: its seven feature settings, its documents at once (8), its worker's memory (2560m) and the
one byte of memory + swap of every container are release 7.2's. And it stays at made-up patients alone.

Revision to install: `f0c8cc5120d505c78a1ef3606c875e2230c10027`, the merge commit on main of the last of release 7.3's three pull requests
(feat/dictation-changed-20261228 (#1669), feat/db-1712-20261228 (#1670) and feat/practice-zone-20261228 (#1671); the last one's final head
cfdffdf292512063a9c51d63947b4cdfe70880bc: REPOINT-r73.md). Release 7.2's installed revision,
the pair this act replaces: `5707f72373d4130f22ce74851124afeb274f044f` (installed 2026-12-28, D1373: image cpt-studio:5707f72373d4 =
sha256:b0f68596618850135a37407ab5ceaf85ec87acd4a61254042086f6441c0816f0, its web on 127.0.0.1:9151 behind STAGE_9151 since its own app's
blue/green switch, 9150 -> 9151 at 08:31:13Z, app-20261228T084136182100Z.json; read before app by pre_app_r73.sh: the running web's and
worker's revision labels, the web on 127.0.0.1:9151; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration (/opt/meddoc-pro/.worktrees/cpt-r73-act-20261228),
every phase through /home/claude/cpt-r73-act-20261228/release/act_r73.sh, which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh
--declaration docs/foundation/mutations/20261228-cpt-studio-release-7-3-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision f0c8cc5120d505c78a1ef3606c875e2230c10027 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with the door's ceiling
RULED_ACT_MAX_SECS=9000, fixed in act_r73.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r73.sh compares the first ten at every phase - a difference refuses a changing phase, and any
other, or switch-back, writes it into its log as NOT-AS-DECLARED - post_check_r73.sh its own six, a difference a bound stop): act_r73.sh
01d0c11aaddf751b, pre_app_r73.sh fb8ca656a1a877ea, post_check_r73.sh ccb65b42e2bb68b4, baseline_r73.sh 79d3b06d98d48153,
baseline_compare_r73.py add2930afb3b2895, baseline_diff_r73.sh 5a2f019a2e082fe5, live_check_r73.py 4bf262aa420cf82c,
access_report_r73.sh 25ed8ab7cb455485, request_texts_r73.py 8f8de105741b2c42, seal_check_r73.py 2fa3fea00f35a101, and the
reads made around the act, held_check_r73.sh 0aa35d6a8fcab875, main_diff_r73.sh ff547a04365d8aed and switchback_read_r73.sh
1050729d8d38ae3b; release 7.2's baseline_r72.sh 0c71f79d331cd6d3, unchanged, run by baseline_r73.sh only at its full sha256 (and
the chain under it, each at its own pin).

Only that paragraph binds the package: act_r73.sh and post_check_r73.sh read it from its first line to the blank line after it, each script
named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The agent's flat file the live check reads is made
by release 4.4's own script, run by its path and unchanged (RUNBOOK-r73.md item 6): it stands in no binding paragraph of release 7.3 and is
never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The installer's seven literals, release 7.2's: release_r73.json seven_settings. Neither check's effort is given, each the coder's: a container
or an installer that names CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 7.2.)

Coding models before: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
(NO MODEL MOVES: the two lines hold the same nine. The line at install is what the revision's installer writes (install.py CODING_MODELS) into
the web, the worker and every one-shot but the image phase's own checks of the image; the line before is what release 7.2's post-check read in
its web and its worker (2026-12-28, 08:42:01Z), and what a switch-back gives them again. Dictation's four agents are none of the nine: their two
models stand in the code (dictation/agents/steps.py AGENTS: claude-opus-5-6 writes, checks and corrects, claude-haiku-5-5 hears the kind), and
pre_app_r73.sh reads them in the image itself. A name missing, a name more or another model stops the act at its first preflight, where the
revision's installer holds it, and after app is an UNEXPECTED line of the post-check, which reads app's receipt and both containers.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 7.2's, unmoved: release_r73.json coding_figures. pre_app_r73.sh holds them in the running web and worker before app, post_check_r73.sh
in app's receipt and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354561`.
Worker memory at install: `memory=2684354560 memory_swap=2684354561`.
(2560m and, as memory + swap, one byte more, which leaves the worker no swap and stays through a daemon-reload of the host (R52-3).
pre_app_r73.sh holds the running worker to the first line, post_check_r73.sh the one app starts to the second, with the web's, the converter's
and the database's own two numbers, and in each of the four the cgroup's memory.swap.max 0 and the systemd unit's MemorySwapMax=1, the
database's in the container that db-update makes.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off; turning it on is class (d), the owner's, a package of its own. No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept since. No "Dictation access at install:" line - release 7.3 runs no access act; act_r73.sh and
post_check_r73.sh refuse such a line. All ten practices have Dictation switched on: five since release 4.2's act, the other five by acts of
their own on 2026-12-24 (DA-6), so all ten since 17:08:30Z that day. They keep it: every r46_access row of the Baseline reads `on`, and this act
writes none.)

Stored files at the Baseline: 470 (originals 239, converted PDFs 0, reports 231, recording segments 0, recordings 0, signed files 0), every report sealed, and a key for each of the 7 practices and of the 0 recordings with one.
The count of the stored files: `--command seal-stored-files --by Kasra Rayat`.
(Release 7.3's own two, read by seal_check_r73.py at every phase: a declaration whose lines it cannot take stops the act at its first step,
before anything has changed, and only a switch-back does not hang on them. The first is what the Baseline below counts, all of it sealed, in the
words and the order of the command that counts. The second names the person for whom the installer records that count, as release 7.2's act did;
it is made without `--write`, so it writes nothing. No line speaks of the key: this act makes, moves and copies none.)

The stages: STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` and STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` (the revision's HTTPS template rendered for each port by its installer's
own render - byte-identical to release 7.2's, 994705fe8e61... and 5939fd71656a..., deploy/nginx unchanged since release 7.2; quillmd-cpt
holds STAGE_9151 before app, written by release 7.2's own app at its S3, 2026-12-28 08:31:13Z; app's S3 writes STAGE_9150).

## The phases, in order (act_r73.sh; each a ruled act through the door, its receipt or its verdict read before the next)

1. `originals-1` - the application's own check of every stored original and converted PDF, asked of release 7.2's pair (`manage.py
   verify_originals --all`), on baseline_diff_r73.sh's BASELINE PASS at most 900 s old: as many as the Baseline counts, each opened with its
   practice's key, whole and the recorded one. It writes one security event and nothing else. One file that is not whole, and this act does not
   go on.
2. `preflight` - read-only: the host, the co-tenants, the serving pair (release 7.2's on 9151).
3. `image` - the revision's image `cpt-studio:f0c8cc5120d5`, built as the installer builds it, once originals-1 has passed, on a BASELINE
   PASS at most 900 s old. Nothing of its making moves - its base, Debian's updates of 2026-12-28, LibreOffice and the requirements are
   release 7.2's -, so docker's own layers serve while it holds them, and the code alone is new. Of the requirements' (pip) layer that is
   release 7.2's act-built one: where it is gone, it is built again from the same pins, pip install against PyPI, WITH the network. About
   26 s for that layer: the rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said which). A
   download that fails ends this phase alone, with release 7.2 serving on: **it stops nothing of the site**, nothing of live has changed,
   and the phase is run again once the network answers, after a new preflight and a new BASELINE PASS.
4. `converter` - the revision's converter (no network), replacing release 7.2's, after the image phase's own conversion gate and the converter's
   self-test in the new image. After it the lead's free token counts of claude-opus-5-6 and claude-haiku-5-5 with the installed key
   (MODEL_ACCESS_RESULT's condition; no phase, nothing generated, nothing written).
5. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
6. (pre_app_r73.sh, not a phase - PRE-APP PASS: exactly two migrations pending, studio.0034_workspace_time_zone and
   dictation.0013_dictation_time_zone, and neither of their columns there; what is asked of a made-up note as "What does not move" says, in both
   images; no dictation under way (r61_dictation: none being recorded - a piece of its sound less than ten minutes old -, no step of its agents
   queued or running, no send reserved, sending or without an outcome); in the image itself, asked once with no network, no database and no
   secret, Dictation's library - 51 groups (49 specialties, general documents, schedules), 510 kinds, release 1 - and its four agents on the two
   models above, and pypdf 7.4.2 and sqlparse 0.6.1; the database's container the one of the Baseline's line below, its limit as it has stood
   since 2026-12-22, and the image of PostgreSQL 17.12 and the one of the installer's root helper here on the host; the serving pair release
   7.2's, its coding figures and its worker's memory the lines before, its web and its worker each with the key of the stored files; no job
   queued or running and no send in flight).
7. `db-update` - at once after PRE-APP PASS and right before `app`, both within the same 900 s: the container cpt-studio-db replaced by one of
   the image that the revision's installer pins,
   `postgres:17.12-alpine@sha256:84962f84a57fd2e6333de040999ad81cb6497e10bbf428579955fec06c5db325`, on the same volume and the same data. **For
   a few seconds the site has no database** (one to three when it was tried), and the phase takes about a minute, because the new server is
   proved while it serves. It refuses before it changes anything where something would lose its connection (a job of coding or of Dictation
   queued or running, a request out, a recording heard from in the last ten minutes; act_r73.sh reads the dictations once more right before the
   door), where the image is not on the host, where the data does not lie where the new image looks for it, where another container runs on the
   volume, where the web does not answer, or where the worker has written no beat for two minutes. What was read is kept beside the receipts, in
   numbers. Then the old container is stopped cleanly and put aside as cpt-studio-db-previous, which Docker does not start by itself; the new
   one is started and held to what was read before: its version, the same cluster, every table's rows, the settings of its log, its limits, the
   web's answer, a new beat of every loop of the worker, and a log without a warning. Only then is the old one removed; the volume never is.
   Whatever fails before that, an interrupt too, ends with the old one serving again by itself and the phase failed, and then `app` does not run
   (Rollback, below).
8. `app` - `--coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live
   --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: refused while the database is not on that image; migrate (applies
   the two migrations, while release 7.2's pair serves), the blue/green switch 9151 -> 9150, the new pair given the nine coding models of the
   line above beside release 7.2's seven feature settings, its web and its worker each the key of the stored files, as release 7.2's have it, 8
   documents at once and its worker the 2560m cap, the stored states recomputed (none expected to change). The last of its refusals, right
   before the door: act_r73.sh reads once more that no dictation is under way, because the pre-app reading may be 900 s old by then; where one
   is, or where it could not be read, nothing is started.
9. `verify` - read-only, holding app's availability gate, and the database's container to the image of 17.12. It judges no key of the stored
   files: app's receipt (`files_key` true) and the post-check's own reads of the containers do. Where another website of this server changed its
   own files of the web server while app ran, as in release 7.1's act, verify names their two folders and ends with 1; RUNBOOK-r73.md item 11.6
   says what is held before it is made again.

**Then two looks at the stored files, once verify, the post-check and the live check have passed**, because all of them lie sealed and the new
image has to open them. Both read, neither changes a file, and release 7.3 is installed whatever they say:

10. `originals-2` - step 1 once more, by the new pair: the same line.
11. `seal-count` - the installer's `seal-stored-files` without `--write`: every stored file of every kind is opened with the key and held to the
    bytes that its row records; none is plain, and all that the Baseline counts is sealed. It writes nothing but its receipt.

No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase; nor the phase `db`, which makes a
database's container where there is none and never replaces one. No phase before `db-update` changes the web, the worker or the
database's container, and of the database's rows originals-1 alone adds its one event. `converter` replaces the container that turns a
Word file into a PDF; a conversion asked for in those few seconds fails as busy and can be retried (ops/INSTALL.md).

## What the owner and members see after the install

**Every time on the coding pages reads otherwise from the switch on, in every practice**: "28 Dec 2026, 3:38 AM PST" where it read "28 Dec 2026,
11:38 UTC". It is the one thing that everybody notices. No practice has chosen a time zone yet, so each of the ten has the site's, Pacific time,
and the act chooses none for anybody. An owner of a practice sets another on the Team page, CPT Studio on its console: Eastern, Central,
Mountain, Arizona, Pacific, Alaska, Hawaii or Puerto Rico time.

**A dictated document keeps the zone in which it was started, and a report the one in which it was made.** What was dictated before the install
stays in Pacific time, whatever is chosen later: its printed times, its signature, its files and what the AI is told of its day. So a signed
document never comes to say another time than its paper (one exception, after a switch-back: Rollback, limit 6). A report that was made before
goes on to say UTC: its PDF is given out as it is until its document changes; its Excel file, asked for again, is made anew, counts toward the
limits on reports and stands beside the older one. A new report tells the practice's time, and its headings say "Approved at" without "(UTC)".
The bill goes on to be counted in UTC, and says so.

**After a change by hand the page says that the check came before it.** Where a doctor types a line of a dictated document anew after its check,
"Checked against your words." becomes "Checked against your words before you changed it.", and beside Sign, once nothing else is open there,
stands "You changed it after the check." with the button "Check again". The document is then read once more as it stands, for two to three
cents. Nobody has to press it: signing waits for nothing.

**The check asks about what looks like a slip of the hand**: 250 mg typed where 25 mg was dictated, the other side in the title, a "no" that is
gone. It is a question, and it corrects nothing. What a doctor changes on purpose is not asked about, and what they have answered is not asked
again. The live AI has not been tried with these words.

**A check that was asked for and not made takes nothing away.** The one that stands goes on to stand, the doctor can sign as before, and the
page says that it was not checked again, and why. Until now Sign was off then.

**Everybody loads the page once more.** The client build moves (customer-2026-12-30 to customer-2026-12-31): a page left open from before the
switch is told at its next request that CPT Studio was updated, and works again after a reload. What an open page has recorded of a dictation by
then, and its Finish, are taken from it all the same.

**The site has no database for a few seconds, once, right before the switch.** A page asked for in them says that the service is unavailable,
and comes when it is asked for again; what somebody sends in them is lost and is sent once more. Whoever is signed in stays signed in.

**Nothing is coded again.** No code, status or price of a document moves, and no document that a doctor dictated before is written or checked
again.

**Made-up patients only.** That does not change: the page asks for the doctor's word on it at each dictation and at each visit, and nothing but
the owner's two vendor contracts, the open lists in dictation/owed.py and what release 1b still owes (D400) lifts it.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new to a provider (GET and HEAD, the GI agent's own
  sign-in and sign-out, and release 6.5's address asked for a document that is nobody's; signed out, Retry's address is asked for the same
  nobody's document beside it, and both refuse).
- After install, billing off: a document costs what it did. Of Dictation the one that checks is told three sentences more in each request, a
  small part of a cent, and what "Check again" sends costs two to three cents, for a recorded visit four to eleven, within the document's
  own ceiling. The practice's price does not move. A document's ceiling stays 25 US dollars, a dictation's 3 and a visit's 12.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -: r1's second build, with
  docker's layers there, and its pip layer beside it, which the act may have to build anew (PIP_LAYER_SECONDS), plus originals-1, the converter,
  the pre-app reads, app, verify, originals-2 and seal-count; what the first build took stands in the same line and is not counted, and
  db-update is not in it, for the rehearsal does not run that phase). On live, release 7.2's phases took 13 min 10 s from the image's start to
  verify's end, ten of them app's wait for the old web's connections, which ran to its bound of 600 s (D1373); db-update adds about a minute
  here.

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 23 of 23 exited 0; checks: 3267 of 3267 passed; summary sha256 72e81d13380e64fb` - the whole runner at the revision: tests/run_tests.sh f0c8cc5120d505c78a1ef3606c875e2230c10027 /opt/meddoc-pro/.worktrees/cpt-r73-read-20261228, after the repoint's --apply (REPOINT-RECORD-20261228T142302Z.md) and derive/sha_list_r73.py; and beside it the whole mutation batch at the revision, tests/run_mutants.sh, all of it in one pool (16 and 20 processes at once): 832 of 832 breakages caught by their own check, each restored sha256-equal and each judged only after the unbroken script had passed (315 such runs), every file of the package unchanged by it (lead/proof/prove.py, sha256 ed4473a7913af225; /home/claude/cpt-r73-act-20261228/lead/proof/f0c8cc5120d5/result.json, sha256 0eea0ae25ebb9f92; /home/claude/cpt-r73-act-20261228/lead/proof/f0c8cc5120d5/console.log, sha256 27de086da1edac57). For f0c8cc5120d5
- CANDIDATE_TREE: main_diff_r73.sh with the revision f0c8cc5120d5 against itself: the line after `diff rc` 0 (console /home/claude/cpt-r73-act-20261228/release/act/main-diff-r73-20261228T142315Z.console, sha256 c7e222db1c0960c4) - an identity by design: the candidate (act_r73.sh's, release_r73.json's and derive_r73.py's) is since repoint_r73.py's move (REPOINT-RECORD-20261228T142302Z.md) the revision itself, whose tree a8fd50ec6e2aa86ea227eab73f32bf08256881be is its own; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r73.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the whole suite as CI runs it, on the revision itself: main's own cpt-studio run 52313303665 checked out f0c8cc5120d505c78a1ef3606c875e2230c10027 (tree a8fd50ec6e2aa86ea227eab73f32bf08256881be), success: the Django suite in 6 parts at the same time, its 6333 tests in 266 modules each in exactly one - Ran 6292, OK (skipped=31); identity - Ran 36, OK; the release 3 list - Ran 552, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1707, OK (skipped=29); verification - Ran 62, OK; ops/test_walk.cjs 126 passed of 140, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r73-act-20261228/lead/ci/cpt-studio-f0c8cc5120d505c78a1ef3606c875e2230c10027.log, sha256 62e4d538c72bb9fe). CI skips every browser test (BROWSER_GATE). The whole list also ran on this server at the candidate (bdece1285d1a, whose tree is the revision's own; 2026-12-28, 13:27 to 13:48 UTC): 317 modules, 8,061 tests, 31 skipped, none red.
- BROWSER_GATE: run new for this release, nothing carried from release 7.2: here, on the clean head bdece1285d1a, 2026-12-28T13:49:04Z to 2026-12-28T14:14:42Z: the 16 Chromium modules with Playwright, 48 pieces, each its own process and database, 6 at a time: 128 tests, all OK, none skipped (test_lists 77, test_session_news 5, test_dictation_walk 1, test_dictation_page_browser 14, test_ax_browser 1, test_bulk_layout_browser 1, test_d820_browser 1, test_empty_box_browser 1, test_hold_browser 1, test_redraw_browser 1, test_room_browser 1, test_stall_browser 1, test_place_browser 1, test_dictation_passkeys_browser 1, test_dictation_addendum_browser 1, test_dictation_visit_walk 20; /home/claude/cpt-r52-20261222/logs/r73-final-chromium/RESULT.txt, sha256 c71089a45f19dad4); ops/test_walk.cjs with Playwright 183 of 183, none skipped, and the page tests 1404 of 1404 in five files (/home/claude/cpt-r52-20261222/logs/r73-final-chromium/js-test_walk.log, sha256 c8e6ebccbf1f909b; js-app.test.log, sha256 3ba731139e2eb64f; js-billing.test.log, sha256 5666710e386a882a; js-bulk.test.log, sha256 9c0c1677a737e08a; js-dictation.test.log, sha256 7e75a154de4b50f1; js-main_parity.test.log, sha256 30a67c8e7c4b2d96). All 48 passed at the first time. The same run passed 18 of 18 of ops/test_viewer_speed.cjs, which CI does not run (/home/claude/cpt-r52-20261222/logs/r73-final-chromium/js-test_viewer_speed.log, sha256 ea51951648887cc9). The revision's cpt-studio/ is that head's, file for file (git diff --name-only bdece1285d1a f0c8cc5120d5 -- cpt-studio is empty at this fill). Of the same tests, in the two other engines of Playwright, on bdece1285d1a, the microphone one that the test makes: firefox: test_dictation_walk 1 (/home/claude/cpt-r73-act-20261228/lead/fill/engines-final/firefox-tests.test_dictation_walk.log, sha256 b1226f0942424057), test_dictation_addendum_browser 1 (/home/claude/cpt-r73-act-20261228/lead/fill/engines-final/firefox-tests.test_dictation_addendum_browser.log, sha256 3a9404b9d5e5699d), test_dictation_visit_walk 20 (/home/claude/cpt-r73-act-20261228/lead/fill/engines-final/firefox-tests.test_dictation_visit_walk.log, sha256 84da4ea2af46a811); webkit: test_dictation_walk 1 (/home/claude/cpt-r73-act-20261228/lead/fill/engines-final/webkit-tests.test_dictation_walk.log, sha256 116feaa74f694044), test_dictation_addendum_browser 1 (/home/claude/cpt-r73-act-20261228/lead/fill/engines-final/webkit-tests.test_dictation_addendum_browser.log, sha256 32515f4e56e7bacb), test_dictation_page_browser 14 (/home/claude/cpt-r73-act-20261228/lead/fill/engines-final/webkit-tests.test_dictation_page_browser.log, sha256 41d662ee4af0215d), test_dictation_visit_walk 20 (/home/claude/cpt-r73-act-20261228/lead/fill/engines-final/webkit-tests.test_dictation_visit_walk.log, sha256 824e9d9b0219979f), all OK, none skipped; none of it on a real phone or tablet. As CI runs the walk, without Playwright: 126 passed of 140, 14 skipped (/home/claude/cpt-r73-act-20261228/lead/ci/cpt-studio-f0c8cc5120d505c78a1ef3606c875e2230c10027.log, sha256 62e4d538c72bb9fe). None of them shows a date that the agents read, "read from the note" beside it: no file of a page moves for it, the page's own tests hold how it stands there (tests/frontend/app.test.cjs), and the server's own that a document uploaded singly is given it (tests/test_first_reading.py). What these modules store is stored sealed, each run under a made-up key of its own, and opened again for the page: none of them names the switch. None shows what a person reads while the key cannot be had: the server's own tests hold that (tests/test_key_away.py). test_dictation_walk changes a line by the keyboard after the check, reads there that the check came before the change, asks for another beside Sign and reads its answer. None chooses the time zone of a practice: the page's own tests hold the card on which an owner does (tests/frontend/app.test.cjs), the server's own who may, there and in the console, and what is written of it (tests/test_members.py, tests/test_admin_console.py). test_dictation_visit_walk walks a visit on the page, with sound that the tests make: a visit is recorded in two takes written down read corrected and signed; a start that does not get through is told aloud and the next is a start of its own; without a connection a visit goes on and all of it arrives once and in order; a visit loaded again waits for the doctor and names what was lost; what is lost at the two ends of a visit is told; a microphone that is gone is told at once and only the same one goes on by itself; a visit started in another tab pauses the first which has lost nothing; a dictation spoken in another tab pauses the visit which has none of its words; a visit that went on from another device takes nothing more from the first; a sign in that ends in mid visit keeps its sound for the same doctor; on a small screen the sign the clock and the button are seen from the first moment; a sign in that would end before the visit is renewed without losing the place; a no in the room deletes the visit also while the server is out of reach; another doctors sign in and a sign out by hand leave nothing of a visit; a visit is finished in the tab of the new sign in once the first has sent all of it; a visit resumed in a second tab is let go of by the first; a visit that comes to no note says why and what the doctor can do; what the doctor reads keeps its place while something is drawn above it; every screen fits however much was said; no screen on which a visit may stand speaks of a dictation. That a visit ends at 60 minutes, and that the page asks after a long silence, no browser module waits for: the page tests hold both (tests/frontend/dictation.test.cjs). test_dictation_page_browser presses "Code again with the addendum" on a coded note's page and follows it to the new review; test_dictation_addendum_browser opens the page of signed documents and the coded document's page with an addendum on them. No browser module presses "Copy text": the page tests hold what the press does (tests/frontend/dictation.test.cjs) and the server's the text it gets (tests/test_dictation_practice.py), which is no stored file and is given while the key cannot be had too (tests/test_key_away.py). None discards a visit or a dictation while a step of it is under way: the server's own tests do that (tests/test_dictation_discard.py). Where a browser module has a document coded or a note written, the agents' answers are made up, so none shows what the second reader does with the sentences that are new. None presses the console's button that removes a person's passkeys either: the server's own tests hold it (tests/test_dictation_passkeys.py, tests/test_admin_console.py) (made on the tree that the release's branches make together, or on a commit since which nothing has moved
  that a page is made of or that these tests stand on)
- **Read by others before the merge, each told to refute it** (AGENTS.md: the adversarial pass): Dictation after a change by hand (#1669) by three readers of the finished diff, one after another: nineteen small points, no serious one, all repaired or written down in its ruling, the last reader's own ten probes played again on the repair, and ten planted faults of the page each seen red; the database's phase (#1670) by three, two of them on real servers of the old version and the new: nineteen points, among them an interrupt and a taken port that could leave the site without its database, all repaired, and then 45 interrupts over the new server's start, 25 to the whole group in the steps of the way back and 24 kills with the written steps followed, the database back every time and no marked row lost, 29 of 29 planted faults seen red; the time zones (#1671) by four, on the documents, the pages, the reports and the install: fifteen points, two of them serious (an owner of two practices could set the other one's zone from a page left open; the console offered Pacific time as if somebody had chosen it), all repaired but the two that stand under Known limits (the order of the Excel report's "Approved at" within one day, and a list that refuses whole where one zone cannot be loaded), and 187 planted faults, two of them met by no test at first and by one each now; this package by three, on its window with the database's step, on the checks that say PASS and on what its papers and the two messages to the owner say, with a second one on every finding: nothing serious; the first message would have said that the whole install was tried on a copy, where the database's step was tried by itself, that every document keeps its time zone, where a dictated one does, and that another check costs one cent, where it costs two to three; the rest small places in the runbook, the declaration and two tools, among them the longest time without a database, told too short, and a reading that would have said PASS after the database had been put back by hand; all repaired before the seal but one that needed no repair. What they showed is
  repaired, or stands under Known limits.
- CI_CITATION: read 2026-12-28T14:46:15Z by full SHA (f0c8cc5120d505c78a1ef3606c875e2230c10027; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r73-act-20261228/lead/ci/main-reading-20261228T144613Z.txt, sha256 a10f9c06cb9a485b): CI (push) run 52313303659 (2026-12-28T14:17:00Z to 2026-12-28T14:45:42Z, attempt 1); cpt-studio (push) run 52313303665 (2026-12-28T14:17:00Z to 2026-12-28T14:32:36Z, attempt 1); secrets-scan (push) run 52313303666 (2026-12-28T14:17:00Z to 2026-12-28T14:17:39Z, attempt 1) - each completed/success on that SHA, the one that deploys. It is the merge commit of the last of 2 pull requests, merged one right after the other as one declared batch (lead/merge/batch, last written 2026-12-28T13:34:16Z): #1670 (020ba4a285d3, 2026-12-28T14:16:37Z), then #1671 (f0c8cc5120d5, 2026-12-28T14:16:57Z); what still ran on the merge commits before the last was cancelled by the next merge, as declared, and nothing is cited of it. Of release 7.3's own, merged alone before: #1669 (a776072c1ade, 2026-12-28T11:22:54Z). The revision's tree is that of bdece1285d1a, the join of their heads that this package was built on. The pull requests' own runs at their final heads, each read by full SHA and by branch: #1669 at 06ef1d0b8847500f2e11c99e494702009fafb0ee, read 2026-12-28T12:32:46Z (/home/claude/cpt-r73-act-20261228/lead/ci/pr-1669-1232Z.txt, sha256 9db753a6e300e9ba): CI (pull_request) run 52280683991 (2026-12-28T10:58:49Z to 2026-12-28T11:22:06Z, attempt 1); secrets-scan (pull_request) run 52280683829 (2026-12-28T10:58:49Z to 2026-12-28T10:59:27Z, attempt 1) - each completed/success; cpt-studio (pull_request) run 52280683818 (2026-12-28T10:58:49Z to 2026-12-28T11:13:39Z, attempt 1) completed/success. #1670 at 99d87ea6da00d40890e0fb559cbf052004154e55, read 2026-12-28T14:16:14Z (/home/claude/cpt-r73-act-20261228/lead/ci/pr-1670-20261228T141613Z.txt, sha256 393328757dd3236a): CI (pull_request) run 52302331708 (2026-12-28T13:13:04Z to 2026-12-28T14:15:41Z, attempt 2 - NOT its first attempt: attempt 1 (to 2026-12-28T13:50:49Z) ended in cancelled, its other jobs passed (Marketing build, Private browser and accessibility), Fresh application tests (job 161752032897) was cancelled at its step "Install locked Python dependencies": cancelled by the lead before one test of it had begun: GitHub's machine needed 37 minutes, 13:13:20Z to 13:50:32Z, for fetching the repository (git fetch in actions/checkout), which takes some ten seconds elsewhere, and the cancelling reached the job twelve seconds after that, while Python's packages were being installed. Nothing of the code was at fault, for nothing of it had run; the run's two other jobs had passed. Started again on the same commit, the same job passed in 25 minutes (attempt 2, 13:50:59Z to 14:15:41Z) -); secrets-scan (pull_request) run 52302331581 (2026-12-28T13:13:04Z to 2026-12-28T13:13:46Z, attempt 1) - each completed/success; cpt-studio (pull_request) run 52302331580 (2026-12-28T13:13:04Z to 2026-12-28T13:25:55Z, attempt 1) completed/success. #1671 at cfdffdf292512063a9c51d63947b4cdfe70880bc, read 2026-12-28T14:16:19Z (/home/claude/cpt-r73-act-20261228/lead/ci/pr-1671-20261228T141617Z.txt, sha256 27ca92ca065c81c8): CI (pull_request) run 52304703715 (2026-12-28T13:27:01Z to 2026-12-28T13:52:31Z, attempt 1); secrets-scan (pull_request) run 52304703364 (2026-12-28T13:27:01Z to 2026-12-28T13:27:45Z, attempt 1) - each completed/success; cpt-studio (pull_request) run 52304703594 (2026-12-28T13:27:01Z to 2026-12-28T13:43:47Z, attempt 1) completed/success
- REHEARSAL_RESULT: PASS - `rehearsal_r73.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r73-act-20261228/rehearsal-1; the lead's run; r1 built as cpt-r73-test:f0c8cc5120d5 from f0c8cc5120d505c78a1ef3606c875e2230c10027, r0 as cpt-r73-test:5707f72373d4 from release 7.2) after its selftest (14:23:24Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 14:23:25Z, its verdict at 14:32:58Z: REHEARSAL PASS - every GATE line of both logs a PASS, 110 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 19, forward 34, bulk 8, dates 6, back 21, datesback 3, again 16, datesagain 3 gates passed, 0 failed; the load lines m 18, s 101, b 122 and f 215, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 7.2 served with the same nine, its own (D1273); no model moves; the key of the stored files read-only in the web and the worker of every pair that served; stored files of every kind made by release 7.2, sealed as they came, each opened by release 7.3 after the switch and by release 7.2 after the switch-back; two notes with no date typed coded to their codes with written answers and nothing sent: the day that both first reads found kept, told to every coder and used again by the next round, a day on which they did not agree told to none, and release 7.2 going on with the same day after the switch-back (DA-9); the copy's database on PostgreSQL 17.12 from its start, release 7.2 serving on it before the switch and after the switch-back: the installer's phase db-update, which takes live there from 17.11, was not run here, and its own stand is its proof; release 7.3's two migrations applied at app, dictation.0013_dictation_time_zone and studio.0034_workspace_time_zone, and their columns (studio_workspace.time_zone and dictation_dictation.time_zone) not there before it, there after it and still there with release 7.2 serving again; a page of release 7.2 left open told to reload by release 7.3 (409), and one of release 7.3 by release 7.2; what a made-up document's agents are asked, read in both images: 240 requests of a made-up note, each the same bytes in both images: 112 told no sheet of a year, 80 the one from 2026-07-01 on (bfa69f56d5e5cbb9) and 48 the one from 2027-01-01 on (787bd52a8c389567); 22 second readings told CMS's entries of the codes that are over on their day, of the five that the first answer lists (J3370, S0080, C9309, J0640, J9395), and the codes begun the day after, each from the newest of the 5 files begun on its day (April-2026, January-2026, January-2027, July-2026, October-2026); and 20 requests of the specialty check, each the same bytes in both images: 12 of a typed date, a bulk upload and a round without the diagnosis codes, and 8 of a note that nobody typed a date for, which ask for its date of service first (1640 characters before the text, 1435 before the pages); PIP_LAYER_SECONDS f0c8cc5120d5: 26 cached; IMAGE_BUILD_TIME f0c8cc5120d5: docker build 5.3 s, and the second time 0.5 s; ACT_MINUTES 2 (101 s, measured on the test copy: image 0.5 s - r1's second build, the base and Debian's layer found; its first one, not counted: 5.3 s -, PIP_LAYER_SECONDS 26 s added (r1's pip layer: 26 cached, which the act's image phase builds anew: RUNBOOK-r73.md item 3), originals-1 4.5 s, converter 20.9 s, originals-2 3.9 s, seal-count 12.3 s, the pre-app reads 6.7 s, app 25.5 s - migrate, switch, recompute -, verify 0.8 s); the teardown at 14:33:00Z (the images cpt-r73-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 42a21ddd746d78b2 and harness/logs/rh.log sha256 7bf097f2635cae94
- PAID_CHECKS_RESULT: nothing was sent to a provider for this release, and nothing paid. Of coding nothing that is asked moves ("What does not
  move"), so nothing of it needs a paid test. **The new words of the agent that checks (`dictation-agents@7`) have had no try on the live
  models**, and neither have release 7.2's on the dates of a schedule, which stand in them: no word of the owner's for money covers one. In its
  place fresh agents of the building session answered the application's own requests for made-up documents, whose right answers had been written
  down before: 72 of 72 readings came out so. Each of 14 slips of the hand drew its question; none of 25 changes made on purpose did, nor any of
  15 answers, titles and headings that were meant so. By release 7.2's words one of the 14 had been asked about. PAID-CHECKS.md says what that
  shows, and what it does not
- DICTATION_TEST_RESULT: the first run of the whole accuracy test (ops/eval_dictation) with the live agents, on the owner's word (D1370), on
  2026-12-28 by what release 7.0 told them: 64 made-up documents, 59 dictations from all 49 specialties and five visits; 60 passed whole; 1,521
  of the 1,525 facts in their keys were right, the other four left out, none told wrong, and nothing stood there that nobody had said; $7.07.
  They were judged blind and by hand, by readers who had first found 53 of 53 planted mistakes. Of the four that did not pass, one had a wrong
  key, since mended, one is a visit without two of its small details, and two are schedules whose dates did not stand in their rows, which
  release 7.2 mended. The speech service heard one acted consultation of 458 seconds beside them ($0.03) and told doctor and patient apart
  (PAID-CHECKS.md names the records)
- UNITS_CHECK_RESULT: the same day, by release 7.1's words (`dictation-agents@5`), sixteen documents from fourteen made-up dictations: 15 passed
  whole, 369 of 370 facts were right; $1.65. Every bare number got its unit, and two that could be either of two units were left open and named;
  the operation on the side without a finding was asked about in three runs of three, and so was an addendum that contradicts the signed note on
  an allergy. The one that did not pass is a chemotherapy calendar without its dates, which release 7.2 mended as well
- MODEL_ACCESS_RESULT: both models answered the INSTALLED key in release 7.2's act: claude-opus-5-6 and claude-haiku-5-5, each by the app's own free token count in a throwaway container of release 7.2's image, both COUNTED by 2026-12-28T08:29:50Z (/home/claude/cpt-r72-act-20261228/release/act/model-access-20261228T082946Z.txt, sha256 c99c859c2504646f). No key was copied or rotated since: no receipt of a secrets phase is later than those counts (the names of the install receipts, read at this fill), and this act runs none. What that does not say is that the account still may at the hour of this act: so a free count naming each of the two is made inside the act, after image and converter and before app, in a container of the revision's image (no person's document, nothing generated, nothing billed), and no more than those two: with the words that are new nothing has been asked of a live model; an unanswered count is made again; refused, or never answered, app does not run. The message to the owner leaves the two counts out on purpose (RUNBOOK-r73.md, item 5). For the revision f0c8cc5120d5 (what is known at the commit of the live key's account and the two models. **The act has its own
  condition beside it, before app: one free token count naming claude-opus-5-6 and one naming claude-haiku-5-5, each made with the installed
  key and answered** (RUNBOOK-r73.md item 11.3). Release 7.2's act made these two as well, and both were answered (2026-12-28, 08:29:50Z).
  Either one refused or not made, app does not run)
- HELD_CHECK_RESULT: held_check_r73.sh 5707f72373d4130f22ce74851124afeb274f044f f0c8cc5120d505c78a1ef3606c875e2230c10027, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-r73-read-20261228, as lead/after_merge.sh reads gives it; held_check_r73.sh 0aa35d6a8fcab875; its output /home/claude/cpt-r73-act-20261228/release/act/held-check-f0c8cc5120d5-20261228T142302Z.txt, sha256 3aaf23c9fec61093, 84 lines, its stderr empty), its last line `possibly held: 5`: first-parent merges #1671 #1670 #1669 #1668 #1667 #1666 #1665; 49 runtime files (45 under cpt-studio/, the others: .github/workflows/cpt-studio-scan.yml, .github/workflows/cpt-studio.yml, scripts/ci/cpt-studio-packages.sh, scripts/ci/verify-cpt-studio.sh: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 96 files; 79 declarations and reports naming a runtime file of the range - 14 report(s) (not held by kind) and 60 declarations, each with every named revision an ancestor of the running revision, and 5 READ IT lines, each judged by name and NOT HELD: docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done); docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261222-cpt-studio-db-no-swap-one-byte.md (the database's no-swap limit in the form that lasts, done). Of this range they name cpt-studio/ops/install.py alone. The one declaration merged since is release 7.2's own, whose act ran to its end (verify exit 0 at 2026-12-28T08:41:57Z). This range moves no file of deploy/ and nothing of nginx. Of the installer 424 lines move: the database's image, and the phase that puts it in place, db-update, with what holds to it. That phase makes the database's container anew, and the new one gets its memory and its memory with swap where every one gets them, from db_args: 536870912 and 536870913, the two numbers that the act of 2026-12-22 left. pre_app_r73.sh reads them on the old container right before the phase and post_check_r73.sh on the new one after it, with the byte that keeps them over a daemon-reload. So that act stays in force, and the range overtakes none of the 5
- MAIN_DIFF (reading 1): main_diff_r73.sh /opt/meddoc-pro/.worktrees/cpt-r73-read-20261228 f0c8cc5120d505c78a1ef3606c875e2230c10027 origin/main --fetch at 2026-12-28T15:15:17Z: fetch rc 0, origin/main f0c8cc5120d505c78a1ef3606c875e2230c10027, the line after `diff rc` 0 (console /home/claude/cpt-r73-act-20261228/release/act/main-diff-r73-20261228T151517Z.console, sha256 121d3e9d03024497)
- OWNER_TOLD: 2026-12-28T14:48:55Z (line 73212 of the record of the session 87370c08-bc9b-4fc8-b4cf-da1b0b00c6a9, the last message of its turn, 2880 characters, sha256 a605e8a689e6c1a82fdb236ffe685661b574ba6fe969caf7529b00c8b6a86ca2, its text kept at /home/claude/cpt-r73-act-20261228/lead/told/told-1.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 73212 of the record of the session 87370c08-bc9b-4fc8-b4cf-da1b0b00c6a9, 2026-12-28T14:48:55Z) in the 2 record(s) that lead/window/session names, read at this fill (the reader positive-controlled: it reads the owner's 3 sentences of OWNER_CONTROL in the session that holds them)

## Baseline (read-only, `2026-12-28T15:15:13Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r73.sh are binding)

baseline_r73.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r73.sh, baseline_diff_r73.sh and post_check_r73.sh
hold the declared baseline file to this block byte for byte). Its chain, release 7.2's baseline_r72.sh at its pin and the chain under it, and
baseline_r73.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max 0 and memory.max 536870912, exit 0), and its
db_hostconfig row holds the database's numbers as they have stood since 2026-12-22 (memory 536870912, memory_swap 536870913), which
pre_app_r73.sh requires. The rows that release 7.0 brought (`r70_`) say what is stored, by kind, how much of the reports is sealed - all of
them -, and what each row records of its file; no file is opened for them; the two of this release (`r73_column`), the time zone of a
practice and of a dictated document, read `absent` before app:

    read_at 2026-12-28T15:15:13Z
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
    login_attempts 287
    reference_sources 17
    reference_facts 141188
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
    last_audit coding.round_done 2026-12-22T17:06:13Z 511740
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
    reference_source cms-hcpcs-codes-april2026 cms-hcpcs-codes April-2026 8685 6e4d1923f30fcf79011e9f8e0a8e176a
    reference_source cms-hcpcs-codes-january2026 cms-hcpcs-codes January-2026 8623 6e4d1923f30fcf79011e9f8e0a8e176a
    reference_source cms-hcpcs-codes-january2027 cms-hcpcs-codes January-2027 8929 6e4d1923f30fcf79011e9f8e0a8e176a
    reference_source cms-hcpcs-codes-july2026 cms-hcpcs-codes July-2026 8725 6e4d1923f30fcf79011e9f8e0a8e176a
    reference_source cms-hcpcs-codes-october2026 cms-hcpcs-codes October-2026 8770 6e4d1923f30fcf79011e9f8e0a8e176a
    reference_source cms-hcpcs-modifiers-april2026 cms-hcpcs-modifiers April-2026 383 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-january2026 cms-hcpcs-modifiers January-2026 383 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-january2027 cms-hcpcs-modifiers January-2027 389 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-july2026 cms-hcpcs-modifiers July-2026 384 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-october2026 cms-hcpcs-modifiers October-2026 384 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-mue-practitioner-2026q1 cms-mue-practitioner 2026-Q1 15060 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2026q2 cms-mue-practitioner 2026-Q2 15095 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2026q3 cms-mue-practitioner 2026-Q3 15162 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2026q4 cms-mue-practitioner 2026-Q4 15212 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2027q1 cms-mue-practitioner 2027-Q1 15275 40a09bcd128dd18569a0a01e4fc4cffe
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
    r1_table studio_accessrecord 1352
    r1_table studio_accessrecordrepeat 109
    r1_table studio_securityevent 60130
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 24
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 7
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
    table_rows studio_accessrecord 1352
    table_bytes studio_encounter 311296
    table_bytes studio_providerrun 20054016
    table_bytes studio_codinground 2318336
    table_bytes studio_accessrecord 1671168
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-27T19:20:16Z
    last_maintenance_weekly 2026-12-28T08:42:39Z
    web_db_connections 4
    web_db_connection_ages 2099,2069,2038,1642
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
    r42_migrations dictation 12
    r42_migration_last dictation 0012_visit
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
    r42_content_types dictation 19
    r42_permissions dictation 76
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
    r42_security_events dictation.sweep 60025
    r42_security_events dictation.access_set 10
    r42_app_role_super cptstudio t
    r42_indexes dictation 68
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
    r63_table dictation_practicedetails 0
    r63_column dictation_dictation.adds_to_id uuid/null/none
    r63_column dictation_notesignature.practice_details_id int8/null/none
    r66_column dictation_dictation.recorded_as varchar(10)/not-null/'dictation'::character_varying
    r66_column dictation_dictation.agreed_at timestamptz/null/none
    r66_column dictation_dictation.agreed_words varchar(40)/not-null/''::character_varying
    r66_column dictation_audiosegment.gap varchar(16)/not-null/''::character_varying
    r69_source cms-anesthesia-base-units-2022 2022-01-01/2027-12-31/3fbb43abb6ef2f4b
    r69_source cms-hcpcs-codes-april2026 2026-04-01/2026-06-30/c4c2d3d22507a498
    r69_source cms-hcpcs-codes-january2026 2026-01-01/2026-03-31/8f4a26de1eca8920
    r69_source cms-hcpcs-codes-january2027 2027-01-01/2027-03-31/3431c598c98c8a08
    r69_source cms-hcpcs-codes-july2026 2026-07-01/2026-09-30/5591fed257e4d230
    r69_source cms-hcpcs-codes-october2026 2026-10-01/2026-12-31/08c2202fa92c1d1f
    r69_source cms-hcpcs-modifiers-april2026 2026-04-01/2026-06-30/c4c2d3d22507a498
    r69_source cms-hcpcs-modifiers-january2026 2026-01-01/2026-03-31/8f4a26de1eca8920
    r69_source cms-hcpcs-modifiers-january2027 2027-01-01/2027-03-31/3431c598c98c8a08
    r69_source cms-hcpcs-modifiers-july2026 2026-07-01/2026-09-30/5591fed257e4d230
    r69_source cms-hcpcs-modifiers-october2026 2026-10-01/2026-12-31/08c2202fa92c1d1f
    r69_source cms-mue-practitioner-2026q1 2026-01-01/2026-03-31/e8d68e1fd9838db1
    r69_source cms-mue-practitioner-2026q2 2026-04-01/2026-06-30/76a94f1fe345ade2
    r69_source cms-mue-practitioner-2026q3 2026-07-01/2026-09-30/8b288fb8ba11c81c
    r69_source cms-mue-practitioner-2026q4 2026-10-01/2026-12-31/4574336755ba4e49
    r69_source cms-mue-practitioner-2027q1 2027-01-01/2027-03-31/dae4b7a1c31c9932
    r69_source cms-pfs-rvu26d 2026-10-01/2026-12-31/521ff0f4ecbf13b5
    r70_files original 239
    r70_files converted 0
    r70_files report 231
    r70_files segment 0
    r70_files recording 0
    r70_files note 0
    r70_files held 0
    r70_practices_with_files 7
    r70_recordings_with_sound 0
    r70_reports_sealed studio_exportartifact 22
    r70_reports_sealed studio_reportartifact 209
    r70_report_bytes studio_exportartifact 944454
    r70_report_bytes studio_reportartifact 2013069
    r70_reports_changed studio_exportartifact 0
    r70_reports_changed studio_reportartifact 0
    r70_recorded original 74ff66626e121231b08432c44d36a578
    r70_recorded converted d41d8cd98f00b204e9800998ecf8427e
    r70_recorded studio_exportartifact 998c2aa2ab9585a260094e64b95d67c5
    r70_recorded studio_reportartifact 6a2ba9facbb4ed27dc41ea92affb4cdf
    r70_recorded segment d41d8cd98f00b204e9800998ecf8427e
    r70_recorded recording d41d8cd98f00b204e9800998ecf8427e
    r70_recorded note d41d8cd98f00b204e9800998ecf8427e
    r73_column studio_workspace.time_zone absent
    r73_column dictation_dictation.time_zone absent
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-27T07:45:47.791724219Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r73.sh holds the container to this line before
db-update. From then on it is the one that db-update's receipt names, by its id, its image and its start, and post_check_r73.sh holds it to
that receipt).

## Expected changes, per phase

**Beside what every release moves - the image, the web, the worker and the converter, and the port that the front sends to -, this act moves two
things by itself, both of the database, and nothing else: app's migrate adds two columns (dictation.0013_dictation_time_zone and
studio.0034_workspace_time_zone), and db-update replaces the container cpt-studio-db by one of PostgreSQL 17.12, on the same data.** No time
zone is chosen for a practice, no document is coded, written or checked again, no report is made anew, and no stored file is touched. That every
time on the coding pages is told otherwise from the switch on lies in the new pair's code and in no row.

- originals-1 and originals-2: one security event each, `maintenance.originals_verified`; no other row and no file.
- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:f0c8cc5120d5; converter replaces release
  7.2's converter with the revision's image, its two numbers release 7.2's (1610612736 and 1610612737 bytes).
- db-update: the container cpt-studio-db replaced by a new one, so its id, its image (PostgreSQL 17.11 to 17.12), its start and its command move
  (the old one's is a bare `postgres`; the new one's names the two settings of its log as well, which so far stood in its data alone), and
  nothing else of it: its name, its volume and what lies on it, its port, its secrets file, its two numbers (536870912 and 536870913 bytes), its
  limits and the settings of its log are the same. No row of the reading moves by it. For about a minute the old one stands stopped beside it as
  cpt-studio-db-previous, and is then removed. The web and the worker are not restarted; each loses its connections once, and says so in its
  log.
- app: the migrate applies two migrations while release 7.2's pair serves, each in a transaction of its own: studio.0034_workspace_time_zone
  adds the column time_zone to studio_workspace, empty (NULL) in every row, and dictation.0013_dictation_time_zone adds one of the same name to
  dictation_dictation, NOT NULL with the default '' that the database holds. No stored row is written anew by either, and release 7.2 goes on
  writing its own rows without them, before the switch and after a switch-back. Each waits at most 5 s for its table's lock and tries again, as
  the installer's migrate always does. Django writes one row for each in its list of migrations; no table, content type, permission, index or
  reference row; the stored states recomputed, none changed; no export made. The containers web and worker replaced 9151 -> 9150, each given the
  nine names of "Coding models at install:" beside release 7.2's seven feature settings, and in either environment one value moved,
  CPT_STUDIO_RELEASE_SHA, the image's own, which names the revision, and no name is added or taken out:
  CPT_STUDIO_FILES_KEK_FILE=/run/cpt-studio/files-kek.env and the one file it names, /etc/cpt-studio/files-kek.env, bound there read-only, are
  in these two containers and in no other, as in release 7.2's pair. Every limit of either container is release 7.2's - the web 1073741824 and
  1073741825, the worker 2684354560 and 2684354561, memory.swap.max 0 in each one's own cgroup; quillmd-cpt's upstream to 9150 (STAGE_9150);
  release 7.2's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads, the ones of `/signed/`, of the list of addenda
  and of its own document and report among them - all of the automated practice's own, and written after the post-check, so never in its
  comparison.
- seal-count: no row and no stored file; a receipt in /home/claude/cpt-studio-install-20261023 (manage-<stamp>.json).

**Database deltas against the reading app ran on:**

Six rows, the two migrations' own, each as baseline_r73.sh prints it, its value before app and after (RUNBOOK-r73.md item 10 reads exactly
these six into EXPECTED):

    r42_migrations dictation 12 13
    r42_migration_last dictation 0012_visit 0013_dictation_time_zone
    studio_migrations 33 34
    studio_migration_last 0033_legal_hold 0034_workspace_time_zone
    r73_column studio_workspace.time_zone absent varchar(64)/null/none
    r73_column dictation_dictation.time_zone absent varchar(64)/not-null/''::character_varying

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r73.py's list, which pre_app_r73.sh, baseline_diff_r73.sh and
post_check_r73.sh all carry - are not compared by number. Release 7.3 declares the six rows above and no other (it imports no reference data and
provisions nothing). **Of the stored files the install moves none**: seven practices have a key, and all that is stored lies sealed; what a
practice stores in the window comes in sealed, moves the rows that count it, and is ordinary use like any upload. A time zone that is chosen
once this release serves writes one event, `practice.time_zone` where an owner chose it and `operator.workspace_time_zone` on the console;
neither is set aside, so the post-check names it and the lead judges it by hand. post_check_r73.sh alone sets aside r4_table
studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which the worker's dictation loop moves by one each
30 s: before app it may only grow, and after app every sweep since the Baseline reading is judged by its content (thirteen counts, the standing
ones one set throughout and every other 0). Release 4.3's r43_bulk_rate may only fall (the daily maintenance removes the windows older than a
day). Every other row of the reading is unchanged: release 6.6's four columns (r66_column), the clinical counts - encounters, documents, rounds,
runs, answers, decisions, exports, dictations -, the members and accounts (a password changed in the window is a finding), the reference
sources, their windows (r69_source) and their facts, and every workspace's Dictation switch row and category, workspace by workspace. A
dictation begun, spoken into, signed or discarded in the window moves rows of this kind, as an upload does, and one discarded while a send of it
is out leaves the row that stands in for it: it is named and it stops the act, before app and after it, and is never set aside.

## After the install: the live check (ordinary use, not a phase)

After post_check_r73.sh ends `post-check exit 0`, or has come to its end otherwise and the lead's written judgment names its log
(`--judged`): `live_check_r73.py --mode live` (GET, HEAD for the hashed static files, the GI agent's own sign-in and sign-out, and release
6.5's address asked for a document that is nobody's, with one POST to Retry's address beside it, signed out, to be refused alike): release 1
to 7.2's standing rows - both hosts' /health/ with the revision's digest, the sign-in, its cookies and the AMA line, /api/session's keys,
the console closed to a member, billing's 404s, an ended session refused, the admin host's, Dictation's routes as unknown to the agent and
signed out, the bulk upload's; release 4.6's plain page words, its upload name rule and the shell's accept list; release 4.7's quote check
words; release 4.8's anesthesia words; and release 5.1's, the sentence beside a mark that the second reading placed -, every word cut from
the revision's own app.js, never retyped.

What release 7.3 moves of it: the release's own name in /health/; /api/session with the revision's client header (customer-2026-12-31) 200, and
with release 7.2's (customer-2026-12-30) 409 client_outdated, so a page of release 7.2 left open is told to reload; the session's answer names
the practice's time zone, one of those on offer; and of the static files app.js, bulk.js and dictation.js, which move, each by its own new name.
The revision's hashed app.js, dictation.js, dictation.css, ops_session.js, styles.css, billing.js, bulk.js, bulk.css, dictation-worklet.js and
signed.js are each 200 and immutable (app.js 50df2455caf8, styles.css 7bbf2fa8e540, billing.js 604f4adbf26f, dictation.js da39877e847a, dictation-worklet.js 6ed3cd391013, dictation.css 4e5527e03d30, bulk.js 2d4e101769ef, bulk.css 1d0a0cce8f8f, ops.css 80cfdf3b5c82, ops_session.js 2f24ab14da40, signed.js 488ca5deb6d7 - app.js, dictation.js and bulk.js moved, the others release 7.2's own; each the md5 (first 12) of the revision's blob, recomputed at this fill). Of the two new addresses the practice's, `/api/practice-time-zone`, is asked (GET)
signed out and as the agent, who owns no practice, and refused to both; the console's, which takes a choice alone, is asked signed out and leads
to the sign-in. No choice is sent to either, so no zone is set. Release 6.6's, `GET /api/dictations/<id>/words`, asked for with an id that is
nobody's, is unknown (404) to the agent and signed out, as Dictation's others are. Release 6.5's, `POST /api/encounters/<id>/addenda`, is asked
for a document that is nobody's, so nothing is coded: a GET is answered 405, signed out and as the agent; a POST signed out is refused, 403, and
the agent's is answered 404. Release 6.5's row of `/api/encounters?list=addenda` stands: as the agent 200 with its rows, no cursor, the number
of all, of which only the number is printed, and how many days it looks back, seven or more; and signed out as every list is.
So do release 6.3's rows of its two addresses - the practice's details, and the text of a signed document at an address that names
none -, release 6.2's of the passkeys' four addresses, and release 6.1's five of `/signed/`: signed out, `/signed/` leads to the sign-in and
back; as the agent, an active member who may not dictate, it is 200 with its heading, and with its documents or the words of an empty list,
of which only the number is printed; the main page links to it exactly where it lists one; it names the revision's dictation.css and
ops_session.js, and signed.js too; and that ops_session.js, by its hashed name, is 200 and immutable.

The live check opens no document but one of its own account's, and one report of it (`--own-files`): both downloaded through the page's own
addresses from their sealed files, and held to the sha256 that their rows record; where that account has none, the row says NOT DONE, and
the act report says so. It sends nothing new to a provider: the GI agent sends no POST but its own sign-in and sign-out and the one to
release 6.5's address, which names a document that is nobody's. It presses no Discard. It does not see a coding model, one of Dictation's
agents, a library or a limit, nor a visit, an addendum, a letterhead, a legal hold, a recording's key, a passkey or the key of the stored
files: pre_app_r73.sh and the post-check read those, in the image, in app's receipt, in the containers and in the database. No live walk is
planned: what this release changes of Dictation shows first when a doctor next changes a document after its check, and no script dictates on
live, because its agents are paid sends. What stands for it is the try without a send (PAID_CHECKS_RESULT), what is asked compared in both
releases' images, the rehearsal, and the server's own tests. Of these, what is asked and the rehearsal show only that coding and the install
did not move: neither holds a request of Dictation's agents that write, check or correct. No account the lead can sign in with on live may
dictate (release 4.4's act report; D689), and a real doctor's visit is never one to test with (AGENTS.md: production verification - never a
real doctor's visit). The post-check log it takes is the newest post-check-r73-<stamp>.log in act/ (release 4.6's review, R3: a
later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r73-act-20261228/release/live_check_r73.py --tree <act>/cpt-studio --revision
f0c8cc5120d505c78a1ef3606c875e2230c10027 --mode live --agent-credentials <the GI agent's flat file> --post-check-log <the passing log> --out <a new folder in
act/> --own-files <the answer of lead/own_file.sh>`.

## The access log, the hour before against the hour after

access_report_r73.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 7.2 printed them, and the two new
addresses of a practice's time zone beside them; any 5xx of the new web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the declared and the set-aside ones; every stored file, its bytes and what its row records of it; every
account's password hash, membership and workspace; every migration but the two that this release adds; every table of Dictation, and its rows
but by a doctor's use; every workspace's switch row; every reference source and its facts; what an agent of coding is asked, and one of
Dictation but for the three sentences and what is told of the doctor's answers (What moves, (1) and (2)); the stored codes, statuses, quotes,
citations, page checks, reports and exports (no export made, no stored PDF made again); the seven feature settings; the nine coding models; the
coding figures; every file of a practice's page but app.js, bulk.js and dictation.js; the speech key's copy and the coder's copy (unrotated;
read only by the application's own loaders: app's two checks of their form, the worker, and the free token counts before app); every variable of
the web's and the worker's environment but the image's own, with no name added and none taken out; the files either is given; every limit of the
web, the worker and the converter; nginx's quillmd vhost and every co-tenant; of the database everything but its container's id, image, start
and command: its data, its volume, its cluster, its two numbers, its limit and its settings among them; every file of /etc/cpt-studio/, the key
of the stored files with its name, its owner and its mode among them; release 7.2's image (kept: the switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py), and of the three looks at the stored files the verdict; BASELINE PASS before originals-1
and before image (at most 900 s old each); originals-1 the Baseline's originals and converted PDFs, each whole; the free token counts of
claude-opus-5-6 and claude-haiku-5-5 with the installed key answered, and PRE-APP PASS, before db-update and app (exactly the two migrations
pending; WHAT IS ASKED as after app below; no dictation under way; the image's own library, agents and two package versions; the database's
numbers 536870912 and 536870913 with memory.swap.max 0; release 7.2's pair on 9151 with 8 documents at once, its worker the declared memory
before, and each of the two with the key of the stored files, no job queued or running, release 4.6's and 4.8's rows as their use left them,
release 6.6's four columns as its app left them); db-update `replaced`, its receipt naming both versions, the new container, the seconds
without a database and what was under way (nothing); verify ok; post-check exit 0 (no row moved but the six declared ones and the set-aside
ones; THE DATABASE'S CONTAINER the one of db-update's receipt, on the image of 17.12; WHAT IS ASKED, made of a made-up note in the installed
image and in release 7.2's with no network, no provider and nothing written: the same bytes, as before app; THE FOUR FIGURES OF A VISIT in
the web and in the worker themselves, 12 dollars, 3,600 seconds, 4 worked on at once and 300 pieces in ten minutes, none of them given to a
container; THE KEY OF THE STORED FILES in app's receipt, and in the web and the worker, each with that one file read-only and the setting
that names it, in neither the converter nor the database; THE NINE CODING MODELS as declared in app's receipt and in both containers, none
missing, none more; the seven feature settings in the receipt and both containers and neither check's effort; the coding figures 8 and 25;
pypdf 7.4.2 and sqlparse 0.6.1 in the web and in the worker themselves; the web's, the worker's and the converter's two numbers one byte
apart, memory.swap.max 0 in each one's cgroup and MemorySwapMax=1 in each one's systemd unit and in that of the database's new container,
which a daemon-reload of the host puts back; every workspace's switch row as before; release 7.2's pair replaced 9151 -> 9150); live check
exit 0; then originals-2 and seal-count, each PASS; the access report clean.

## Rollback per phase, and its limits

- Before db-update: nothing to undo (release 7.2's pair serves throughout; the new converter speaks the converter's protocol - release 7.2's
  worker takes any CPT Studio converter that runs: install.py converter_problem with no revision). originals-1's one security event stays.
- `db-update` that fails: it puts the old container back by itself, PostgreSQL 17.11 on the same data, and says what it saw. That took up to
  eight seconds when it was tried, and 13.9 with its port held by somebody else for twelve; at the worst it takes minutes, as a rule no more
  than nine - one for the stop, one for the start of the new container, about two until a new server that runs and does not answer is given up,
  two for the old container's name, one for its start and about two until it answers -, and for that time the site has no database. **That is a
  stop that leaves release 7.2 serving as before**: no `app`; it is judged, and made again or not. Where nothing had been changed yet, it is
  made again under this declaration; where the old container was stopped and started again, its start is another one than the Baseline's line
  says, and the act goes on under a new declaration alone. Two ends are worse, and both name themselves: the old one could not be put back, so
  the site may have no database, and ops/INSTALL.md, Recovery notes, is followed by hand; or it could not be removed beside the new one, which
  is proved, and the receipt says what is done. Two containers never run on the one volume: that would destroy it.
- `db-update` that ended well, and no `app` after it: release 7.2's pair serves on 17.12, which was tried, and nothing is undone. The next act
  goes on from there under a declaration of its own; db-update then says `present`.
- **No way back of the release moves the database: it stays on 17.12.** The switch-back asks nothing of its image. After one, nobody runs
  release 7.2's own `verify` or `db`: they would say that the container runs another image. `db-update --back` puts 17.11 in again by the same
  steps. It is no phase of act_r73.sh: it is for a fault of the server itself, by hand through the door, and never for one of the release
  (RUNBOOK-r73.md item 12).
- From app on: `act_r73.sh switch-back` to release 7.2's kept pair, its web on 127.0.0.1:9151 (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`); quillmd-cpt back to STAGE_9151. Before it the lead
  asks the members to stay off - all ten practices have Dictation -, takes the read of switchback_read_r73.sh and records the decision on it.
  act_r73.sh refuses it where the decision does not name the newest read, and where that read is more than 900 s old or failed halfway.
  Nothing of the database is undone: the two columns stay, and release 7.2 writes its rows without them. Release 7.2's pair is given the key
  of the stored files, as it has it now. Its limits, the chief ones told to the owner before the commit:
  1. release 7.2's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's earlier pair neither
     Dictation mode: no speech engine, no note writer) - Dictation Studio shows, and nothing is transcribed, written, checked or corrected until
     a forward install: whatever asks for it ends as not available, with nothing sent; it codes 8 documents at once and runs its worker under
     2560m, as before;
  2. WHAT REFUSES IT. (a) An unknown coding run touched since app, until the owner reconciles it on admin.quillmd.com; an unknown read of the
     specialty check or of the quote check does not. (b) The key of the stored files, before anything is stopped: where its file no longer
     stands as it was made (a regular file, 10150:10150 0400), or is gone, or opens none of the practices' keys. The containers that would be
     stopped may then hold the last copy of the key, so nobody stops or restarts them by hand either (RUNBOOK-r73.md item 12). A practice under
     a legal hold refuses it no more, nor does a batch waiting for its date, because release 7.2 reads the holds and runs the date stage;
  3. NO MODEL MOVES BACK, because none moved. The switch-back gives release 7.2's web and worker the line "Coding models before" above, release
     7.2's own nine read from its own installer in git - refused before anything starts if they cannot be read -, and its receipt records them
     (`coding_models`). So it is no way back from claude-opus-5-6, which both releases ask for the same sends;
  4. every document queued for coding, or still in its specialty check, stops: the switch-back's close ends its round, and it goes on only by a
     person's Resume, or by Retry where a reading of it had failed. One whose coding reads have begun is finished first - the switch-back waits
     for the worker, up to 60 minutes - and keeps its codes; on a scan its quotes are then not read again, so the ready codes that rest on them
     wait for a person. A document of a bulk upload still waiting for its date of service is not stopped: release 7.2's worker reads the date
     and codes it by itself. What a resumed round has paid for is kept: a second reading of its quotes, a first reading, whose second goes to
     the model that made the first (R49-4), and the specialty check's reads, the two that ask for a date among them, because release 7.2 asks
     every one of them in the same words;
  5. **RELEASE 7.2 OPENS WHAT RELEASE 7.3 STORED, AND SEALS WHAT COMES IN**: the same key and the same code for files. Nothing brings a sealed
     file back to plain, and no release before 6.2 can serve this site any more;
  6. WHAT IS STORED READS THERE AS HERE. Nothing of coding reads otherwise. Of Dictation, a document that was changed by hand after its check
     says "Checked against your words." there again, as before, and offers no other check; a check asked for in that release that gets no answer
     turns Sign off, as before. All else is the same: a dictation and a visit made by release 7.3 open under release 7.2, a Discard is taken
     there at any moment, and passkeys, an addendum and the letterhead are the same. The coding pages and new reports print UTC there again. A
     dictated document prints in the site's one zone, Pacific: as long as no practice has chosen another, that is the same time; a zone that one
     has chosen stays in its row, unread, and serves again after a forward install. What is signed there has the site's time on its paper;
     release 7.3, once it serves again, tells the same moment in the document's own zone, by its letters, on its page and in the line of an
     addendum begun later. An open page is told to reload, because release 7.2 answers customer-2026-12-31 with its 409. A step of Dictation
     whose send is out is finished by release 7.3's worker before it stops, of a visit all the parts of its recording, up to 60 minutes; one
     still in line is ended by release 7.2's with nothing sent: a dictation or a visit in line for its words fails with its recording kept, and
     what was not done can be asked for again after a forward install. One whose check was in line stands in review marked "Not checked against
     your words", and Sign stays off until its doctor presses "I compared it myself" (a visit's page says "the conversation" for "your words").
     So the switch-back is made, where it can wait, while nobody is recording. switchback_read_r73.sh lists the runs and rounds of limits 2 and
     4, the dictations in line, the rows that stand in for discarded ones and the practices with a key, by id before the decision; it counts the
     passkeys, the signatures that name one and the practices with another time zone than the site's.
- **The system packages are the same in both images**: release 7.2's kept image holds Debian's updates of 2026-12-28 as this one does, so a way
  back loses none of them.
- The no-swap limit stays through a switch-back: this release's installer makes it, as release 7.2's own does, so release 7.2's web and worker
  are started with the one byte too, and the database keeps its number. The switch-back itself reads no number and no cgroup of the database, so
  a reset of that limit does not hold it up: the limit is restored afterwards.
- An app that did not end exit 0, or whose log has no exit line: its receipt first, then ops/INSTALL.md's Recovery notes for the state it names
  - a new pair that already serves is kept and app run again; that second app replaces release 7.3's own pair and moves the web 9150 -> 9151
  (STAGE_9151), so the post-check's ingress line and app's two lines about the pair and the ports are UNEXPECTED for that reason alone and are
  judged by the lead beside the first app's receipt, in words by which the live check then runs, and a switch-back then puts release 7.2 on
  9150; rollback-app, by hand through the door, only for the layouts named there, the database judged row by row first (RUNBOOK-r73.md item 12).

## Known limits

This release's own first.

- **The live agents have not read a document under these words** (`dictation-agents@7`): no word for money covers a try. Agents of the building
  session answered in their place, on made-up documents (PAID_CHECKS_RESULT). What the live one does with them shows first when a doctor next
  has a document checked, and the doctor reads its questions before they sign. The first message says so.
- **The check can overlook a slip of the hand, and can ask about a change that was meant**: it is the agent's own judgment, and no code compares
  a dose, a side or a date (D1300). Who types a slip and signs without another check has signed it, as before: the page offers the check and
  holds nobody up.
- **The page knows that something was changed, not what.** A line that was changed and changed back counts as well: one offer too many. A field
  of the typed header, a line saved as it was and an answer to a finding do not count.
- **The check cannot be had at every moment**: while something that was sent waits for somebody to look at it, when the last try met the
  document's ceiling, or while the service does not respond. The page then says so in place of the offer.
- **A practice has Pacific time until somebody chooses.** Nobody is asked to: the first message names the place, the Team page. Only where a
  new practice is made does the console ask for its zone. On offer are the eight zones of the United States and no other.
- **A new choice holds at once for every time on the coding pages, of older documents too, and for what is dictated or reported from then
  on.** A dictation that is open keeps the zone it was started in, and so does every dictated document made before the install, in Pacific
  time.
- **A report that was made before says UTC, and a new one the practice's zone.** Both name their zone, and neither is wrong. An Excel file
  asked for again is made anew and stands beside the older one until its document changes.
- **In an Excel report the column "Approved at" does not sort by time within one day**: its cells are text, as before, and "10:05 AM" stands
  before "9:58 AM".
- **A list that would show the time of a document whose zone cannot be loaded is refused whole**, with a sentence that says so. An image
  that cannot load one of the eight zones is not installed (`manage check --deploy`, in the image phase), so this is met by a damaged image
  alone.
- **What is sent to the site in the seconds without a database is lost** and has to be sent again. The stay-off and the reads of what is under
  way are there for that: nothing that is paid for can be cut off by it.
- **PostgreSQL 17.12 was tried on this host with release 7.2's own image and made-up data**, there and back, and with faults planted on the way:
  a new server that ends at once, an old one that has to be killed, a row that is gone, an interrupt, something under way. Each time the old one
  served again or nothing had been changed. Three readers then tried to break the phase, and what they found is repaired: stopped or killed at
  every step, or with its port taken by somebody else, the site had its database back each time, by the Recovery notes where the phase could not
  do it itself, and no marked row was lost. What the proof cannot see is a row lost in a table that gains another one in the same minute and has
  a third one changed. The live database itself has never been moved before. The phase holds it to what it read right before, table by table,
  and goes back by itself.
- **What release 7.2's declaration tells of dated schedules, of the day of the recording and of LibreOffice's second start stands**
  (docs/foundation/mutations/20261228-cpt-studio-release-7-2-install.md, Known limits): the dates are the agents' own reckoning, only the steps
  still to come are dated and only where there can be no doubt about the day, the day goes to the provider, and a second start does not help
  every file. One thing of it is met here: who corrects the first date of a schedule by hand can have the document checked again, and is asked
  whether the later ones stay or move too. The day of the recording is told in the zone in which the dictated document was started, no longer in
  one zone for all.
- **What release 7.1's declaration tells of a read date, of units, of doubts and of the image stands**
  (docs/foundation/mutations/20261228-cpt-studio-release-7-1-install.md, Known limits): a scan or a photo gets no date, and the two reads can
  make the same mistake; which unit a number always comes in is the agents' own judgment, and one that is left open is named, not asked; the
  image's updates are those of 2026-12-28, and its build needs three archives of the network wherever docker no longer holds a layer. Two of
  its limits release 7.2 met by what the agents are told: the schedule with day numbers in the place of its dates, tried on made-up cases
  alone; and the doubt that was asked once more, of which nobody has tried whether the one that checks then stays silent.
- **What release 7.0's declaration tells of the stored files stands** (docs/foundation/mutations/20261228-cpt-studio-release-7-0-install.md,
  Known limits): if the key is lost, all that is sealed is lost, for good; what sealing does not reach; the copy that its act took lies on this
  same server, and this act takes none and removes none (RUNBOOK-r73.md, Close-out); the site's key cannot be changed; what happens while the
  key is away.
- **Everything else that is known stands as release 6.10's declaration tells it**
  (docs/foundation/mutations/20261227-cpt-studio-release-6-10-install.md, Known limits), of the two sheets of changed codes and of CMS's
  entries, units and modifiers, which reach to 2027-03-31; and what that one leaves to the declarations of releases 6.9 and 6.8
  (docs/foundation/mutations/20261227-cpt-studio-release-6-9-install.md and 20261227-cpt-studio-release-6-8-install.md), of Dictation, of a
  recorded visit, of the pages, of passkeys and holds and of the limits of the containers: nothing of it moves here, but for what those
  three say was never tried with real sends of Dictation's agents, and for the one time zone of all practices, which ends with this release.
  DICTATION_TEST_RESULT tells now what was: the live agents, and made-up dictations, addenda and visits, and of voices one acted
  consultation; still no real doctor's dictation and no real visit. What an install meets of it, and what bears on coding, comes here again.
- **An install, and any stop of the worker, waits for the visit whose recording is being written down**, up to 60 minutes.
- **Dictation is for made-up patients alone**, until the four items that dictation/owed.py still holds are done, the contracts with the two
  vendors are signed and what release 1b still owes is done (D400); a visit until its own list there, ten items, is done as well. What
  release 1b owes is listed in release 7.0's act report
  (docs/deploy-reports/20261228-cpt-studio-cda5653b-release-7-0-install-and-live-check.md, Known limits); of it release 7.1 brought the
  weekly look at the program's libraries, and neither release 7.2 nor this one brings any more of it.
- **A document in line at the switch goes on under this release.** pre_app_r73.sh requires no job queued or running, so this is a document sent
  in the minutes between its reading and the switch, against the stay-off. What it has paid for is kept. **So does a dictation begun in
  those minutes**: its form, its steps and its states are the same in both releases, and what an open page still holds of it gets through,
  and its doctor meets the reload at the page's next request; a step that was under way when the old worker stopped is finished by that
  worker first.
- **The live key's access to the two models** is read once more before app: were the account refused claude-opus-5-6 or out of credit, coding
  would stop everywhere, and a switch-back would not help, because release 7.2 asks the same model. No script of the package makes the counts or
  would say they were not made.
- **Release 6.0's limits on how documents are coded still stand**; they are in its own declaration
  (docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md). Among them: every paid test was made on made-up documents, one run
  each, and no real doctor's document was tried; the bulk upload's date reads and the document search stay on claude-fable-5-2, because nobody
  has tested them on claude-opus-5-6; a damaged PDF can read otherwise than in release 5.1.
- **The switch-back** is read in both releases' code and rehearsed on a test copy. It was never made on the live host with this pair.

## What is not claimed

- That Dictation may be used for a real patient.
- That a date which the agents reckoned is right, that the check finds every slip of the hand, or that the live agents do with the new words
  what was tried in their place: the doctor reads the document before they sign it.
- That a date the agents read from a document is right: two of them agreed on it and its words stand in the document, and a person can correct
  it.
- That a scan's date is read.
- That a practice is where its zone says: an owner or CPT Studio chooses it, and nobody checks it.
- That a unit which the agents wrote is the one the doctor meant, or that every doubt is found.
- That LibreOffice turns every file into a PDF.
- That the system's packages have no fault: nothing is known to wait at Debian or PyPI on the day they were asked.
- That anything else than a stored file or a report is encrypted; or that the data are safe against the loss of this server.
- That a Discard calls back what was already sent.
- That the agents hear, write or check every kind of the 510 well, or that a visit's note holds all that matters of the talk (Known limits).
- That CPT Studio's libraries have no fault: the dependency audit names none it knows of on the day of SUITE_RESULT's run, but the one set aside
  by name (Pillow's ImageMath, CVE-2026-137940: nothing here imports it, and no release fixes it yet).
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so.
- That a check of this act exercises a dictation, a Discard, a coding round or the reading of a date on live.

## Stop conditions

Of the stored files: one that is missing, not the recorded one or not readable at originals-1 stops the act before app. After app a STOP of
originals-2 or of seal-count changes nothing by itself: the release stays, the stay-off and the QUIET-HOLD stay until the lead has judged it
(RUNBOOK-r73.md, "After a STOP of a look at the stored files"). Where a look says that there is no usable key or that the key opens none of the
practices' keys, nobody stops, restarts or replaces the web or the worker, which may hold the only key, and nobody restarts the server.

The install's own: a db-update that did not end exit 0 stops the act before app, whatever it says of the server that serves (Rollback); any
PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act under this declaration (After a PRE-APP STOP) - among them a
migration pending other than the two, one of the two not pending, or one of their columns there already; a request of the made-up note that
moved otherwise than "What does not move" says; a dictation under way, there or at act_r73.sh's own look right before db-update and right
before app, a send of one without an outcome, the image's library or one of its four agents other than declared, its pypdf or sqlparse at
another version, and the database's two numbers other than 536870912 and 536870913; a coding model missing, extra or other than the declared
line stops the act at its first preflight when the revision's installer holds it, and is an UNEXPECTED line of the post-check when app's
receipt or either container does; the free token counts of claude-opus-5-6 and claude-haiku-5-5 with the installed key, either one refused,
or not made, stops the act before db-update; an UNEXPECTED line or any exit but 0 in the post-check or the live check keeps the QUIET-HOLD
and the stay-off until judged (a systemd unit without MemorySwapMax=1 is such a line, and by itself no reason to switch back); a 5xx of the
new web in its first hour but /health/ is STOP AND JUDGE; an objection of the owner's to a told item stops the act before the next phase up
to app (after app, the lead decides the switch-back before the live check); MAIN_DIFF 1 stops before the commit or the merge; a baseline
reading that baseline_r73.sh judges SWAP RESET (its exit 5) is restored under its own ruled act before any number of it is used.

## The window

STAY_OFF_FROM Monday 28 December 2026, 15:15 UTC = Monday 28 December 2026, 07:15 Pacific (PST), until the owner is told the install finished; WINDOW Monday 28 December 2026, 15:15 to Monday 28 December 2026, 17:15 UTC = Monday 28 December 2026, 07:15 to Monday 28 December 2026, 09:15 Pacific (PST) (the phases about 2 minutes on the test copy, about 15 on live by release
7.2's act and the minute of db-update, to which the checks after them add about two; the site kept online but for the seconds of db-update),
placed away from MAINTENANCE_TIMES last_maintenance_daily 2026-12-27T19:20:16Z and last_maintenance_weekly 2026-12-28T08:42:39Z (baseline_r73.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r73-act-20261228/lead/before-told/baseline-r73-before-told-20261228T142415Z.exit -, its stderr empty, read_at 2026-12-28T14:24:16Z - 24 min 39 s BEFORE the told message (14:48:55Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r73-act-20261228/lead/before-told/baseline-r73-before-told-20261228T142415Z.txt, lines 341 and 342, sha256 2aa8bfaad85612a9, its swap limit held): a daily at the same time of day (19:20:16Z) falls outside the WINDOW (2026-12-28T15:15Z to 17:15Z); the weekly ran Monday 28 December 2026 08:42Z and falls next on Monday 4 January 2027 08:42Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at 2026-12-28T14:48:55Z (line 73212 of the record of the session 87370c08-bc9b-4fc8-b4cf-da1b0b00c6a9, the last message of its turn, 2880 characters, sha256 a605e8a689e6c1a82fdb236ffe685661b574ba6fe969caf7529b00c8b6a86ca2, its text kept at /home/claude/cpt-r73-act-20261228/lead/told/told-1.md); no changing phase up to app starts after the
window's end.
