# Prospective declaration: CPT Studio release 7.0 (95501e0784a7 to cda5653b3bc9), the stored files sealed (encrypted at rest) with a key that is never in the database - blue/green over release 6.10 with the site kept online; and in the same window, once the install has passed its checks, the act that seals what is stored already, and a copy of the data right after it; no migration, no reference data, no request of coding and none of Dictation moved, no coding model moved, no new package, no file of a practice's page moved and the client build as it was, no provisioning, no nginx change, billing off, Dictation left on in all ten practices

<!-- DRAFT. It becomes docs/foundation/mutations/20261228-cpt-studio-release-7-0-install.md, in the directory the ruled-act gate reads; the
lead commits it, never the package's preparation, and only after the owner's word on the key is written into its line. Every upper-case name in
double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read); act_r70.sh refuses the committed declaration while one is
left. The lines that end in one value between backquotes, the four lines on the stored files, the act checkout in parentheses, the package
paragraph, the stages, the Baseline block, the database container's line below it, the deltas heading with no row under it, and the table of the
sealing after it are read by the scripts in exactly these forms (no approval line: billing is off; NO access line: release 7.0 runs no access
act). Written from release 6.10's draft and its committed declaration; tests/t_decl_r70.py and tests/t_docs_r70.py hold it to the scripts. The
package was derived at M0 (REPOINT-r70.md names it); repoint_r70.py moves it to the merge commit on main of its one pull request, from which the
revision's placeholders are filled. -->

Authority: the owner's decision that stored files are encrypted (D16, release 1's F1) and the ruling that carries it out,
docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md, DA-17: built and left off, until a release switches it on that waits
for the owner's safe copy of the key. **So this act does not begin without the owner's own word that the key is saved: the line "The owner's
word on the key" below is the one place that holds it.** And D458 (no questions: decide, do, record; money, keys and deletion of data stay
the owner's). No key of the site and none of a provider is made, copied or rotated by this act; the sealing makes each practice's own key in
the database, under the site's. Standing authority (AGENTS.md: build, prove, ship, record); the ruled act through the door,
`scripts/run-ruled-mutation.sh`.

## Delta shipped (release 6.10's installed revision to the revision)

`95501e0784a73e58fdcc053bca7fc31a0eb6ad98..cda5653b3bc947fe679d36ff99b57f85b4aefd66`: 77 files changed, 5798 insertions(+), 536 deletions(-) - 72 under cpt-studio/ (72 files changed, 4250 insertions(+), 536 deletions(-)), 4 under docs/ and scripts/ci/verify-cpt-studio.sh, which makes a key for each run of CI's alone and lists the tests of the card (git diff --shortstat, read at this fill); 23 files of the application move: cptstudio/settings.py, whose FILES_ENCRYPTION is on where release 6.10's was off; 16 of studio/ (api.py, bulk.py, bundle_api.py, disposal.py, exports.py, fable/document.py, file_crypto.py, jobs.py, maintenance.py, management/commands/export_workspace.py, management/commands/seal_stored_files.py, operator.py, reference/code_year.py, sealing.py, static/studio/ops.css, templates/studio/ops_index.html) and 6 of dictation/ (audio_store.py, jobs.py, owed.py, recording_key.py, views.py, worker.py): what stores, opens, seals, exports and removes a stored file, what each of them answers while the key cannot be had and the operator's card (operator.py, maintenance.py, reference/code_year.py, static/studio/ops.css, templates/studio/ops_index.html: the last days of the installed files of codes, a warning in time, and the style of the operator's own pages); beside the application and the tests the installer with its tests, the manual (ops/INSTALL.md), API.md, ARCHITECTURE.md and README.md, the bench, and what Dictation's checks compare with (ops/verification/dictation-contract.json); no migration, no table and no column; no setting that a host gives, no address and no event of a new name; of the installer 21 names, 5 of them new: what it asks of the key of the stored files before it starts or stops a pair, and two counts of Dictation; no file of CMS's, the sixteen as release 6.10 left them; no file of a practice's page, and of the operator's one template and ops.css; the client build stays customer-2026-12-30; of studio/fable/ document.py alone, which opens a document's stored files, and of studio/reference/ one sentence of what code_year.py says of itself; none of specialty.py, quotecheck.py, pagecheck.py and dates.py of studio/ nor the worker's command; what Dictation's four agents are told, of a dictation, an addendum or a visit, word for word as it was, with the kinds, the models and the form of a note; no requirement or deploy file (the Dockerfile among them); first-parent merges, release 7.0's own two: #1656 (cda5653b3, feat/seal-on-20261225: 66 files changed, 3752 insertions(+), 518 deletions(-): "CPT Studio: every stored file is sealed (encrypted at rest)"), #1654 (714f72375, feat/tables-watch-20261227: 12 files changed, 548 insertions(+), 18 deletions(-): "CPT Studio: the console says in time that a file of codes runs out"); and #1653 (e28b32886, documents alone: 1 file changed, 367 insertions(+): "Record CPT Studio release 6.10's install and its live check"), #1652 (dd1ea6352, documents alone: 1 file changed, 1131 insertions(+): "Declare CPT Studio release 6.10's install (c1210156da43 to 95501e0784a7): the procedure codes of late 2026, and codes that have ended"); release_r70.json re-derived at the revision by repoint_r70.py - written from DELTAS-r70.md and `git diff --shortstat 95501e0784a7... <rev>` at the revision (DIFF_STAT), its first-parent
merges since release 6.10 named (DIFF_MERGES: release 7.0's own one; release 6.10's declaration (#1652) and its act report (#1653),
documents alone; and #1654, feat/tables-watch-20261227, which main took in before this release's own and which goes live with it: (7)
below). Nothing outside cpt-studio/ is built or installed by this act.

Why: until now a stored file lies on this server as it came in, and whoever has a copy of the files can read it. Encrypting them is the
first thing that Dictation still owes a real patient (dictation/owed.py), and the owner decided it for every document (D16). Release 6.2
brought what seals and what opens, and made the key; nothing has been sealed since, because a sealed file whose key is lost opens for nobody
any more. Four things are still owed after it, and ten more for a visit, so Dictation stays for made-up patients.

What moves: (1) **What is stored from the switch on is sealed as it comes** (cptstudio/settings.py FILES_ENCRYPTION, 'off' to 'on': a
constant of the image, no setting of a container): an upload's original, its converted PDF, a report, the sound of a dictation and of a
visit, piece by piece, and the files of a signed note. Each practice has a key of its own, made with its first sealed file and kept in the
database wrapped by the site's key, which is never in the database; each recording has one more, which goes when its sound is deleted. A
file's name, its recorded size and its recorded sha256 stay those it came in with. The stored bytes themselves say whether they are sealed,
so plain and sealed files stand side by side and both open. (2) **What is stored already is sealed by this act**, in the same window, once
the install has passed its checks: by the installer's own command `seal-stored-files`, one file at a time, the old bytes kept until the
sealed ones were read back, opened and found to be the same file. The reports of the engine before the Fable build, which nothing reads any
more, are among them. (3) **While the key cannot be had a download says so, and never that a file is broken**: "The stored document cannot
be opened right now. Try again later."; so does a report that is asked for, "The file cannot be made right now. Nothing was saved. Try again
later.". In the page the document's frame stays empty, and an upload gets the server's own error page. A visit is not begun while nothing of
it could be stored ("The recording cannot be stored right now. Try again later."); one that is recorded keeps every piece and can be tried
again; and no document is coded without the pages it is shown with. (4) **The installer asks for the key before it starts or stops a pair**
(ops/install.py: app, switch-back, rollback-app and files-key), names the way on, and tells the owner, after `FOR THE OWNER:`, where
practices' own keys in the database are damaged or gone. (5) **The certificate of a destruction says that a copy of the database or of the
stored files taken before it still holds the data**, until that copy is destroyed or expires; until now it said that none is taken, and this
act takes one. (6) Two small repairs: a folder of recordings that another process takes away in the same moment counts as gone, and the
installer's two counts of dictations past their date leave out the row that stands in for a discarded one. (7) **The operator's front page
says in time that an installed file of codes runs out** (docs/foundation/rulings/2026-12-27-cpt-studio-tables-watch.md): one card more
there. From 30 days before the last day of a kind of CMS's files, and from 60 before the yearly sheet's, it says which files end, when, and
what to install; until then it names the day that all of them reach. The daily maintenance writes these last days into the record that it
makes anyway. No round, no request, no hold and no page of a practice reads any of it. Beside it that console's "Menu" button no longer
stands beside a side menu that is open already. With them tests and documents, among them the manual (ops/INSTALL.md, "The key of the stored
files" and "Switching back"), the contract of Dictation's routes (one answer more, 503 `visit_not_storable`) and dictation/owed.py, one item
shorter. The files are named in DELTAS-r70.md.

What does not move: **every request of coding and every request of Dictation, byte for byte.** How a stored file is opened moves in
studio/fable/document.py, studio/jobs.py and studio/bulk.py, never what is asked: request_texts_r70.py has release 6.10's image and this one
make the requests of a made-up note, before app and after it, and holds all 240 of them to be the same bytes, nothing sent. Of Dictation no
file that writes one of its requests moves; its worker moves in how it opens the sound and in what it says while the key is away. The coding
models stay, and the words, the two sheets of changed codes, CMS's files and its entries of the codes. There is no migration, no table, no
column, no setting that a person gives and no address in it, and no file of a practice's page moves: the client build stays
customer-2026-12-30, so an open page goes on. No container is given anything new: the web and the worker have the key's file, read-only,
since release 6.2's act, the converter and the database never. requirements.txt, the Dockerfile and every file of deploy/ are release
6.10's, and so are the installer's seven feature settings, its documents at once (8), its worker's memory (2560m) and the one byte of memory
+ swap of every container. And it stays at made-up patients alone.

Revision to install: `cda5653b3bc947fe679d36ff99b57f85b4aefd66`, the merge commit on main of release 7.0's one pull request (feat/seal-on-20261225, at the final head
e25bdd6a0f598d847f247c962c0e813f6f087e40: REPOINT-r70.md). Release 6.10's installed revision,
the pair this act replaces: `95501e0784a73e58fdcc053bca7fc31a0eb6ad98` (installed 2026-12-27, D1366: image cpt-studio:95501e0784a7 =
sha256:c6b805f0ae5c48a9154326d3124432c220ea2067b6aeee01dcbc3f7f90d43bb1, its web on 127.0.0.1:9150 behind STAGE_9150 since its own app's
blue/green switch, 9151 -> 9150 at 17:13:51Z, app-20261227T172416382422Z.json; read before app by pre_app_r70.sh: the running web's and
worker's revision labels, the web on 127.0.0.1:9150; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration (/opt/meddoc-pro/.worktrees/cpt-r70-act-20261228),
every phase through /home/claude/cpt-r70-act-20261227/release/act_r70.sh, which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh
--declaration docs/foundation/mutations/20261228-cpt-studio-release-7-0-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision cda5653b3bc947fe679d36ff99b57f85b4aefd66 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with the door's ceiling
RULED_ACT_MAX_SECS=9000, fixed in act_r70.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r70.sh compares the first twelve at every phase - a difference refuses a changing phase and every
step of the sealing, and preflight, verify or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r70.sh its own five, a
difference a bound stop): act_r70.sh ce8ab48d57252f82, pre_app_r70.sh 8d40776efcd63f40, post_check_r70.sh e02535c8a945ca30,
baseline_r70.sh a0e5b6ad92259c59, baseline_compare_r70.py 40e24e1b78ec28f3, baseline_diff_r70.sh ed399b2cfef73085, live_check_r70.py
3cf8e4e0777b43a7, access_report_r70.sh 8939e9660f4aebe1, request_texts_r70.py 2a057e74c1a8c489, seal_check_r70.py
4fe82127f1fdc781, copy_r70.sh 1390425863030fe8, sealed_check_r70.sh 1dc41e7d7ec27a06, and the reads made around the act,
held_check_r70.sh afb447600bfcc19a, main_diff_r70.sh 1a45b7e53f5ea428 and switchback_read_r70.sh 3378662aff185e3b;
release 6.10's baseline_r610.sh b758da79a08f9dd0, unchanged, run by baseline_r70.sh only at its full sha256 (and the chain under it, each at
its own pin).

Only that paragraph binds the package: act_r70.sh and post_check_r70.sh read it from its first line to the blank line after it, each script
named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The agent's flat file the live check reads is made
by release 4.4's own script, run by its path and unchanged (RUNBOOK-r70.md item 6): it stands in no binding paragraph of release 7.0 and is
never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The installer's seven literals, release 6.10's: release_r70.json seven_settings. Neither check's effort is given, each the coder's: a container
or an installer that names CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 6.10.)

Coding models before: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
(NO MODEL MOVES: the two lines hold the same nine. The line at install is what the revision's installer writes (install.py CODING_MODELS) into
the web, the worker and every one-shot but the image phase's own checks of the image; the line before is what release 6.10's post-check read in
its web and its worker (2026-12-27, 17:24:50Z), and what a switch-back gives them again. Dictation's four agents are none of the nine: their two
models stand in the code (dictation/agents/steps.py AGENTS: claude-opus-5-6 writes, checks and corrects, claude-haiku-5-5 hears the kind), and
pre_app_r70.sh reads them in the image itself. A name missing, a name more or another model stops the act at its first preflight, where the
revision's installer holds it, and after app is an UNEXPECTED line of the post-check, which reads app's receipt and both containers.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 6.10's, unmoved: release_r70.json coding_figures. pre_app_r70.sh holds them in the running web and worker before app, post_check_r70.sh
in app's receipt and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354561`.
Worker memory at install: `memory=2684354560 memory_swap=2684354561`.
(2560m and, as memory + swap, one byte more, which leaves the worker no swap and stays through a daemon-reload of the host (R52-3).
pre_app_r70.sh holds the running worker to the first line, post_check_r70.sh the one app starts to the second, with the web's, the converter's
and the database's own two numbers, the cgroup's memory.swap.max 0 in each of the four and, in all but the database, MemorySwapMax=1 in the
systemd unit.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off; turning it on is class (d), the owner's, a package of its own. No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept since. No "Dictation access at install:" line - release 7.0 runs no access act; act_r70.sh and
post_check_r70.sh refuse such a line. All ten practices have Dictation switched on: five since release 4.2's act, the other five by acts of
their own on 2026-12-24 (DA-6), so all ten since 17:08:30Z that day. They keep it: every r46_access row of the Baseline reads `on`, and this act
writes none.)

The key of the stored files: fingerprint `7345512b920b78b2`, by the receipt `files-key-20261225T034746077462Z.json`.
The owner's word on the key: "ok its done" at 2026-12-28T00:47:10Z, session record 87370c08-bc9b-4fc8-b4cf-da1b0b00c6a9
Stored files at the Baseline: 470 (originals 239, converted PDFs 0, reports 231, recording segments 0, recordings 0, signed files 0), none under a legal hold.
Sealing at this act: `--command seal-stored-files --by Kasra Rayat`.
(Release 7.0's own four, read whole by seal_check_r70.py at every phase; a declaration whose lines it cannot take stops the act at its first
step, before anything has changed, and only a switch-back does not hang on them. The first is the key that release 6.2's act made (D1319),
by the receipt of that phase: a fingerprint names a key and gives nothing of it away, and no script of this package opens, prints, copies or
hashes the key's file. The second is the owner's own words, with their time and the record that holds them, written in by the lead alone:
refused while it is not filled in, without words, or dated later than this declaration's commit. The third is what the Baseline below
counts, in the words and the order of the command that seals. The fourth names the person for whom the installer records the act, as release
1's two acts of `manage` did.)

The stages: STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` and STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` (the revision's HTTPS template rendered for each port by its installer's
own render - byte-identical to release 6.10's, 5939fd71656a... and 994705fe8e61..., deploy/ unchanged since release 6.10; quillmd-cpt holds
STAGE_9150 before app, written by release 6.10's own app at its S3, 2026-12-27 17:13:51Z; app's S3 writes STAGE_9151).

## The phases, in order (act_r70.sh; each a ruled act through the door, its receipt or its verdict read before the next)

1. `originals-1` - the application's own check of every stored original and converted PDF, asked of release 6.10's pair (`manage.py
   verify_originals --all`), on baseline_diff_r70.sh's BASELINE PASS at most 900 s old: as many as the Baseline counts, each whole and the
   recorded one. It writes one security event and nothing else. One file that is not whole, and this act does not go on.
2. `preflight` - read-only: the host, the co-tenants, the serving pair (release 6.10's on 9150).
3. `image` - the revision's image `cpt-studio:cda5653b3bc9`, built as the installer builds it, once originals-1 has passed, on a BASELINE
   PASS at most 900 s old. Its requirements are release 6.10's, so its requirements (pip) layer is a cache hit only if release 6.10's
   act-built layer survived, else it is built again from the same pins - pip install against PyPI, WITH the network. About
   18 s for that layer: the rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said which). A
   download that fails ends this phase alone: nothing of live has changed, and the phase is run again once the network answers, after a new
   preflight and a new BASELINE PASS.
4. `converter` - the revision's converter (no network), replacing release 6.10's. After it the lead's free token counts of claude-opus-5-6
   and claude-haiku-5-5 with the installed key (MODEL_ACCESS_RESULT's condition; no phase, nothing generated, nothing written).
5. `seal-before` - the installer's `seal-stored-files` without `--write`, in the revision's image, while release 6.10 still serves: every
   stored file and every report read whole and held to its recorded sha256, its six numbers held to the Baseline's, nothing written. It
   stands before the switch because release 7.0 makes no key for a practice while one of its files cannot be read, and without a key that
   practice could store nothing new.
6. `files-key` - the installer's own phase, only after a seal-before that passed: it finds the key in its place, makes none, leaves the file
   as it is and names its fingerprint. **It ends with exit 1, as it does wherever a key is there already: that is the end announced here**,
   and seal_check_r70.py judges it by its receipt - the state `present`, the fingerprint of the line above, the file as it was made. Another
   fingerprint, or a key that it made because none was there: app is not run, release 6.10 serves on, and the owner is asked.
7. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
8. (pre_app_r70.sh, not a phase - PRE-APP PASS: NO migration pending; what is asked of a made-up note the same bytes in both images; no
   dictation under way (r61_dictation: none being recorded - a piece of its sound less than ten minutes old -, no step of its agents queued
   or running, no send reserved, sending or without an outcome); in the image itself, asked once with no network, no database and no secret,
   Dictation's library - 51 groups (49 specialties, general documents, schedules), 510 kinds, release 1 - and its four agents on the two
   models above, and pypdf 7.4.2 and sqlparse 0.6.1; the database's limit as it has stood since 2026-12-22; the serving pair release 6.10's,
   its coding figures and its worker's memory the lines before, its web and its worker each with the key of the stored files; no job queued
   or running and no send in flight) then `app`, only once seal-before and files-key have passed - `--coding-mode live
   --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live --speech-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (nothing to apply), the blue/green switch 9150 -> 9151,
   the new pair given the nine coding models of the line above beside release 6.10's seven feature settings, its web and its worker each the key
   of the stored files, as release 6.10's have it, 8 documents at once and its worker the 2560m cap, the stored states recomputed (none expected
   to change). The last of its refusals, right before the door: act_r70.sh reads once more that no dictation is under way, because the pre-app
   reading may be 900 s old by then; where one is, or where it could not be read, nothing is started.
9. `verify` - read-only, holding app's availability gate. It judges no key of the stored files: app's receipt (`files_key` true) and the
   post-check's own reads of the containers do.

**Then the sealing, in the same window, once verify, the post-check and the live check have passed; until step 12 release 7.0 is installed
and may stay as it is.** Where the post-check or the live check came to its end and did not pass, the lead's written judgment, which names
it, leads on (RUNBOOK-r70.md 11.8). Each of these steps is judged by seal_check_r70.py against the Baseline, its verdict is written beside
its log, and the next step asks for it:

10. `originals-2` - step 1 once more, by the new pair: the same line.
11. `seal-count` - step 5 once more: the same six numbers, nothing sealed already. The files volume is listed beside it: path, size, mode,
    owner and time, nothing of what a file holds.
12. `seal-write` - the same command with `--write`, at most 900 s after a count that passed: it seals what that count found plain, kind by
    kind. It can be stopped, or killed, and run again, each time after a new count and without another decision: a file is whole at every
    moment, and what is sealed stays sealed.
13. `seal-again` - the count once more: nothing plain is left, everything is sealed. The volume is listed again and held to the first list.
14. `originals-3` - step 1 once more: every original and converted PDF opens from its sealed file and is the recorded one.
15. (copy_r70.sh, not a phase - the copy: the database first, then the files volume, into a new folder
    /var/lib/cpt-studio-exports/copy-r70-<UTC> of root's alone, 0700; both are read back whole. It is taken however step 12 ended, because a
    database from before it holds no key for the files it sealed, and only while no dictation is being recorded, transcribed or written and
    no coding job runs: it looks right before the database and right after the files.)
16. (live_check_r70.py `--after-sealing`, then sealed_check_r70.sh, neither a phase: the live check once more, and a last reading of the
    database held to the table of the sealing below, every other row unchanged.) Only then does the stay-off end.

No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase, and no db phase. No phase before `app`
changes the web or the worker, and of the database originals-1 alone adds its one event. `converter` replaces the container that turns a
Word file into a PDF; a conversion asked for in those few seconds fails as busy and can be retried (ops/INSTALL.md).

## What the owner and members see after the install

**Nothing, while all is well.** On a practice's pages no button and no word moves, and a sealed file opens like any other: an original of 15
MB in about a tenth of a second, where it took less than half of that. Nobody is asked for anything.

**If the key could ever not be read**, a download would say so in the words above ("What moves", 3); in the page the document's frame would
stay empty, and an upload would get the server's own error page. What is stored would wait unharmed. Nobody loses anything by a key that
comes back.

**The first file that a practice stores after the switch waits until all that it has stored is read**, about a second beside 300 documents.
That is why the sealing follows in the same window: it makes that key, and the wait does not come again.

**An open page goes on.** The client build does not move, and no file of a practice's page does.

**The operator's front page has one card more**, "Other code files and their last days". Until the first daily maintenance after the switch
it says that the last one did not read these days yet; from then on it names the day that all of them reach, March 31, 2027 for the files
installed now, and from 30 days before it what to install. No practice sees it.

**Nothing is coded again and no dictation changes.** No code, status or price of a document moves, at the install or by the sealing, and no
document is read again.

**Made-up patients only.** That does not change: the page asks for the doctor's word on it at each dictation and at each visit, and nothing
but the owner's two vendor contracts, the open lists in dictation/owed.py and what release 1b still owes (D400) lifts it.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new to a provider (GET and HEAD, the GI agent's own
  sign-in and sign-out, and release 6.5's address asked for a document that is nobody's; signed out, Retry's address is asked for the same
  nobody's document beside it, and both refuse).
- After install, billing off: no request moves, so a coding review, a dictation and a visit cost what they did. A document's ceiling stays 25 US
  dollars, a dictation's 3 and a visit's 12.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -: r1's build time, its
  pip layer built or cached as it says (PIP_LAYER_SECONDS), plus originals-1, the converter, seal-before, files-key, the pre-app reads, app and
  verify). On live, release 6.10's phases took 15 min 10 s from the image's start to verify's end, ten of them app's wait for the old web's
  connections, which ran to its bound of 600 s (D1366), and a minute and a half of them its cms-facts, a step that this act does not have.
- SEAL_MINUTES: 2 (the same rehearsal, rounded up: from originals-2 to the copy, on as many made-up files as live holds; the live
  check once more, which follows on live, is not in it). On live it has never run.

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 25 of 25 exited 0; checks: 3309 of 3309 passed; summary sha256 fc742845ed3b9952` - the whole runner at the revision: tests/run_tests.sh cda5653b3bc947fe679d36ff99b57f85b4aefd66 /opt/meddoc-pro/.worktrees/cpt-r70-read-20261227, after the repoint's --apply (REPOINT-RECORD-20261228T005059Z.md) and derive/sha_list_r70.py; and beside it the whole mutation batch at the revision, tests/run_mutants.sh, all of it in one pool (16 and 20 processes at once): 885 of 885 breakages caught by their own check, each restored sha256-equal and each judged only after the unbroken script had passed (381 such runs), every file of the package unchanged by it (lead/proof/prove.py, sha256 e8cd8915043152cb; /home/claude/cpt-r70-act-20261227/lead/proof/cda5653b3bc9/result.json, sha256 18473e3e26a38a3a; /home/claude/cpt-r70-act-20261227/lead/proof/cda5653b3bc9/console.log, sha256 dd69679fc42d229c). For cda5653b3bc9
- CANDIDATE_TREE: main_diff_r70.sh with the revision cda5653b3bc9 against itself: the line after `diff rc` 0 (console /home/claude/cpt-r70-act-20261227/release/act/main-diff-r70-20261228T005115Z.console, sha256 daea161a93efd786) - an identity by design: the candidate (act_r70.sh's, release_r70.json's and derive_r70.py's) is since repoint_r70.py's move (REPOINT-RECORD-20261228T005059Z.md) the revision itself, whose tree 0094b811e8f8100757a36e7fbe38d1593915281b is the pull request's final head's, e25bdd6a0f598d847f247c962c0e813f6f087e40; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r70.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the whole suite as CI runs it, on the revision itself: main's own cpt-studio run 52197754342 checked out cda5653b3bc947fe679d36ff99b57f85b4aefd66 (tree 0094b811e8f8100757a36e7fbe38d1593915281b), success: the Django suite in 6 parts at the same time, its 6213 tests in 262 modules each in exactly one - Ran 6172, OK (skipped=31); identity - Ran 36, OK; the release 3 list - Ran 501, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1649, OK (skipped=29); verification - Ran 62, OK; ops/test_walk.cjs 126 passed of 140, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r70-act-20261227/lead/ci/cpt-studio-cda5653b3bc947fe679d36ff99b57f85b4aefd66.log, sha256 34dc3de6206716a0). CI skips every browser test (BROWSER_GATE). The whole list also ran on this server with the switch on, at the branch's head after releases 6.9 and 6.10 were joined (34fd19b6e, 2026-12-27, 17:37 to 18:21 UTC): 310 modules, 7,862 tests, 31 skipped, none red. Two commits came after it, and what they touch ran on each: with the operator's card joined (af41de666) the 19 modules near it, 752 tests, one skipped, none red; and with the last commit's words in four tests and the manual (e25bdd6a0) the 34 modules that read the manual, 1,246 tests, 2 skipped, none red.
- BROWSER_GATE: run new for this release, nothing carried from release 6.10: here, on the clean head af41de666971, 2026-12-27T20:03:27Z to 2026-12-27T20:37:04Z: the 16 Chromium modules with Playwright, 48 pieces, each its own process and database, 6 at a time: 128 tests, all OK, none skipped (test_lists 77, test_session_news 5, test_dictation_walk 1, test_dictation_page_browser 14, test_ax_browser 1, test_bulk_layout_browser 1, test_d820_browser 1, test_empty_box_browser 1, test_hold_browser 1, test_redraw_browser 1, test_room_browser 1, test_stall_browser 1, test_place_browser 1, test_dictation_passkeys_browser 1, test_dictation_addendum_browser 1, test_dictation_visit_walk 20; /home/claude/cpt-r52-20261222/logs/r70-browser-1/RESULT.txt, sha256 a7c3e8f97bbd6b67); ops/test_walk.cjs with Playwright 183 of 183, none skipped, and the page tests 1395 of 1395 in five files (/home/claude/cpt-r52-20261222/logs/r70-browser-1/js-test_walk.log, sha256 da8d5b021c3a3eb4; js-app.test.log, sha256 eaccbff383fa06bc; js-billing.test.log, sha256 3c557a8c697dcde2; js-bulk.test.log, sha256 665cb8aa8fe4e458; js-dictation.test.log, sha256 4cba2cb38f04424d; js-main_parity.test.log, sha256 c45251c7ae9a542b). All 48 passed at the first time. The same run passed 18 of 18 of ops/test_viewer_speed.cjs, which CI does not run (/home/claude/cpt-r52-20261222/logs/r70-browser-1/js-test_viewer_speed.log, sha256 2afd6ca78be49574). Since that head the revision moves under cpt-studio/ ops/INSTALL.md, ops/test_install_files_key.py: the installer's own tests and the installer's manual; no page, script, style, template or view, and no file that these tests stand on. Of the same tests, in the two other engines of Playwright, on af41de666971 (nothing that a page is made of, or that these tests stand on, has moved since), the microphone one that the test makes: firefox: test_dictation_walk 1 (/home/claude/cpt-dict-next-20261224/sealon/logs/engines-r70-browser-1/firefox-tests.test_dictation_walk.log, sha256 778425ebf97d5cdf), test_dictation_addendum_browser 1 (/home/claude/cpt-dict-next-20261224/sealon/logs/engines-r70-browser-1/firefox-tests.test_dictation_addendum_browser.log, sha256 3c28f54af1c74386), test_dictation_visit_walk 20 (/home/claude/cpt-dict-next-20261224/sealon/logs/engines-r70-browser-1/firefox-tests.test_dictation_visit_walk.log, sha256 722383cfdae863be); webkit: test_dictation_walk 1 (/home/claude/cpt-dict-next-20261224/sealon/logs/engines-r70-browser-1/webkit-tests.test_dictation_walk.log, sha256 92076ad4d0423e1d), test_dictation_addendum_browser 1 (/home/claude/cpt-dict-next-20261224/sealon/logs/engines-r70-browser-1/webkit-tests.test_dictation_addendum_browser.log, sha256 7a6cc1744fde372a), test_dictation_page_browser 14 (/home/claude/cpt-dict-next-20261224/sealon/logs/engines-r70-browser-1/webkit-tests.test_dictation_page_browser.log, sha256 cd8c049572455126), test_dictation_visit_walk 20 (/home/claude/cpt-dict-next-20261224/sealon/logs/engines-r70-browser-1/webkit-tests.test_dictation_visit_walk.log, sha256 18ad11027c949686), all OK, none skipped; none of it on a real phone or tablet. As CI runs the walk, without Playwright: 126 passed of 140, 14 skipped (/home/claude/cpt-r70-act-20261227/lead/ci/cpt-studio-e25bdd6a0f598d847f247c962c0e813f6f087e40.log, sha256 6b2e106e23eff6b6). What these modules store is stored sealed, each run under a made-up key of its own, and opened again for the page: none of them names the switch, test_dictation_walk, which had it off until now, among them. None shows what a person reads while the key cannot be had: the server's own tests hold that (tests/test_key_away.py), and they hold the act that seals what was stored before (tests/test_seal_stored_files.py, tests/test_sealed_files.py, tests/test_sealed_reports.py, tests/test_lost_key.py), which the rehearsal ran on a copy (REHEARSAL_RESULT). None opens the operator's front page, where the card of the files of codes stands: the server's own tests hold the card (tests/test_tables_watch.py) and the rule that hides that console's "Menu" button (tests/test_r4_console.py). test_dictation_visit_walk walks a visit on the page, with sound that the tests make: a visit is recorded in two takes written down read corrected and signed; a start that does not get through is told aloud and the next is a start of its own; without a connection a visit goes on and all of it arrives once and in order; a visit loaded again waits for the doctor and names what was lost; what is lost at the two ends of a visit is told; a microphone that is gone is told at once and only the same one goes on by itself; a visit started in another tab pauses the first which has lost nothing; a dictation spoken in another tab pauses the visit which has none of its words; a visit that went on from another device takes nothing more from the first; a sign in that ends in mid visit keeps its sound for the same doctor; on a small screen the sign the clock and the button are seen from the first moment; a sign in that would end before the visit is renewed without losing the place; a no in the room deletes the visit also while the server is out of reach; another doctors sign in and a sign out by hand leave nothing of a visit; a visit is finished in the tab of the new sign in once the first has sent all of it; a visit resumed in a second tab is let go of by the first; a visit that comes to no note says why and what the doctor can do; what the doctor reads keeps its place while something is drawn above it; every screen fits however much was said; no screen on which a visit may stand speaks of a dictation. That a visit ends at 60 minutes, and that the page asks after a long silence, no browser module waits for: the page tests hold both (tests/frontend/dictation.test.cjs). test_dictation_page_browser presses "Code again with the addendum" on a coded note's page and follows it to the new review; test_dictation_addendum_browser opens the page of signed documents and the coded document's page with an addendum on them. No browser module presses "Copy text": the page tests hold what the press does (tests/frontend/dictation.test.cjs) and the server's the text it gets (tests/test_dictation_practice.py), which is no stored file and is given while the key cannot be had too (tests/test_key_away.py). None discards a visit or a dictation while a step of it is under way: the server's own tests do that (tests/test_dictation_discard.py). Where a browser module has a document coded, the agents' answers are made up. None presses the console's button that removes a person's passkeys either: the server's own tests hold it (tests/test_dictation_passkeys.py, tests/test_admin_console.py) (made new for this release, on the commit that it names: no file of a practice's page moves, but what the
  server answers does, and every stored file behind these pages is sealed there)
- **Read by others before the merge, each told to refute it** (AGENTS.md: the adversarial pass): the sealing of the stored files by readers told to break it, in five rounds, each on the change as it then stood: two of them, one on the store, one on the installer and the manual, found 21 points, two met by both, every one true, of which 16 were repaired and five stand among the known limits; a third look at those repairs compared 705 coding rounds with the code from before them and 192 with the key away, none of them coded on other pages, and found four small points, repaired; two who had not seen the change, and one more for each who tried what they had found, ten points, none in normal operation, the worst a second key for a practice of which something lay sealed already, all repaired (4f79efee1); that commit and the join with the recorded visit two more, with a skeptic for each: 15 points, all low, 13 repaired or put right (4e86f695d) and two among the known limits; the join with release 6.8 two more, whose finds a skeptic tried: nothing in the store, in 61 rounds of every kind of Discard under load, with the act stopped or killed at 588 points and 320 made-up sites held against a model of the act, and seven small points in the installer and the manual, all repaired (2c8bf0b50); 247 rules of it were broken one at a time, each caught by its own test, and nothing was found that loses a file, stores one plain while the switch is on or stops a right install; since then the branch took in releases 6.9 and 6.10 (34fd19b6e, on which the whole list of tests ran here), the operator's card (af41de666) and other words in four tests (e25bdd6a0), read by the lead alone; and this package by four readers with a lens each and a second one on the findings of each: 19 points, every one true, none that a file could be lost or changed, repaired in one round before its seal, the one of weight that after a post-check that had not passed the sealing could not have been begun, whatever the lead decided; two faults of the package's own were found by its runs after that, not by a reader, and repaired by the lead: a test that opened too many connections on this host, and the last look, which took the site's own weekly check of the originals for a second event of the act's. What they showed is
  repaired, or stands under Known limits.
- CI_CITATION: read 2026-12-28T01:13:26Z by full SHA (cda5653b3bc947fe679d36ff99b57f85b4aefd66; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r70-act-20261227/lead/ci/main-reading-20261228T011324Z.txt, sha256 d3810bc1e9280bc9): CI (push) run 52197754272 (2026-12-28T00:49:58Z to 2026-12-28T01:12:52Z, attempt 1); secrets-scan (push) run 52197754260 (2026-12-28T00:49:58Z to 2026-12-28T00:50:38Z, attempt 1) - each completed/success on that SHA; cpt-studio (push) run 52197754342 (2026-12-28T00:49:58Z to 2026-12-28T01:06:17Z, attempt 1) completed/success on that SHA. The pull request #1656's runs at its final head e25bdd6a0f598d847f247c962c0e813f6f087e40, read 2026-12-28T01:15:38Z by full SHA and by branch (/home/claude/cpt-r70-act-20261227/lead/ci/pr-reading-20261228T011536Z.txt, sha256 5e15d93618fbdaf8): CI (pull_request) run 52165833251 (2026-12-27T20:18:58Z to 2026-12-27T20:47:18Z, attempt 1); cpt-studio (pull_request) run 52165833041 (2026-12-27T20:18:58Z to 2026-12-27T20:31:42Z, attempt 1); secrets-scan (pull_request) run 52165833173 (2026-12-27T20:18:58Z to 2026-12-27T20:19:40Z, attempt 1) - each completed/success before it merged; they ran on GitHub's test merge 37f7ec41637467efc8f662c56deb17a87daf971a, whose tree 0094b811e8f8100757a36e7fbe38d1593915281b is the merge commit's
- REHEARSAL_RESULT: PASS - `rehearsal_r70.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r70-act-20261227/rehearsal-1; the lead's run; r1 built as cpt-r70-test:cda5653b3bc9 from cda5653b3bc947fe679d36ff99b57f85b4aefd66, r0 as cpt-r70-test:95501e0784a7 from release 6.10) after its selftest (00:51:22Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 00:51:22Z, its verdict at 01:00:55Z: REHEARSAL PASS - every GATE line of both logs a PASS, 107 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 18, forward 31, seal 12, bulk 8, back 20, again 18 gates passed, 0 failed; the load lines m 15, s 99, w 63, b 126 and f 215, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 6.10 served with the same nine, its own (D1273); no model moves; the key of the stored files made on the copy by release 6.10's own installer, and read-only in the web and the worker of every pair that served; the stored files of every kind made under release 6.10, counted, sealed and counted again, the copy of the sealed site restored beside it and opened, and release 6.10 opened every one after the switch-back; what a made-up document's agents are asked, read in both images: the same bytes; PIP_LAYER_SECONDS cda5653b3bc9: 18 cached; IMAGE_BUILD_TIME cda5653b3bc9: docker build 0.7 s; ACT_MINUTES 2 (88 s, measured on the test copy: image 0.7 s - r1's build -, PIP_LAYER_SECONDS 18 s added (r1's pip layer: 18 cached); the teardown at 01:00:57Z (the images cpt-r70-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 6a0bdf2d14457682 and harness/logs/rh.log sha256 d700714d3e471035
- PAID_CHECKS_RESULT: none is needed and none was made: no request of coding moves, and none of Dictation (PAID-CHECKS.md).
- MODEL_ACCESS_RESULT: both models answered the INSTALLED key in release 6.10's act: claude-opus-5-6 and claude-haiku-5-5, each by the app's own free token count in a throwaway container of release 6.10's image, and beside them a whole made-up request of late 2026 (11,354 tokens), all three COUNTED by 2026-12-27T17:10:41Z (/home/claude/cpt-r610-act-20261227/release/act/model-access-20261227T171030Z.txt, sha256 2a83979f445e13f1). No key was copied or rotated since: no receipt of a secrets phase is later than those counts (the names of the install receipts, read at this fill), and this act runs none. What that does not say is that the account still may at the hour of this act: so a free count naming each of the two is made inside the act, after image and converter and before app, in a container of the revision's image (no person's document, nothing generated, nothing billed), and no more than those two, for no request to a model moves in this release; an unanswered count is made again; refused, or never answered, app does not run. The owner was told of it (OWNER_TOLD). For the revision cda5653b3bc9 (what is known at the commit of the live key's account and the two models. **The act has its own
  condition beside it, before app: one free token count naming claude-opus-5-6 and one naming claude-haiku-5-5, each made with the installed
  key and answered** (RUNBOOK-r70.md item 11.3). Release 6.10's act made these two as well, and both were answered (2026-12-27, 17:10:41Z).
  Either one refused or not made, app does not run)
- HELD_CHECK_RESULT: held_check_r70.sh 95501e0784a73e58fdcc053bca7fc31a0eb6ad98 cda5653b3bc947fe679d36ff99b57f85b4aefd66, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-r70-read-20261227, as lead/after_merge.sh reads gives it; held_check_r70.sh afb447600bfcc19a; its output /home/claude/cpt-r70-act-20261227/release/act/held-check-cda5653b3bc9-20261228T005106Z.txt, sha256 428caefee3a5efa4, 79 lines, its stderr empty), its last line `possibly held: 5`: first-parent merges #1656 #1654 #1653 #1652; 27 runtime files (26 under cpt-studio/, the others: scripts/ci/verify-cpt-studio.sh: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 93 files; 74 declarations and reports naming a runtime file of the range - 12 report(s) (not held by kind) and 57 declarations, each with every named revision an ancestor of the running revision, and 5 READ IT lines, each judged by name and NOT HELD: docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done); docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261222-cpt-studio-db-no-swap-one-byte.md (the database's no-swap limit in the form that lasts, done). Of this range they name cpt-studio/ops/install.py alone. The one declaration merged since is release 6.10's own, whose act ran to its end (verify exit 0 at 2026-12-27T17:24:43Z). This range moves no file of deploy/. Of the installer it moves what it asks of the key of the stored files before it starts or stops a pair, and two counts of Dictation, 214 lines, and none of those lines names a swap limit, a container's memory or nginx: it overtakes none of the 5
- MAIN_DIFF (reading 1): main_diff_r70.sh /opt/meddoc-pro/.worktrees/cpt-r70-read-20261227 cda5653b3bc947fe679d36ff99b57f85b4aefd66 origin/main --fetch at 2026-12-28T01:30:17Z: fetch rc 0, origin/main cda5653b3bc947fe679d36ff99b57f85b4aefd66, the line after `diff rc` 0 (console /home/claude/cpt-r70-act-20261227/release/act/main-diff-r70-20261228T013017Z.console, sha256 6f68132121741aab)
- OWNER_TOLD: 2026-12-28T01:06:56Z (line 37447 of the record of the session 87370c08-bc9b-4fc8-b4cf-da1b0b00c6a9, the last message of its turn, 4659 characters, sha256 201ffde81cd2d2e9ddbf6c28aefc1b3ab9d7232bf818feda9244f619e863e1bd, its text kept at /home/claude/cpt-r70-act-20261227/lead/told/told-1.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 37447 of the record of the session 87370c08-bc9b-4fc8-b4cf-da1b0b00c6a9, 2026-12-28T01:06:56Z) in the 2 record(s) that lead/window/session names, read at this fill (the reader positive-controlled: it reads the owner's 3 sentences of OWNER_CONTROL in the session that holds them)

## Baseline (read-only, `2026-12-28T01:30:13Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r70.sh are binding)

baseline_r70.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r70.sh, baseline_diff_r70.sh and post_check_r70.sh
hold the declared baseline file to this block byte for byte). Its chain, release 6.10's baseline_r610.sh at its pin and the chain under it, and
baseline_r70.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max 0 and memory.max 536870912, exit 0), and its
db_hostconfig row holds the database's numbers as they have stood since 2026-12-22 (memory 536870912, memory_swap 536870913), which
pre_app_r70.sh requires. Its own rows (`r70_`) say what is stored, by kind, how much of it is sealed - nothing -, and what each row records
of its file; no file is opened for them:

    read_at 2026-12-28T01:30:13Z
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
    login_attempts 283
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
    last_audit coding.round_done 2026-12-22T17:06:13Z 462240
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
    r1_table studio_accessrecord 1334
    r1_table studio_accessrecordrepeat 105
    r1_table studio_securityevent 58478
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 12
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
    table_rows studio_accessrecord 1334
    table_bytes studio_encounter 311296
    table_bytes studio_providerrun 20054016
    table_bytes studio_codinground 2318336
    table_bytes studio_accessrecord 1646592
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-27T19:20:16Z
    last_maintenance_weekly 2026-12-23T19:06:11Z
    web_db_connections 4
    web_db_connection_ages 327,175,145,84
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
    r42_security_events dictation.sweep 58381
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
    r70_reports_sealed studio_exportartifact 0
    r70_reports_sealed studio_reportartifact 0
    r70_report_bytes studio_exportartifact 943640
    r70_report_bytes studio_reportartifact 2005336
    r70_reports_changed studio_exportartifact 0
    r70_reports_changed studio_reportartifact 0
    r70_recorded original 74ff66626e121231b08432c44d36a578
    r70_recorded converted d41d8cd98f00b204e9800998ecf8427e
    r70_recorded studio_exportartifact 998c2aa2ab9585a260094e64b95d67c5
    r70_recorded studio_reportartifact 6a2ba9facbb4ed27dc41ea92affb4cdf
    r70_recorded segment d41d8cd98f00b204e9800998ecf8427e
    r70_recorded recording d41d8cd98f00b204e9800998ecf8427e
    r70_recorded note d41d8cd98f00b204e9800998ecf8427e
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-27T07:45:47.791724219Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r70.sh holds it before app and post_check_r70.sh
after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- originals-1: one security event, `maintenance.originals_verified`; no other row and no file.
- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:cda5653b3bc9; converter replaces release
  6.10's converter with the revision's image, its two numbers release 6.10's (1610612736 and 1610612737 bytes).
- seal-before and files-key: no row and no file; each leaves its receipt in /home/claude/cpt-studio-install-20261023 (manage-<stamp>.json;
  files-key-<stamp>.json, whose `ok` is false, as announced).
- app: no migration, so no row by the migrate; the stored states recomputed, none changed; no export made. The containers web and worker
  replaced 9150 -> 9151, each given the nine names of "Coding models at install:" beside release 6.10's seven feature settings, and in either
  environment one value moved, CPT_STUDIO_RELEASE_SHA, the image's own, which names the revision, and no name is added or taken out:
  CPT_STUDIO_FILES_KEK_FILE=/run/cpt-studio/files-kek.env and the one file it names, /etc/cpt-studio/files-kek.env, bound there read-only,
  are in these two containers and in no other, as in release 6.10's pair. Every limit of either container is release 6.10's - the web
  1073741824 and 1073741825, the worker 2684354560 and 2684354561, memory.swap.max 0 in each one's own cgroup; quillmd-cpt's upstream to
  9151 (STAGE_9151); release 6.10's image kept. From its switch on a file that comes in is stored sealed; under the stay-off none comes.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads, the ones of `/signed/` and of the list of
  addenda among them - all of the automated practice's own, and written after the post-check, so never in its comparison.
- originals-2 and originals-3: one security event each, as originals-1. seal-count and seal-again: no row and no file, a receipt each.
- **seal-write**: the rows of the second table below and no other but the ones set aside. One row of `studio_filekey` for each practice with a
  stored file or a report, and one of `dictation_recordingkey` for each dictation with a sound; the column `content` of both tables of reports,
  every row 37 bytes longer; in the files volume every file that a row names, under its old name in its old folder, 0600 and 10150:10150, 37
  bytes longer, and a recording and each of its pieces 33. What a row records of its file - name, size, sha256 - does not move, and no other
  file of the volume does. One security event a run, `storage.files_sealed`, with its numbers and who ran it. Both tables of reports are
  vacuumed at its end.
- The copy: no row and no file of what serves; one new folder of root's.

**Database deltas against the reading app ran on:**

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r70.py's list, which pre_app_r70.sh, baseline_diff_r70.sh and
post_check_r70.sh all carry - are not compared by number. Release 7.0 declares no row at the install (it adds no migration, imports no
reference data and provisions nothing), so none stands in this first table. post_check_r70.sh alone sets aside r4_table
studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which the worker's dictation loop moves by one
each 30 s: before app it may only grow, and after app every sweep since the Baseline reading is judged by its content (thirteen counts, the
standing ones one set throughout and every other 0). Release 4.3's r43_bulk_rate may only fall (the daily maintenance removes the windows
older than a day). Every other row of the reading is unchanged: release 6.6's four columns (r66_column), the two migration counts (33 and
12), the clinical counts - encounters, documents, rounds, runs, answers, decisions, exports, dictations -, the members and accounts (a
password changed in the window is a finding), the reference sources, their windows (r69_source) and their facts, and every workspace's
Dictation switch row and category, workspace by workspace. A dictation begun, spoken into, signed or discarded in the window moves rows of
this kind, as an upload does, and one discarded while a send of it is out leaves the row that stands in for it: it is named and it stops the
act, before app and after it, and is never set aside.

**Database deltas of the sealing against the Baseline:**

    r1_table studio_filekey 0 7
    r70_reports_sealed studio_exportartifact 0 22
    r70_reports_sealed studio_reportartifact 0 209
    r70_report_bytes studio_exportartifact 943640 944454
    r70_report_bytes studio_reportartifact 2005336 2013069

The rows the sealing moves are these and no other, each worked out from the Baseline block alone (`seal_check_r70.py fill`): the practices
that get a key, the dictations that get one, the reports that are sealed and their weight, 37 bytes more for each. A row that would not move
is not written here (a site with no dictation has no line for its keys). seal_check_r70.py holds this table to the Baseline at every phase;
decl_precheck_r70.sh does before the commit; and sealed_check_r70.sh holds the last reading to it, each declared row in both directions, and
beside it counts the events since the Baseline: `maintenance.originals_verified` three (four where the site's own weekly check falls in
between), `storage.files_sealed` one for each run of seal-write (one that was refused or killed outright leaves none), and none that neither
the act nor the site by itself writes. If somebody stores a file between the switch and the end, it is sealed as it comes and is none of
these: each step stops until the lead's decision says how many there were, and the last reading then names the rows that it moved, which the
lead judges. A plain file more than the Baseline's, or one fewer, no decision goes past: this act then seals nothing more, the release
stays, and what is plain stays so until a later package (RUNBOOK-r70.md, "When the sealing is closed before seal-write").

## After the install: the live check (ordinary use, not a phase)

After post_check_r70.sh ends `post-check exit 0`, or has come to its end otherwise and the lead's written judgment names its log
(`--judged`): `live_check_r70.py --mode live` (GET, HEAD for the hashed static files, the GI agent's own sign-in and sign-out, and release
6.5's address asked for a document that is nobody's, with one POST to Retry's address beside it, signed out, to be refused alike): release 1
to 6.10's standing rows - both hosts' /health/ with the revision's digest, the sign-in, its cookies and the AMA line, /api/session's keys,
the console closed to a member, billing's 404s, an ended session refused, the admin host's, Dictation's routes as unknown to the agent and
signed out, the bulk upload's; release 4.6's plain page words, its upload name rule and the shell's accept list; release 4.7's quote check
words; release 4.8's anesthesia words; and release 5.1's, the sentence beside a mark that the second reading placed -, every word cut from
the revision's own app.js, never retyped.

What release 7.0 moves of it: the release's own name in /health/, and nothing else. /api/session with the revision's
client header (customer-2026-12-30, release 6.10's too) 200, so a page of release 6.10 left open goes on, and release
6.5's (customer-2026-12-29) 409 client_outdated. No file of a practice's page moves: the revision's hashed app.js, dictation.js,
dictation.css, ops_session.js, styles.css, billing.js, bulk.js, bulk.css, dictation-worklet.js and signed.js are each 200 and immutable, by
release 6.10's own names (app.js 2ccbcaa4e962, styles.css 7bbf2fa8e540, billing.js 604f4adbf26f, dictation.js b1cf852e6037, dictation-worklet.js 6ed3cd391013, dictation.css 4e5527e03d30, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f, ops.css 80cfdf3b5c82, ops_session.js 2f24ab14da40, signed.js 488ca5deb6d7 - ops.css alone moved, the operator's, which no page of a practice loads; each other one release 6.10's own; each the md5 (first 12) of the revision's blob, recomputed at this fill). No address is new. Release 6.6's, `GET /api/dictations/<id>/words`, asked for with an id that
is nobody's, is unknown (404) to the agent and signed out, as Dictation's others are. Release 6.5's, `POST /api/encounters/<id>/addenda`, is
asked for a document that is nobody's, so nothing is coded: a GET is answered 405, signed out and as the agent; a POST signed out is
refused, 403, and the agent's is answered 404. Release 6.5's row of `/api/encounters?list=addenda` stands: as the agent 200 with its rows,
no cursor, the number of all, of which only the number is printed, and how many days it looks back, seven or more; and signed out as every
list is. So do release 6.3's rows of its two addresses - the practice's details, and the text of a signed document at an address that names
none -, release 6.2's of the passkeys' four addresses, and release 6.1's five of `/signed/`: signed out, `/signed/` leads to the sign-in and
back; as the agent, an active member who may not dictate, it is 200 with its heading, and with its documents or the words of an empty list,
of which only the number is printed; the main page links to it exactly where it lists one; it names the revision's dictation.css and
ops_session.js, and signed.js too; and that ops_session.js, by its hashed name, is 200 and immutable.

The live check after the post-check opens no document and sends nothing new to a provider: the GI agent sends no POST but its own sign-in
and sign-out and the one to release 6.5's address, which names a document that is nobody's. It presses no Discard. It does not see a coding
model, one of Dictation's agents, a library or a limit, nor a visit, an addendum, a letterhead, a legal hold, a recording's key, a passkey
or the key of the stored files: pre_app_r70.sh and the post-check read those, in the image, in app's receipt, in the containers and in the
database. No live walk is planned: what this release changes shows on no page of a practice while all is well, and the operator's front
page, where the new card stands, is opened by no step of the act or of the rehearsal, for no script signs in as an operator (the server's
own tests hold the card, tests/test_tables_watch.py); what stands for it is every stored file read whole by the steps of the sealing, the
rehearsal with made-up files of every kind, what is asked compared in both releases' images, and the server's own tests. No account the lead
can sign in with on live may dictate (release 4.4's act report; D689), and a real doctor's visit is never one to test with (AGENTS.md:
production verification - never a real doctor's visit). The post-check log it takes is the newest post-check-r70-<stamp>.log in act/
(release 4.6's review, R3: a later-stamped one refuses it before any request).

**After the sealing it runs once more** (`--after-sealing`, step 16): the same rows, and beside them one original and one report of a
document that the live check's own automated account had uploaded itself, downloaded through the page's own addresses from their sealed
files and held to the sha256 that their rows record. If that account has no such document, the row says NOT DONE, and the act report says
so. It opens no document of anybody else.

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r70-act-20261227/release/live_check_r70.py --tree <act>/cpt-studio --revision
cda5653b3bc947fe679d36ff99b57f85b4aefd66 --mode live --agent-credentials <the GI agent's flat file> --post-check-log <the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r70.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 6.10 printed them; any 5xx of the new web
in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones and the ones of the sealing's table; what a row records of its stored file (name,
size, sha256); in the files volume, every file that no row names, the public files under reference/ among them; every account's password
hash, membership and workspace; every migration; every table of Dictation, and its rows but by a doctor's use; every workspace's switch row;
every reference source and its facts; what an agent is asked, of coding and of Dictation; the stored codes, statuses, quotes, citations,
page checks, reports and exports (no export made, no stored PDF made again, by the install or by the sealing); the seven feature settings;
the nine coding models; the coding figures; every file of a practice's page; the speech key's copy and the coder's copy (unrotated; read
only by the application's own loaders: app's two checks of their form, the worker, and the free token counts before app); every variable of
the web's and the worker's environment but CPT_STUDIO_RELEASE_SHA, the image's own, with no name added and none taken out; the files either
is given; every limit of the web, the worker and the converter; nginx's quillmd vhost and every co-tenant; the database container, its two
numbers and its limit among them; every file of /etc/cpt-studio/, the key of the stored files with its name, its owner and its mode among
them; release 6.10's image (kept: the switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py), and of each step of the sealing its verdict; BASELINE PASS before originals-1 and
before image (at most 900 s old each); originals-1 the Baseline's originals and converted PDFs, each whole; seal-before the Baseline's six
numbers, nothing sealed; files-key the declared fingerprint; the free token counts of claude-opus-5-6 and claude-haiku-5-5 with the
installed key answered, and PRE-APP PASS, before app (no migration pending; WHAT IS ASKED the same bytes in both images, as after app below;
no dictation under way; the image's own library, agents and two package versions; the database's numbers 536870912 and 536870913 with
memory.swap.max 0; release 6.10's pair on 9150 with 8 documents at once, its worker the declared memory before, and each of the two with the
key of the stored files, no job queued or running, release 4.6's and 4.8's rows as their use left them, release 6.6's four columns as its
app left them); verify ok; post-check exit 0 (no row moved but the set-aside ones, and no practice with a file key yet; WHAT IS ASKED, made
of a made-up note in the installed image and in release 6.10's with no network, no provider and nothing written: the same bytes, as before
app; THE FOUR FIGURES OF A VISIT in the web and in the worker themselves, 12 dollars, 3,600 seconds, 4 worked on at once and 300 pieces in
ten minutes, none of them given to a container; THE KEY OF THE STORED FILES in app's receipt, and in the web and the worker, each with that
one file read-only and the setting that names it, in neither the converter nor the database; THE NINE CODING MODELS as declared in app's
receipt and in both containers, none missing, none more; the seven feature settings in the receipt and both containers and neither check's
effort; the coding figures 8 and 25; pypdf 7.4.2 and sqlparse 0.6.1 in the web and in the worker themselves; the web's, the worker's and the
converter's two numbers one byte apart, memory.swap.max 0 in each one's cgroup and MemorySwapMax=1 in each one's systemd unit, which a
daemon-reload of the host puts back; every workspace's switch row as before; release 6.10's pair replaced 9150 -> 9151); live check exit 0;
then originals-2, seal-count, seal-write, seal-again and originals-3, each PASS; the copy read back whole (COPY PASS); the live check once
more, exit 0; sealed_check_r70.sh SEALED PASS; the access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 6.10's pair serves throughout; the new converter speaks the converter's protocol - release 6.10's worker
  takes any CPT Studio converter that runs: install.py converter_problem with no revision). originals-1's one security event stays.
- **From the switch on, what comes in is stored sealed, and nothing brings a sealed file back to plain: there is no command for it.** The first
  sealed file rules out every release before 6.2, for good. It does not rule out release 6.10, which has the code that opens it and is given the
  key.
- From seal-write on that holds for everything that is stored. Two things are then needed to open any of it: the site's key, and the practices'
  own keys in the database (`studio_filekey`, and `dictation_recordingkey` for a recording). A database from before seal-write has none of those
  rows: hence the copy right after it, and hence no way back by an older copy of the database.
- A seal-write that was stopped, killed or ran out of time (`did not finish within`) has lost nothing: what it sealed is sealed, the rest is
  plain, both open, and it is run again after a new count.
- From app on: `act_r70.sh switch-back` to release 6.10's kept pair, its web on 127.0.0.1:9150 (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`); quillmd-cpt back to STAGE_9150. Before it the lead
  asks the members to stay off - all ten practices have Dictation -, takes the read of switchback_read_r70.sh and records the decision on it.
  act_r70.sh refuses it where the decision does not name the newest read, and where that read is more than 900 s old or failed halfway.
  Nothing of the database is undone (no migration), and what is sealed stays sealed (limit 5). Release 6.10's pair is given the key of the
  stored files, as it has it now. Its limits, the ones a person would meet told to the owner before the commit:
  1. release 6.10's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's earlier pair neither
     Dictation mode: no speech engine, no note writer) - Dictation Studio shows, and nothing is transcribed, written, checked or corrected until
     a forward install: whatever asks for it ends as not available, with nothing sent; it codes 8 documents at once and runs its worker under
     2560m, as before;
  2. WHAT REFUSES IT. (a) An unknown coding run touched since app, until the owner reconciles it on admin.quillmd.com; an unknown read of the
     specialty check or of the quote check does not. (b) The key of the stored files, before anything is stopped: where its file no longer
     stands as it was made (a regular file, 10150:10150 0400), and, once something is sealed, where the file is gone or opens none of the
     practices' keys. The containers that would be stopped may then hold the last copy of the key, so nobody stops or restarts them by hand
     either (RUNBOOK-r70.md item 12). How many practices have a key is written into act_r70.sh's log and refuses nothing. A practice under a
     legal hold refuses it no more, because release 6.10 reads the holds; nor does a batch waiting for its date, because release 6.10 runs
     the date stage;
  3. NO MODEL MOVES BACK, because none moved. The switch-back gives release 6.10's web and worker the line "Coding models before" above, release
     6.10's own nine read from its own installer in git - refused before anything starts if they cannot be read -, and its receipt records them
     (`coding_models`). So it is no way back from claude-opus-5-6, which both releases ask for the same sends;
  4. every document queued for coding, or still in its specialty check, stops: the switch-back's close ends its round, and it goes on only
     by a person's Resume, or by Retry where a reading of it had failed. One whose coding reads have begun is finished first - the
     switch-back waits for the worker, up to 60 minutes - and keeps its codes; on a scan its quotes are then not read again, so the ready
     codes that rest on them wait for a person. A document of a bulk upload still waiting for its date of service is not stopped: release
     6.10's worker reads the date and codes it by itself. What a resumed round has paid for is kept: the specialty check's reads, a second
     reading of its quotes, and a first reading, whose second goes to the model that made the first (R49-4);
  5. **RELEASE 6.10 OPENS WHAT IS SEALED AND SEALS NOTHING ITSELF.** With the key that its pair is given it opens, converts, codes, downloads,
     exports and deletes a sealed file as it does a plain one. What comes in while it serves it stores plain: an upload and its converted
     PDF, a report, a signed file, a recording, and the later pieces of a visit that is being recorded at the switch, which is written down
     whole all the same. Once a release that seals is back, by a package and a declaration of its own, the sealing's steps run again there.
     Where the key could not be read there, a download would say "The stored document could not be read back unchanged.", as of a broken
     file, and in the page the document's frame would stay empty. It was tried with the images of releases 6.7 and 6.8 themselves on a
     made-up site with a made-up key, and with release 6.10's own code; with its image the rehearsal tries it (REHEARSAL_RESULT);
  6. NOTHING OF DICTATION AND NOTHING STORED OF CODING READS OTHERWISE. A dictation and a visit made by release 7.0 open under release 6.10, a
     Discard is taken there at any moment and needs no key, and passkeys, an addendum, the letterhead and a note coded again with its
     addendum are the same there. Every code, quote, reading, box, page check, report and decision is release 6.10's to read as it is here,
     whatever the document's date, it is told the same two sheets and the same entries of CMS's, and it looks for a paid answer by the same
     words; no anesthesia practice closed. A practice's pages are the same files, and an open page goes on: one client build; the operator's
     front page has no card of the files that run out there. A step of Dictation whose send is out is finished by release 7.0's worker
     before it stops, of a visit all the parts of its recording, up to 60 minutes; one still in line is ended by release 6.10's with nothing
     sent: a dictation or a visit in line for its words fails with its recording kept, and what was not done can be asked for again after a
     forward install. One whose check was in line stands in review marked "Not checked against your words", and Sign stays off until its
     doctor presses "I compared it myself" (a visit's page says "the conversation" for "your words"). So the switch-back is made, where it
     can wait, while nobody is recording. switchback_read_r70.sh lists the runs and rounds of limits 2 and 4, the dictations in line, the
     rows that stand in for discarded ones and the practices with a key, by id before the decision; it counts the passkeys and the
     signatures that name one.
- The no-swap limit stays through a switch-back: this release's installer makes it, as release 6.10's own does, so release 6.10's web and worker
  are started with the one byte too, and the database keeps its number. The switch-back itself reads no number and no cgroup of the database, so
  a reset of that limit does not hold it up: the limit is restored afterwards.
- An app that did not end exit 0, or whose log has no exit line: its receipt first, then ops/INSTALL.md's Recovery notes for the state it names
  - a new pair that already serves is kept and app run again; that second app replaces release 7.0's own pair and moves the web 9151 -> 9150
  (STAGE_9150), so the post-check's ingress line and app's two lines about the pair and the ports are UNEXPECTED for that reason alone and
  are judged by the lead beside the first app's receipt, in words by which the live check then runs, and a switch-back then puts release
  6.10 on 9151; rollback-app, by hand through the door, only for the layouts named there, the database judged row by row first
  (RUNBOOK-r70.md item 12). After such an app nothing is sealed under this package, because every step of the sealing asks for its exit 0:
  the release stays, and what is plain stays so until a later one (RUNBOOK-r70.md, "When the sealing is closed before seal-write").

## Known limits

This release's own first.

- **If the key is lost, everything that is sealed is lost, for good.** With its file gone from this server, no copy in the owner's hands and no
  web or worker left that was started with it, no sealed original, converted PDF, report, recording or signed file opens again: not from the
  database, not from a backup, not by anybody. No install and no way back is possible then either. Is its file gone and no copy at hand, nobody
  stops, restarts or replaces the web or the worker, and nobody restarts the server: both still hold the key, and the owner takes it back from
  them by hand (ops/INSTALL.md, "The key of the stored files").
- **What sealing does not reach.** The database's other rows stay as they were: text that was typed or pasted, the text of a signed note, what
  was said in a dictation or on a visit, written out, the codes and the agents' answers. The old plain bytes of what is sealed here stay in the
  disk's freed blocks, and a report's in the database's freed pages and its log, until something is written over them, and in every copy made
  before: among them ten whole, unencrypted copies of the live database, of 2026-11-20 to 2026-11-24 (nine `pre-app-*.dump` in
  /home/claude/cpt-studio-install-20261023, one in /home/claude/cpt-r1-20261124/lead/rehearsal/live), kept until the owner's word (D425), and
  nineteen docker volumes of earlier test sites (`cptg-files-*`, made 2026-11-10 to 2026-12-02), which no session removes. The bytes of a
  deleted recording's key stay in the same places.
- **The copy that this act takes lies on this same server.** It helps against a mistake, not against the loss of the server. No copy outside it
  exists, and none is made on a schedule; none is made before the sealing either. A key that is made later is not in it: a practice's with its
  first file, a recording's with its first piece. What a practice deletes later lies in it as long as it does, so it does not stay for good:
  RUNBOOK-r70.md item 14 says when it goes, and what a restore from it asks for.
- **The site's key cannot be changed**, and nothing can tell a wrong key at a site's very first file, because no practice's key stands yet that
  it would have to open. That is why the act asks files-key for the fingerprint before the switch.
- **Where a practice's own key in the database is damaged or gone**, its sealed files open in no release and it can store nothing new, until its
  row is put back from a copy of the database (the manual has the command). seal-write names a practice whose key is damaged, seals the files of
  all others, and ends as failed. The installer tells the owner how many are damaged, or that the database holds none at all beside sealed
  files; one that is gone beside others is told by a count, which names its files, and by the worker's weekly check of the originals, in the
  security events alone.
- **A second key is still made in two states.** In the one the rows of the keys are gone and the files are not there either while the site
  serves; the manual's order of a restore rules that out. In the other a practice's row is gone while nothing of the practice lies sealed yet
  but the key of one of its recordings stands: that recording then takes no further piece, and what is stored of it is not lost.
- **While the key is away** an upload gets the server's own error page, and whoever opens a document in the page sees an empty frame: only a
  download says why. A round of coding whose key goes away between its two readings starts again, and its first reading is paid twice. A
  document of a bulk list whose key goes away in the second its date is read is told as unreadable.
- **A practice's first file waits** while all that the practice has stored is read: about 1 s beside 300 documents of 250 KB, under 2 s beside
  300 of 2 MB, and 1 s more for each hour of recorded visits; the web cuts off what takes two minutes. Once seal-write has run, every practice
  that has a file has its key.
- **A worker killed while it takes away the pieces of a recording it has joined** leaves a row that every count and every seal-write names as
  missing until that sound is deleted. Nothing is lost: the joined recording is whole, and the manual has the question that shows it.
- **`preflight` and `verify` judge no key.** Of the installer's own phases the first that refuses for want of it is app, before it stops
  anything; that is why this act asks files-key before it. And that a pair was started with the key is told by its mount alone, which app's
  receipt and the post-check read.
- **A vacuum that fails is not told by seal-write's exit.** sealed_check_r70.sh asks the database when both tables of reports were last
  vacuumed.
- **How much it was tried**: every test with the switch on, and the faults planted to see each rule caught, stand in the pull request's text,
  with the smaller limits that were accepted there; who read it to break it stands in REVIEWS_RESULT. Releases 6.7 and 6.8 were tried as the
  images themselves, on made-up sites. No real file of live was ever sealed before this act. What the web needs for four large files at once was
  measured outside a container.
- **Everything else that is known stands as release 6.10's declaration tells it**
  (docs/foundation/mutations/20261227-cpt-studio-release-6-10-install.md, Known limits), of the two sheets of changed codes and of CMS's
  entries, units and modifiers, which reach to 2027-03-31; and what that one leaves to the declarations of releases 6.9 and 6.8
  (docs/foundation/mutations/20261227-cpt-studio-release-6-9-install.md and 20261227-cpt-studio-release-6-8-install.md), of Dictation, of a
  recorded visit, of the pages, of passkeys and holds and of the limits of the containers: nothing of it moves here, and none of it is cured but
  the two small repairs above. What an install meets of it, and what bears on coding, comes here again.
- **An install, and any stop of the worker, waits for the visit whose recording is being written down**, up to 60 minutes.
- **Dictation is for made-up patients alone**, until the four items that dictation/owed.py still holds are done, the contracts with the two
  vendors are signed and what release 1b still owes is done (D400); a visit until its own list there, ten items, is done as well.
- **A document in line at the switch goes on under this release.** pre_app_r70.sh requires no job queued or running, so this is a document sent
  in the minutes between its reading and the switch, against the stay-off. What it has paid for is kept: no request of coding moved. **So does a
  dictation begun in those minutes**: its form, its steps and its states are the same in both releases, some of its pieces then lie plain and
  some sealed, and its open page goes on; a step that was under way when the old worker stopped is finished by that worker first.
- **The live key's access to the two models** is read once more before app: were the account refused claude-opus-5-6 or out of credit, coding
  would stop everywhere, and a switch-back would not help, because release 6.10 asks the same model. No script of the package makes the counts
  or would say they were not made.
- **Release 6.0's limits on how documents are coded still stand**; they are in its own declaration
  (docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md). Among them: every paid test was made on made-up documents, one run
  each, and no real doctor's document was tried; the bulk upload's date reads and the document search stay on claude-fable-5-2, because nobody
  has tested them on claude-opus-5-6; a damaged PDF can read otherwise than in release 5.1.
- **The switch-back** is read in both releases' code and rehearsed on a test copy. It was never made on the live host with this pair.

## What is not claimed

- That Dictation may be used for a real patient.
- That anything else than a stored file or a report is encrypted: what the database holds in words is not.
- That the plain bytes from before the sealing are gone from the disk; or that the copies of the key lie safe and can be read, which nobody but
  the owner can know.
- That the files are safe from whoever has this whole server or its disk: the key lies on it too, and the disk is not encrypted.
- That the data are safe against the loss of this server.
- That a Discard calls back what was already sent.
- That the agents hear, write or check every kind of the 510 well, or that a visit's note holds all that matters of the talk (Known limits).
- That CPT Studio's libraries have no fault: the dependency audit names none it knows of on the day of SUITE_RESULT's run, but the one set aside
  by name (Pillow's ImageMath, CVE-2026-137940: nothing here imports it, and no release fixes it yet).
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so.
- That a check of this act exercises a dictation, a Discard or a coding round on live.

## Stop conditions

The sealing's own: a step whose verdict is STOP goes no further until the lead has judged it (RUNBOOK-r70.md, "After a STOP of the
sealing"). A stored file that is missing, not the recorded one or not readable stops the act before app; later an original or a converted
PDF stops the sealing whatever is decided, and for any other file the rest is sealed only on the lead's written decision, which names it by
its id. A number of seal-count that differs from the Baseline's: nothing is sealed, and the release stays as it is. A fingerprint other than
the declared one, or a key that files-key made because none was there: app is not run, and the owner is asked. There, and wherever a step
says that there is no usable key or that the key opens none of the practices' keys, nobody stops, restarts or replaces the web or the
worker, which may hold the only key, and nobody restarts the server. Where seal-write ended otherwise than with PASS, or a step after it
stops, the copy is taken before anything else is looked into; and the stay-off stays until sealed_check_r70.sh has passed or the lead has
judged what it names.

The install's own: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act under this declaration (After a PRE-APP
STOP) - among them a migration pending; a request of the made-up note that is not the same in both images; a dictation under way, there or
at act_r70.sh's own look right before app, a send of one without an outcome, the image's library or one of its four agents other than
declared, its pypdf or sqlparse at another version, and the database's two numbers other than 536870912 and 536870913; a coding model
missing, extra or other than the declared line stops the act at its first preflight when the revision's installer holds it, and is an
UNEXPECTED line of the post-check when app's receipt or either container does; the free token counts of claude-opus-5-6 and claude-haiku-5-5
with the installed key, either one refused, or not made, stops the act before app; an UNEXPECTED line or any exit but 0 in the post-check or
the live check keeps the QUIET-HOLD and the stay-off until judged (a systemd unit without MemorySwapMax=1 is such a line, and by itself no
reason to switch back); a 5xx of the new web in its first hour but /health/ is STOP AND JUDGE; an objection of the owner's to a told item
stops the act before the next phase up to app (after app, the lead decides the switch-back before the live check); MAIN_DIFF 1 stops before
the commit or the merge; a baseline reading that baseline_r70.sh judges SWAP RESET (its exit 5) is restored under its own ruled act before
any number of it is used.

## The window

STAY_OFF_FROM Monday 28 December 2026, 01:30 UTC = Sunday 27 December 2026, 17:30 Pacific (PST), until the owner is told the install finished; WINDOW Monday 28 December 2026, 01:30 to Monday 28 December 2026, 03:30 UTC = Sunday 27 December 2026, 17:30 to Sunday 27 December 2026, 19:30 Pacific (PST) (the phases about 2 minutes on the test copy, about 16 on live by release
6.10's act, and the sealing with its copy 2 more there, to which the checks before and after it add about two; the site kept
online), placed away from MAINTENANCE_TIMES last_maintenance_daily 2026-12-27T19:20:16Z and last_maintenance_weekly 2026-12-23T19:06:11Z (baseline_r70.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r70-act-20261227/lead/before-told/baseline-r70-before-told-20261228T005115Z.exit -, its stderr empty, read_at 2026-12-28T00:51:16Z - 15 min 40 s BEFORE the told message (01:06:56Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r70-act-20261227/lead/before-told/baseline-r70-before-told-20261228T005115Z.txt, lines 341 and 342, sha256 edec801ee8c3ebeb, its swap limit held): a daily at the same time of day (19:20:16Z) falls outside the WINDOW (2026-12-28T01:30Z to 03:30Z); the weekly ran Wednesday 23 December 2026 19:06Z and falls next on Wednesday 30 December 2026 19:06Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at 2026-12-28T01:06:56Z (line 37447 of the record of the session 87370c08-bc9b-4fc8-b4cf-da1b0b00c6a9, the last message of its turn, 4659 characters, sha256 201ffde81cd2d2e9ddbf6c28aefc1b3ab9d7232bf818feda9244f619e863e1bd, its text kept at /home/claude/cpt-r70-act-20261227/lead/told/told-1.md); no changing phase up to app starts
after the window's end.
