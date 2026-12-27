# Prospective declaration: CPT Studio release 6.8 (4eea83461485 to fec561e6b300), small things put right that were found while releases 6.6 and 6.7 were read - blue/green over release 6.7 with the site kept online: the code alone, no migration, no act step more, no request of coding and none of Dictation moved, no coding model moved, no reference data, no new package, two static files moved and the client build as it was, no provisioning, no nginx change, billing off, Dictation left on in all ten practices

<!-- DRAFT. It becomes docs/foundation/mutations/20261227-cpt-studio-release-6-8-install.md, in the directory the ruled-act gate reads; the
lead commits it, never the package's preparation. Every upper-case name in double braces is a placeholder (PLACEHOLDERS.md says who fills it and
from what read); act_r68.sh refuses the committed declaration while one is left. The lines that end in one value between backquotes, the act
checkout in parentheses, the package paragraph, the stages, the Baseline block, the database container's line below it and the deltas heading,
with no row under it, are read by the scripts in exactly these forms (no approval line: billing is off; NO access line: release 6.8 runs no
access act). Written from release 6.7's draft and its committed declaration; tests/t_decl_r68.py and tests/t_docs_r68.py hold it to the scripts.
The package was derived at M0 (REPOINT-r68.md names it); repoint_r68.py moves it to the merge commit on main of its one pull request, from
which the revision's placeholders are filled. -->

Authority: the owner's order of 2026-12-24 to finish Dictation with agents and no old coded rules (D1304, quoted whole in release 6.0's
declaration); the ruling recorded for this release, docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md, DA-22 with its
addition of 2026-12-27, which the session decided because nobody loses anything by it; and D458 (no questions: decide, do, record; money,
keys and deletion of data stay the owner's: what a doctor discards is their own act, as before). No key is made, copied or rotated by this
act. Standing authority (AGENTS.md: build, prove, ship, record); the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 6.7's installed revision to the revision)

`4eea83461485e5487a26592362834c726244ac1f..fec561e6b3008a930caca934b24a58fda269cf81`: 41 files changed, 6425 insertions(+), 352 deletions(-) - 38 under cpt-studio/ (38 files changed, 5105 insertions(+), 352 deletions(-)) and 3 under docs/ (git diff --shortstat, read at this fill); 6 files of the application move: 2 of studio/: static/studio/app.js, views.py; and 4 of Dictation: audio_store.py, static/dictation/dictation.js, sweeps.py, views.py (what a Discard leaves goes whole and sooner; two answers of the server; and small things of the Dictation page and of the coding page); no migration, no table and no column; no setting, no address and no audit event; nothing of the installer, and the client build stays customer-2026-12-30; nothing under studio/fable/ or studio/reference/, none of jobs.py, specialty.py, quotecheck.py, pagecheck.py and dates.py of studio/ nor the worker's command; what Dictation's four agents are told, of a dictation, an addendum or a visit, word for word as it was, with the kinds, the models and the form of a note; no requirement or deploy file (the Dockerfile among them); first-parent merges, release 6.8's own one: #1644 (fec561e6b, fix/dictation-after-67-20261226: 22 files changed, 406 insertions(+), 112 deletions(-): "Dictation page and coding page: eleven small things found while releases 6.6 and 6.7 were read"); and #1643 (5dd73bbbb, docs alone: 1 file changed, 277 insertions(+): "Record CPT Studio release 6.7's install and its live check"), #1642 (bea25e0c9, tests and the accuracy test alone: 17 files changed, 4702 insertions(+), 240 deletions(-): "Dictation: the accuracy test learns whole visits"), #1641 (24fddf473, docs alone: 1 file changed, 1040 insertions(+): "Declare CPT Studio release 6.7's install (9235e9418ec5 to 4eea83461485): an unsigned visit or dictation discarded at any moment"); release_r68.json re-derived at the revision by repoint_r68.py - written from DELTAS-r68.md and `git diff --shortstat 4eea83461485... <rev>` at the revision (DIFF_STAT), its first-parent
merges since release 6.7 named (DIFF_MERGES: release 6.8's own one, #1644; release 6.7's declaration (#1641) and its act report (#1643),
documents alone; and the accuracy test's visits (#1642), tests and the harness under ops/ alone). Nothing outside cpt-studio/ is built or
installed by this act.

Why: what was found small while releases 6.6 and 6.7 were read for faults was left for the next release, so that neither waited for it. This is
that release. One thing of it touches what stays of a person's words: in a rare moment the sound of a discarded dictation stayed on this server
for up to an hour. Nothing that is owed before a real patient is settled by it (dictation/owed.py: five things, and ten more for a visit), so
Dictation stays for made-up patients.

What moves: (1) **What a Discard leaves goes whole, and as soon as it can** (dictation/audio_store.py, sweeps.py; DA-22). The files of the sound
are taken away one by one, and one that the worker took in the same moment, because it had just joined the pieces into one sound, no longer
stops the rest; in release 6.7 the joined sound then stayed for up to an hour. And the row that stands in for what was discarded, while a send
of it is out or a hold of its sends stands, goes at the first pass of the sweep after both have ended; where a hold stood at the press, release
6.7 kept it for 30 days at least, and with it the name and the note of the operator who released that hold. (2) **Two answers of the server**
(dictation/views.py, studio/views.py): the page of a signed dictation whose document an operator destroys in that moment says that there is
none, and no longer fails once; and whoever may not dictate, and signs in where a doctor's Dictation page was left, comes to the documents and
not to "Page not found". (3) **The Dictation page** (dictation.js): where a visit was paused with its last sound unsent and went on from another
device, a new sign-in in the first tab tells the time since the last sound that the server has as lost, with the three tones, and no longer as
the doctor's own pause; "Tried again just now: still the same." is said where the same document was tried again; and a list that cannot be read
while a visit is still being sent from the page is asked for again by itself also where something else answered for the server, such as a guest
network's own page. (4) **The coding page** (app.js): Undo, Stop, Resume, Retry and "Don't code it" belong to the document they were pressed on.
Until now the same act on a second document was not sent, without a word, while the first one's answer was out, and an Undo, an approval or a
rejection refused for the first said over the second that the page showed the latest; now it names its code there and says that nothing was
recorded. And a document opened again while its act is on its way no longer stays covered by "Loading the review…". Where the one read after a
recorded act fails, the button of an Undo, a Resume, a Retry, "Don't code it" or "Code again" is free again; Stop's waits for the page's next
read, because the server would record a second Stop. With them tests and documents, among them under ops/ a test of the live check's contract
(ops/test_verify_login.py; ops/verify_login.py itself does not move). The files are named in DELTAS-r68.md.

What does not move: everything that writes, asks or reads a request of coding (studio/fable/, studio/jobs.py, studio/specialty.py,
studio/quotecheck.py, studio/pagecheck.py, studio/dates.py and the worker's commands among it); every coding model; every migration, table,
setting, address and template; what Dictation's agents and the speech service are asked (`dictation-agents@4`), the two models, how hard each is
asked to think, the library of 510 kinds and the form of a note; the installer, byte for byte, so its seven feature settings, its documents at
once (8), its worker's memory (2560m) and the one byte of memory + swap of every container are as they were; requirements.txt, the Dockerfile
and every file of deploy/; the client build, customer-2026-12-30, so an open page goes on; the sealing of stored files, built and switched off,
and the key made for it; and how a dictation or a visit is recorded, written, checked, signed and handed to coding, what each may cost and last,
who may dictate, and made-up patients alone.

Revision to install: `fec561e6b3008a930caca934b24a58fda269cf81`, the merge commit on main of release 6.8's one pull request (#1644, fix/dictation-after-67-20261226,
at the final head 900d73c53699ebb14a5cd6d0de927f050336dfe3: REPOINT-r68.md). Release 6.7's installed revision,
the pair this act replaces: `4eea83461485e5487a26592362834c726244ac1f` (installed 2026-12-27, D1357: image cpt-studio:4eea83461485 =
sha256:99529d2b757f293f874d0b9528a18174733982a828d0d351e65f0a7154675a7f, its web on 127.0.0.1:9151 behind STAGE_9151 since its own app's
blue/green switch, 9150 -> 9151 at 00:44:57Z, app-20261227T005518710996Z.json; read before app by pre_app_r68.sh: the running web's and
worker's revision labels, the web on 127.0.0.1:9151; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration (/opt/meddoc-pro/.worktrees/cpt-r68-act-20261227),
every phase through /home/claude/cpt-r68-act-20261227/release/act_r68.sh, which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh
--declaration docs/foundation/mutations/20261227-cpt-studio-release-6-8-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision fec561e6b3008a930caca934b24a58fda269cf81 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with the door's ceiling
RULED_ACT_MAX_SECS=9000, fixed in act_r68.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r68.sh compares the first eight at every phase - a difference refuses a changing phase, and a
read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r68.sh its own four, a difference a bound stop):
act_r68.sh 9b66520b740a3cdc, pre_app_r68.sh be34c0162c953c6d, post_check_r68.sh 1f4d8ef712ab8840, baseline_r68.sh a0948bcaeafc0bdc,
baseline_compare_r68.py 13903c09ff091bd7, baseline_diff_r68.sh b45eae1e69ae0e27, live_check_r68.py 254095682ac0f9b3,
access_report_r68.sh 8597ee098891f32d, and the reads made around the act, held_check_r68.sh f074ad83288197b3, main_diff_r68.sh
bab15e8d89164432 and switchback_read_r68.sh e56df0b4d962eadf; release 6.7's baseline_r67.sh 87b5a3ed210b0bce, unchanged, run by
baseline_r68.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r68.sh and post_check_r68.sh read it from its first line to the blank line after it, each script
named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The agent's flat file the live check reads is made
by release 4.4's own script, run by its path and unchanged (RUNBOOK-r68.md item 6): it stands in no binding paragraph of release 6.8 and is
never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The installer's seven literals, release 6.7's: release_r68.json seven_settings. Neither check's effort is given, each the coder's: a container
or an installer that names CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 6.7.)

Coding models before: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
(NO MODEL MOVES: the two lines hold the same nine. The line at install is what the revision's installer writes (install.py CODING_MODELS) into
the web, the worker and every one-shot but the image phase's own checks of the image; the line before is what release 6.7's post-check read in
its web and its worker (2026-12-27, 00:55:55Z), and what a switch-back gives them again. Dictation's four agents are none of the nine: their two
models stand in the code (dictation/agents/steps.py AGENTS: claude-opus-5-6 writes, checks and corrects, claude-haiku-5-5 hears the kind), and
pre_app_r68.sh reads them in the image itself. A name missing, a name more or another model stops the act at its first preflight, where the
revision's installer holds it, and after app is an UNEXPECTED line of the post-check, which reads app's receipt and both containers.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 6.7's, unmoved: release_r68.json coding_figures. pre_app_r68.sh holds them in the running web and worker before app, post_check_r68.sh
in app's receipt and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354561`.
Worker memory at install: `memory=2684354560 memory_swap=2684354561`.
(2560m and, as memory + swap, one byte more, which leaves the worker no swap and stays through a daemon-reload of the host (R52-3).
pre_app_r68.sh holds the running worker to the first line, post_check_r68.sh the one app starts to the second, with the web's, the converter's
and the database's own two numbers, the cgroup's memory.swap.max 0 in each of the four and, in all but the database, MemorySwapMax=1 in the
systemd unit.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off; turning it on is class (d), the owner's, a package of its own. No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept since. No "Dictation access at install:" line - release 6.8 runs no access act; act_r68.sh and
post_check_r68.sh refuse such a line. All ten practices have Dictation switched on: five since release 4.2's act, the other five by acts of
their own on 2026-12-24 (DA-6), so all ten since 17:08:30Z that day. They keep it: every r46_access row of the Baseline reads `on`, and this act
writes none.)

The stages: STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` and STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` (the revision's HTTPS template rendered for each port by its installer's
own render - byte-identical to release 6.7's, 994705fe8e61... and 5939fd71656a..., deploy/ unchanged since release 6.7; quillmd-cpt holds
STAGE_9151 before app, written by release 6.7's own app at its S3, 2026-12-27 00:44:57Z; app's S3 writes STAGE_9150).

## The phases, in order (act_r68.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 6.7's on 9151).
2. `image` - the revision's image `cpt-studio:fec561e6b300`, built as the installer builds it, on baseline_diff_r68.sh's BASELINE PASS at
   most 900 s old. Its requirements are release 6.7's, so its requirements (pip) layer is a cache hit only if release 6.7's act-built layer
   survived, else it is built again from the same pins - pip install against PyPI, WITH the network. About 18 s for that
   layer: the rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said which). A download that fails ends this phase alone:
   nothing of live has changed, and the phase is run again once the network answers, after a new preflight and a new BASELINE PASS.
3. `converter` - the revision's converter (sealed, no network), replacing release 6.7's. After it the lead's free token counts of
   claude-opus-5-6 and claude-haiku-5-5 with the installed key (MODEL_ACCESS_RESULT's condition; no phase, nothing generated, nothing written).
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r68.sh, not a phase - PRE-APP PASS: NO migration pending; no dictation under way (r61_dictation: none being recorded - a piece of
   its sound less than ten minutes old -, no step of its agents queued or running, no send reserved, sending or without an outcome); in the
   image itself, asked once with no network, no database and no secret, Dictation's library - 51 groups (49 specialties, general documents,
   schedules), 510 kinds, release 1 - and its four agents on the two models above, and pypdf 7.4.2 and sqlparse 0.6.1; the database's limit as
   it has stood since 2026-12-22; the serving pair release 6.7's, its coding figures and its worker's memory the lines before, its web and its
   worker each with the key of the stored files; no job queued or running and no send in flight) then `app` - `--coding-mode live
   --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live --speech-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (nothing to apply), the blue/green switch 9151 -> 9150,
   the new pair given the nine coding models of the line above beside release 6.7's seven feature settings, its web and its worker each the key
   of the stored files, as release 6.7's have it, 8 documents at once and its worker the 2560m cap, the stored states recomputed (none expected
   to change). The last of its refusals, right before the door: act_r68.sh reads once more that no dictation is under way, because the pre-app
   reading may be 900 s old by then; where one is, or where it could not be read, nothing is started.
6. `verify` - read-only, holding app's availability gate. It judges no key of the stored files: app's receipt (`files_key` true) and the
   post-check's own reads of the containers do.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase, and no db phase. No phase before `app` changes
the web, the worker or the database. `converter` replaces the container that turns a Word file into a PDF; a conversion asked for in those few
seconds fails as busy and can be retried (ops/INSTALL.md).

## What the owner and members see after the install

**Next to nothing.** Each of these things shows in a rare moment alone: a visit whose last sound never arrived, a list that something else
answered for, an Undo or a Stop whose person has gone on to another document. They stand above ("What moves").

**An open page goes on.** The client build does not move. The new pages are there the next time one is opened or loaded; what the server does
otherwise holds for an open page at once.

**Nothing is coded again and no dictation changes.** No code, status or price of a document moves at the install, and no document is read again.
At release 6.7's after reading live held no dictation.

**Nobody sees anything of the key of the stored files.** No file is encrypted yet, and no page says so.

**Made-up patients only.** That does not change: the page asks for the doctor's word on it at each dictation and at each visit, and nothing but
the owner's two vendor contracts and the open lists in dictation/owed.py lifts it.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new to a provider (GET and HEAD, the GI agent's own
  sign-in and sign-out, and release 6.5's address asked for a document that is nobody's; signed out, Retry's address is asked for the same
  nobody's document beside it, and both refuse).
- After install, billing off: no request moves, so a coding review, a dictation and a visit cost what they did. A document's ceiling stays 25 US
  dollars, a dictation's 3 and a visit's 12.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -: r1's build time, its
  pip layer built or cached as it says (PIP_LAYER_SECONDS), plus the converter, the pre-app reads, app and verify). On live, release 6.7's
  phases took 12 min 47 s from the image's start to verify's end, ten of them app's wait for the old web's connections, which ran to its bound
  of 600 s (D1357).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 2453 of 2453 passed; summary sha256 6b80cf52f9c39657` - the whole runner at the revision: tests/run_tests.sh fec561e6b3008a930caca934b24a58fda269cf81 /opt/meddoc-pro/.worktrees/cpt-r68-read-20261227, after the repoint's --apply (REPOINT-RECORD-20261227T032230Z.md) and derive/sha_list_r68.py; and the whole mutation batch at the revision, tests/run_mutants.sh in 4 parts at once (--only, every id in exactly one part, the test database's part beside run_tests.sh, the two kept apart by the package's own lock around that database): 513 of 513 breakages caught by their own check, each restored sha256-equal, their 73 unbroken controls passed, every file of the package unchanged by each part (lead/proof/prove.py, sha256 6c5d843089d72a2a; /home/claude/cpt-r68-act-20261227/lead/proof/fec561e6b300/result.json, sha256 2e4af82eea9e7a27; /home/claude/cpt-r68-act-20261227/lead/proof/fec561e6b300/console.log, sha256 fd07ce8f898fdd7a). For fec561e6b300
- CANDIDATE_TREE: main_diff_r68.sh with the revision fec561e6b300 against itself: the line after `diff rc` 0 (console /home/claude/cpt-r68-act-20261227/release/act/main-diff-r68-20261227T032243Z.console, sha256 bd5fb9f9534b44b1) - an identity by design: the candidate (act_r68.sh's, release_r68.json's and derive_r68.py's) is since repoint_r68.py's move (REPOINT-RECORD-20261227T032230Z.md) the revision itself, whose tree 4e16fac2bbf83857ea8b8ca66e07ec62a1c6e663 is the pull request's final head's, 900d73c53699ebb14a5cd6d0de927f050336dfe3; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r68.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the whole suite as CI runs it, on the revision itself: main's own cpt-studio run 52050014800 checked out fec561e6b3008a930caca934b24a58fda269cf81 (tree 4e16fac2bbf83857ea8b8ca66e07ec62a1c6e663), success: the Django suite in 6 parts at the same time, its 6059 tests in 255 modules each in exactly one - Ran 6018, OK (skipped=31); identity - Ran 30, OK; the release 3 list - Ran 440, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1618, OK (skipped=29); verification - Ran 62, OK; ops/test_walk.cjs 126 passed of 140, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r68-act-20261227/lead/ci/cpt-studio-fec561e6b3008a930caca934b24a58fda269cf81.log, sha256 fc1cd013bc6d89bb). CI skips every browser test (BROWSER_GATE).
- BROWSER_GATE: run, not carried: here, on the clean head e8338315030d, 2026-12-27T02:45:59Z to 2026-12-27T03:19:23Z: the 16 Chromium modules with Playwright, 48 pieces, each its own process and database, 6 at a time: 128 tests, all OK, none skipped (test_lists 77, test_session_news 5, test_dictation_walk 1, test_dictation_page_browser 14, test_ax_browser 1, test_bulk_layout_browser 1, test_d820_browser 1, test_empty_box_browser 1, test_hold_browser 1, test_redraw_browser 1, test_room_browser 1, test_stall_browser 1, test_place_browser 1, test_dictation_passkeys_browser 1, test_dictation_addendum_browser 1, test_dictation_visit_walk 20; /home/claude/cpt-r52-20261222/logs/n3-browser/RESULT.txt, sha256 daab1f8aadd96968); ops/test_walk.cjs with Playwright 183 of 183, none skipped, and the page tests 1395 of 1395 in five files (/home/claude/cpt-r52-20261222/logs/n3-browser/js-test_walk.log, sha256 a964a9acf9c62c95; js-app.test.log, sha256 c2d1606788b8763a; js-billing.test.log, sha256 1d70602f2b03ef87; js-bulk.test.log, sha256 6fda84b5bb08717c; js-dictation.test.log, sha256 cfb7f37c80ab0df6; js-main_parity.test.log, sha256 27b14d61a0ceff0d). All 48 passed at the first time. After its pieces the same run passed 18 of 18 of ops/test_viewer_speed.cjs, which CI does not run (/home/claude/cpt-r52-20261222/logs/n3-browser/js-test_viewer_speed.log, sha256 cc4985204e4eae9b). Since that head the revision moves under cpt-studio/ ops/test_verify_login.py: none is a file these tests read. Of the same tests, in the two other engines of Playwright, on e8338315030d, the microphone one that the test makes: firefox: test_dictation_walk 1 (/home/claude/cpt-dict-visit-20261226/logs/engines/n3/firefox-tests.test_dictation_walk.log, sha256 6df074e4ba13a5db), test_dictation_addendum_browser 1 (/home/claude/cpt-dict-visit-20261226/logs/engines/n3/firefox-tests.test_dictation_addendum_browser.log, sha256 e2d930b7a433f963), test_dictation_visit_walk 20 (/home/claude/cpt-dict-visit-20261226/logs/engines/n3/firefox-tests.test_dictation_visit_walk.log, sha256 b558cf625763e59d); webkit: test_dictation_walk 1 (/home/claude/cpt-dict-visit-20261226/logs/engines/n3/webkit-tests.test_dictation_walk.log, sha256 069e4b67a46a5a88), test_dictation_addendum_browser 1 (/home/claude/cpt-dict-visit-20261226/logs/engines/n3/webkit-tests.test_dictation_addendum_browser.log, sha256 d3d1f0c6208f301e), test_dictation_page_browser 14 (/home/claude/cpt-dict-visit-20261226/logs/engines/n3/webkit-tests.test_dictation_page_browser.log, sha256 b2372b6563b2f544), test_dictation_visit_walk 20 (/home/claude/cpt-dict-visit-20261226/logs/engines/n3/webkit-tests.test_dictation_visit_walk.log, sha256 226d578688247463), all OK, none skipped; none of it on a real phone or tablet. As CI runs the walk, without Playwright: 126 passed of 140, 14 skipped (/home/claude/cpt-r68-act-20261227/lead/ci/cpt-studio-fec561e6b3008a930caca934b24a58fda269cf81.log, sha256 fc1cd013bc6d89bb). test_dictation_visit_walk walks a visit on the page, with sound that the tests make: a visit is recorded in two takes written down read corrected and signed; a start that does not get through is told aloud and the next is a start of its own; without a connection a visit goes on and all of it arrives once and in order; a visit loaded again waits for the doctor and names what was lost; what is lost at the two ends of a visit is told; a microphone that is gone is told at once and only the same one goes on by itself; a visit started in another tab pauses the first which has lost nothing; a dictation spoken in another tab pauses the visit which has none of its words; a visit that went on from another device takes nothing more from the first; a sign in that ends in mid visit keeps its sound for the same doctor; on a small screen the sign the clock and the button are seen from the first moment; a sign in that would end before the visit is renewed without losing the place; a no in the room deletes the visit also while the server is out of reach; another doctors sign in and a sign out by hand leave nothing of a visit; a visit is finished in the tab of the new sign in once the first has sent all of it; a visit resumed in a second tab is let go of by the first; a visit that comes to no note says why and what the doctor can do; what the doctor reads keeps its place while something is drawn above it; every screen fits however much was said; no screen on which a visit may stand speaks of a dictation. That a visit ends at 60 minutes, and that the page asks after a long silence, no browser module waits for: the page tests hold both (tests/frontend/dictation.test.cjs). test_dictation_page_browser presses "Code again with the addendum" on a coded note's page and follows it to the new review; test_dictation_addendum_browser opens the page of signed documents and the coded document's page with an addendum on them. No browser module presses "Copy text": the page tests hold what the press does (tests/frontend/dictation.test.cjs) and the server's the text it gets (tests/test_dictation_practice.py). None discards a visit or a dictation while a step of it is under way: the server's own tests do that (tests/test_dictation_discard.py). Nor does one make the rare moments that this release puts right: the server's tests (test_dictation_store.py, test_dictation_discard.py, test_dictation_disposal.py, test_dictation_switch.py) and the page tests (tests/frontend/dictation.test.cjs, tests/frontend/app.test.cjs) do. None presses the console's button that removes a person's passkeys either: the server's own tests hold it (tests/test_dictation_passkeys.py, tests/test_admin_console.py) (app.js and dictation.js move, so the browser tests are run on this release's own tree, in Chromium,
  Firefox and WebKit where a module takes an engine: none of release 6.7's is carried for them)
- **Read by others before the merge, each told to refute it** (AGENTS.md: the adversarial pass): the change by two readers who each tried to break it, one the server's part and one the two pages' part, and after each a second reader who tried the points again and looked for more: 14 points, all low, none of them on a patient's record, on money or on what somebody may see; five were repaired before the merge (among them the one that mattered most: an approval that was refused told its person, once they had gone on to another document, to undo that one's decision), one in half, one was a word of the lead's own claim, and seven stand under Known limits; each point was looked up in the code by the lead before it was believed. What they showed is
  repaired, or stands under Known limits.
- CI_CITATION: read 2026-12-27T03:48:11Z by full SHA (fec561e6b3008a930caca934b24a58fda269cf81; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r68-act-20261227/lead/ci/main-reading-20261227T034809Z.txt, sha256 bd82904ef2e48657): CI (push) run 52050014788 (2026-12-27T03:21:49Z to 2026-12-27T03:46:55Z, attempt 1); secrets-scan (push) run 52050014878 (2026-12-27T03:21:49Z to 2026-12-27T03:22:35Z, attempt 1) - each completed/success on that SHA; cpt-studio (push) run 52050014800 (2026-12-27T03:21:49Z to 2026-12-27T03:36:05Z, attempt 1) completed/success on that SHA. The pull request #1644's runs at its final head 900d73c53699ebb14a5cd6d0de927f050336dfe3, read 2026-12-27T03:48:10Z by full SHA and by branch (/home/claude/cpt-r68-act-20261227/lead/ci/pr-reading-20261227T034809Z.txt, sha256 8fdcec976fbfce6a): CI (pull_request) run 52046694181 (2026-12-27T02:49:51Z to 2026-12-27T03:21:02Z, attempt 1); cpt-studio (pull_request) run 52046694224 (2026-12-27T02:49:51Z to 2026-12-27T03:04:10Z, attempt 1); secrets-scan (pull_request) run 52046694278 (2026-12-27T02:49:51Z to 2026-12-27T02:50:40Z, attempt 1) - each completed/success before it merged; they ran on GitHub's test merge ab5565a99820085464ab029fe321c2dc15f45482, whose tree 4e16fac2bbf83857ea8b8ca66e07ec62a1c6e663 is the merge commit's
- REHEARSAL_RESULT: PASS - `rehearsal_r68.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r68-act-20261227/rehearsal-1; the lead's run; r1 built as cpt-r68-test:fec561e6b300 from fec561e6b3008a930caca934b24a58fda269cf81, r0 as cpt-r68-test:4eea83461485 from release 6.7) after its selftest (03:22:55Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 03:22:55Z, its verdict at 03:29:16Z: REHEARSAL PASS - every GATE line of both logs a PASS, 80 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 14, forward 27, bulk 8, back 17, again 14 gates passed, 0 failed; the load lines m 16, s 99, b 125 and f 213, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 6.7 served with the same nine, its own (D1273); no model moves; the key of the stored files made on the copy by release 6.7's own installer, and read-only in the web and the worker of every pair that served; PIP_LAYER_SECONDS fec561e6b300: 18 cached; IMAGE_BUILD_TIME fec561e6b300: docker build 4.9 s; ACT_MINUTES 2 (74 s, measured on the test copy: image 4.9 s - r1's build -, PIP_LAYER_SECONDS 18 s added (r1's pip layer: 18 cached); the teardown at 03:29:18Z (the images cpt-r68-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 1d8abeee6773b2a2 and harness/logs/rh.log sha256 594a306eaaee3f88
- PAID_CHECKS_RESULT: none is needed on live: no request of coding moves, and Dictation is for made-up patients alone (PAID-CHECKS.md).
- MODEL_ACCESS_RESULT: both models answered the INSTALLED key in release 6.7's act: claude-opus-5-6 and claude-haiku-5-5, each by the app's own free token count in a throwaway container of release 6.7's image, both COUNTED by 2026-12-27T00:43:57Z (/home/claude/cpt-r67-act-20261226/release/act/model-access-20261227T004353Z.txt, sha256 363a5ee8355d4c79). No key was copied or rotated since: no receipt of a secrets phase is later than those counts (the names of the install receipts, read at this fill), and this act runs none. What that does not say is that the account still may at the hour of this act: so a free count naming each of the two is made inside the act, after image and converter and before app, in a container of the revision's image (no document, nothing generated, nothing billed); an unanswered count is made again; refused, or never answered, app does not run. The owner was told of it (OWNER_TOLD). For the revision fec561e6b300 (what is known at the commit of the live key's account and the two models. **The act has its own
  condition beside it, before app: one free token count naming claude-opus-5-6 and one naming claude-haiku-5-5, each made with the installed key
  and answered** (RUNBOOK-r68.md item 11.3). Release 6.7's act made both and was answered (2026-12-27, 00:43:57Z). Either refused or not made,
  app does not run)
- HELD_CHECK_RESULT: held_check_r68.sh 4eea83461485e5487a26592362834c726244ac1f fec561e6b3008a930caca934b24a58fda269cf81, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-r68-read-20261227, as lead/after_merge.sh reads gives it; held_check_r68.sh f074ad83288197b3; its output /home/claude/cpt-r68-act-20261227/release/act/held-check-fec561e6b300-20261227T032239Z.txt, sha256 91346f35d82fcb89, 18 lines, its stderr empty), its last line `possibly held: 0`: first-parent merges #1644 #1643 #1642 #1641; 20 runtime files (20 under cpt-studio/: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 90 files; 13 declarations and reports naming a runtime file of the range - 0 report(s) (not held by kind) and 13 declarations, each with every named revision an ancestor of the running revision, and no line left to judge by name. The one declaration merged since is release 6.7's own, whose act ran to its end (verify exit 0 at 2026-12-27T00:55:50Z). This range moves neither the installer nor a file of deploy/
- MAIN_DIFF (reading 1): main_diff_r68.sh /opt/meddoc-pro/.worktrees/cpt-r68-read-20261227 fec561e6b3008a930caca934b24a58fda269cf81 origin/main --fetch at 2026-12-27T04:01:24Z: fetch rc 0, origin/main fec561e6b3008a930caca934b24a58fda269cf81, the line after `diff rc` 0 (console /home/claude/cpt-r68-act-20261227/release/act/main-diff-r68-20261227T040124Z.console, sha256 5c7a2b25ee7b99c6)
- OWNER_TOLD: 2026-12-27T03:32:53Z (line 329405 of the session's transcript, the last message of its turn, 2835 characters, sha256 41bcf001185daf5ec6dc33bdb17f755e1d8760cdb9b5939609cf2bfd566c9124, its text kept at /home/claude/cpt-r68-act-20261227/lead/told/told-1.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 329405, 2026-12-27T03:32:53Z) in the transcript read through line 329633 at this fill (the reader positive-controlled: from line 1 it reads the owner's 3 messages of the session)

## Baseline (read-only, `2026-12-27T04:01:20Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r68.sh are binding)

baseline_r68.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r68.sh, baseline_diff_r68.sh and post_check_r68.sh
hold the declared baseline file to this block byte for byte). Its chain, release 6.7's baseline_r67.sh at its pin and the chain under it, and
baseline_r68.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max 0 and memory.max 536870912, exit 0), and its
db_hostconfig row holds the database's numbers as they have stood since 2026-12-22 (memory 536870912, memory_swap 536870913), which
pre_app_r68.sh requires:

    read_at 2026-12-27T04:01:20Z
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
    login_attempts 280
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
    last_audit coding.round_done 2026-12-22T17:06:13Z 384908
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
    r1_table studio_accessrecord 1325
    r1_table studio_accessrecordrepeat 102
    r1_table studio_securityevent 55911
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
    table_rows studio_accessrecord 1325
    table_bytes studio_encounter 311296
    table_bytes studio_providerrun 20054016
    table_bytes studio_codinground 2318336
    table_bytes studio_accessrecord 1630208
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-26T19:19:58Z
    last_maintenance_weekly 2026-12-23T19:06:11Z
    web_db_connections 4
    web_db_connection_ages 836,744,683,194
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
    r42_security_events dictation.sweep 55816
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
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-18T06:58:43.560974347Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r68.sh holds it before app and post_check_r68.sh
after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:fec561e6b300; converter replaces release
  6.7's converter with the revision's image, its two numbers release 6.7's (1610612736 and 1610612737 bytes).
- app: no migration, so no row by the migrate; the stored states recomputed, none changed; no export made. The containers web and worker
  replaced 9151 -> 9150, each given the nine names of "Coding models at install:" beside release 6.7's seven feature settings, and in either
  environment one value moved, CPT_STUDIO_RELEASE_SHA, the image's own, which names the revision, and no name is added or taken out:
  CPT_STUDIO_FILES_KEK_FILE=/run/cpt-studio/files-kek.env and the one file it names, /etc/cpt-studio/files-kek.env, bound there read-only, are
  in these two containers and in no other, as in release 6.7's pair. Every limit of either container is release 6.7's - the web 1073741824 and
  1073741825, the worker 2684354560 and 2684354561, memory.swap.max 0 in each one's own cgroup; quillmd-cpt's upstream to 9150 (STAGE_9150);
  release 6.7's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads, the ones of `/signed/` and of the list of
  addenda among them - all of the automated practice's own, and written after the post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r68.py's list, which pre_app_r68.sh, baseline_diff_r68.sh and
post_check_r68.sh all carry - are not compared by number. Release 6.8 declares no row (it adds no migration, imports no reference data and
provisions nothing), so none stands in a table here. post_check_r68.sh alone sets aside r4_table studio_billingaccount (judged there: 0 with
billing off) and judges dictation.sweep's count, which the worker's dictation loop moves by one each 30 s: before app it may only grow, and
after app every sweep since the Baseline reading is judged by its content (thirteen counts, the standing ones one set throughout and every other
0). Release 4.3's r43_bulk_rate may only fall (the daily maintenance removes the windows older than a day). Every other row of the reading is
unchanged: release 6.6's four columns (r66_column), the two migration counts (33 and 12), the clinical counts - encounters, documents, rounds,
runs, answers, decisions, exports, dictations -, the members and accounts (a password changed in the window is a finding), and every workspace's
Dictation switch row and category, workspace by workspace. A dictation begun, spoken into, signed or discarded in the window moves rows of this
kind, as an upload does, and one discarded while a send of it is out leaves the row that stands in for it: it is named and it stops the act,
before app and after it, and is never set aside.

## After the install: the live check (ordinary use, not a phase)

After post_check_r68.sh ends `post-check exit 0`: `live_check_r68.py --mode live` (GET, HEAD for the hashed static files, the GI agent's own
sign-in and sign-out, and release 6.5's address asked for a document that is nobody's, with one POST to Retry's address beside it, signed out,
to be refused alike): release 1 to 6.7's standing rows - both hosts' /health/ with the revision's digest, the sign-in, its cookies and the AMA
line, /api/session's keys, the console closed to a member, billing's 404s, an ended session refused, the admin host's, Dictation's routes as
unknown to the agent and signed out, the bulk upload's; release 4.6's plain page words, its upload name rule and the shell's accept list;
release 4.7's quote check words; release 4.8's anesthesia words; and release 5.1's, the sentence beside a mark that the second reading placed -,
every word cut from the revision's own app.js, never retyped.

What release 6.8 moves of it: /api/session with the revision's client header (customer-2026-12-30, release 6.7's too) 200, so a page of release
6.7 left open goes on, and release 6.5's (customer-2026-12-29) 409 client_outdated. The revision's hashed app.js and dictation.js, which
moved, and dictation.css, ops_session.js, styles.css, billing.js, bulk.js, bulk.css, dictation-worklet.js and signed.js, which did not, are
each 200 and immutable, those that did not move by release 6.7's own names (app.js 2ccbcaa4e962, styles.css 7bbf2fa8e540, billing.js 604f4adbf26f, dictation.js b1cf852e6037, dictation-worklet.js 6ed3cd391013, dictation.css 4e5527e03d30, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f, ops.css cdc57bb4ba2c, ops_session.js 2f24ab14da40, signed.js 488ca5deb6d7 - app.js and dictation.js moved, the others release 6.7's own; each the md5 (first 12) of the revision's blob, recomputed at this fill). No address is new. Release 6.6's, `GET
/api/dictations/<id>/words`, asked for with an id that is nobody's, is unknown (404) to the agent and signed out, as Dictation's others are.
Release 6.5's, `POST /api/encounters/<id>/addenda`, is asked for a document that is nobody's, so nothing is coded: a GET is answered 405,
signed out and as the agent; a POST signed out is refused, 403, and the agent's is answered 404. Release 6.5's row of
`/api/encounters?list=addenda` stands: as the agent 200 with its rows, no cursor, the number of all, of which only the number is printed,
and how many days it looks back, seven or more; and signed out as every list is. So do release 6.3's rows of its two addresses - the
practice's details, and the text of a signed document at an address that names none -, release 6.2's of the passkeys' four addresses, and
release 6.1's five of `/signed/`: signed out, `/signed/` leads to the sign-in and back; as the agent, an active member who may not dictate,
it is 200 with its heading, and with its documents or the words of an empty list, of which only the number is printed; the main page links
to it exactly where it lists one; it names the revision's dictation.css and ops_session.js, and signed.js too; and that ops_session.js, by
its hashed name, is 200 and immutable.

The live check opens no document and sends nothing new to a provider: the GI agent sends no POST but its own sign-in and sign-out and the one to
release 6.5's address, which names a document that is nobody's. It presses no Discard. It does not see a coding model, one of Dictation's
agents, a library or a limit, nor a visit, an addendum, a letterhead, a legal hold, a recording's key, a passkey or the key of the stored files:
pre_app_r68.sh and the post-check read those, in the image, in app's receipt, in the containers and in the database. No live walk is planned: no
account the lead can sign in with on live may dictate (release 4.4's act report; D689), and a real doctor's visit is never one to test with
(AGENTS.md: production verification - never a real doctor's visit); what stands for it is the branch's browser tests of Dictation's page
(BROWSER_GATE), the server's own tests, and the agents' own test (D1305, D1307). The post-check log it takes is the newest
post-check-r68-<stamp>.log in act/ (release 4.6's review, R3: a later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r68-act-20261227/release/live_check_r68.py --tree <act>/cpt-studio --revision
fec561e6b3008a930caca934b24a58fda269cf81 --mode live --agent-credentials <the GI agent's flat file> --post-check-log <the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r68.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 6.7 printed them; any 5xx of the new web
in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; every account's password hash, membership and workspace; every migration; every table of
Dictation, and its rows but by a doctor's use; every workspace's switch row; every reference source and its facts; the stored codes, statuses,
quotes, citations, page checks, reports and exports (no export made, no stored PDF made again at install); the seven feature settings; the nine
coding models; the coding figures; every static file but app.js and dictation.js; the speech key's copy and the coder's copy (unrotated;
read only by the application's own loaders: app's two checks of their form, the worker, and the two free token counts); every variable of
the web's and the worker's environment but CPT_STUDIO_RELEASE_SHA, the image's own, with no name added and none taken out; the files either
is given; every limit of the web, the worker and the converter; nginx's quillmd vhost and every co-tenant; the database container, its two
numbers and its limit among them; every file of /etc/cpt-studio/, the key of the stored files with its name, its owner and its mode among
them; release 6.7's image (kept: the switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; the free token counts of claude-opus-5-6 and
claude-haiku-5-5 with the installed key answered, and PRE-APP PASS, before app (no migration pending; no dictation under way; the image's own
library, agents and two package versions; the database's numbers 536870912 and 536870913 with memory.swap.max 0; release 6.7's pair on 9151 with
8 documents at once, its worker the declared memory before, and each of the two with the key of the stored files, no job queued or running,
release 4.6's and 4.8's rows as their use left them, release 6.6's four columns as its app left them); verify ok; post-check exit 0 (no row
moved but the set-aside ones; THE FOUR FIGURES OF A VISIT in the web and in the worker themselves, 12 dollars, 3,600 seconds, 4 worked on at
once and 300 pieces in ten minutes, none of them given to a container; THE KEY OF THE STORED FILES in app's receipt, and in the web and the
worker, each with that one file read-only and the setting that names it, in neither the converter nor the database; THE NINE CODING MODELS as
declared in app's receipt and in both containers, none missing, none more; the seven feature settings in the receipt and both containers and
neither check's effort; the coding figures 8 and 25; pypdf 7.4.2 and sqlparse 0.6.1 in the web and in the worker themselves; the web's, the
worker's and the converter's two numbers one byte apart, memory.swap.max 0 in each one's cgroup and MemorySwapMax=1 in each one's systemd unit,
which a daemon-reload of the host puts back; every workspace's switch row as before; release 6.7's pair replaced 9151 -> 9150); live check exit
0; the access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 6.7's pair serves throughout; the new converter speaks the converter's protocol - release 6.7's worker
  takes any CPT Studio converter that runs: install.py converter_problem with no revision).
- From app on: `act_r68.sh switch-back` to release 6.7's kept pair, its web on 127.0.0.1:9151 (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`); quillmd-cpt back to STAGE_9151. Before it the lead
  asks the members to stay off - all ten practices have Dictation -, takes the read of switchback_read_r68.sh and records the decision on it.
  act_r68.sh refuses it where the decision does not name the newest read, where that read is more than 900 s old or failed halfway, and where it
  found a practice's file key (limit 2). Nothing of the database is undone (no migration). Release 6.7's pair is given the key of the stored
  files, as it has it now. Its limits, the ones a person would meet told to the owner before the commit:
  1. release 6.7's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's earlier pair neither
     Dictation mode: no speech engine, no note writer) - Dictation Studio shows, and nothing is transcribed, written, checked or corrected until
     a forward install: whatever asks for it ends as not available, with nothing sent; it codes 8 documents at once and runs its worker under
     2560m, as before;
  2. WHAT REFUSES IT. (a) An unknown coding run touched since app, until the owner reconciles it on admin.quillmd.com; an unknown read of the
     specialty check or of the quote check does not. (b) A key of the stored files whose file no longer stands as it was made (a regular file,
     10150:10150 0400), because release 6.7's pair is given it, and in act_r68.sh a practice with a file key, of which there is none while the
     sealing is off. A practice under a legal hold refuses it no more, because release 6.7 reads the holds; nor does a batch waiting for its
     date, because release 6.7 runs the date stage;
  3. NO MODEL MOVES BACK, because none moved. The switch-back gives release 6.7's web and worker the line "Coding models before" above, release
     6.7's own nine read from its own installer in git - refused before anything starts if they cannot be read -, and its receipt records them
     (`coding_models`). So it is no way back from claude-opus-5-6, which both releases ask for the same sends;
  4. every document queued for coding, or still in its specialty check, stops: the switch-back's close ends its round, and it goes on only by a
     person's Resume, or by Try again where a reading of it had failed. One whose coding reads have begun is finished first - the switch-back
     waits for the worker, up to 60 minutes - and keeps its codes; on a scan its quotes are then not read again, so the ready codes that rest on
     them wait for a person. A document of a bulk upload still waiting for its date of service is not stopped: release 6.7's worker reads the
     date and codes it by itself. What a resumed round has paid for is kept: the specialty check's reads, a second reading of its quotes, and a
     first reading, whose second goes to the model that made the first (R49-4);
  5. A DICTATION MADE BY RELEASE 6.8 OPENS UNDER RELEASE 6.7. The form of a note, its kinds, its steps and its states are the same in both, and
     a visit is a visit there, so nothing a doctor dictated is lost, and a Discard is taken there at any moment, as here. WHAT A DISCARD
     HERE LEFT, RELEASE 6.7 TAKES AWAY: it makes the same row itself, no page and no export of a practice shows it, its worker settles a
     send that was cut off, as unknown, and its sweep deletes the row at the first pass that finds no send of it out and no hold standing;
     its record names what was discarded, as here. All that is stored otherwise is that row's date, a hundred years back: release 6.7 only
     compares it, and the installer's forecast and its read before a switch-back count such a row as overdue, behind a hold too. A step
     whose send is out is finished by release 6.8's worker before it stops, of a visit all the parts of its recording, up to 60 minutes; one
     still in line is ended by release 6.7's with nothing sent: a dictation or a visit in line for its words fails with its recording kept,
     and what was not done can be asked for again after a forward install. One whose check was in line stands in review marked "Not checked
     against your words", and Sign stays off until its doctor presses "I compared it myself" (a visit's page says "the conversation" for
     "your words"). So the switch-back is made, where it can wait, while nobody is recording. PASSKEYS ARE ASKED FOR THERE AS HERE: release
     6.7 knows them, and the console removes them there too. AN ADDENDUM, THE LETTERHEAD, THE BROWSERS AND A NOTE CODED AGAIN WITH ITS
     ADDENDUM ARE THE SAME THERE, because release 6.7 has them all, and an addendum to a visit's note is an addendum like any other. This
     limit was tried, not only read (lead/wayback/): release 6.8's code discarded dictations and visits in each step on one test database,
     release 6.7's own code served that database with its sends off, and release 6.8's went on with it;
  6. NOTHING STORED OF CODING READS OTHERWISE. No file that writes, asks or reads a request of coding moved, so release 6.7 reads every code,
     quote, reading, box, note of the coder's, page check, report and decision as release 6.8 does, and looks for a paid answer by the same
     words; no anesthesia practice closed. Its pages are release 6.7's own, and an open page goes on: one client build. switchback_read_r68.sh
     lists the runs and rounds of limits 2 and 4, the dictations of limit 5 and the rows that stand in for discarded ones, by id before the
     decision; it counts the passkeys and the signatures that name one.
- The no-swap limit stays through a switch-back: this release's installer makes it, as release 6.7's own does, so release 6.7's web and worker
  are started with the one byte too, and the database keeps its number. The switch-back itself reads no number and no cgroup of the database, so
  a reset of that limit does not hold it up: the limit is restored afterwards.
- An app that did not end exit 0, or whose log has no exit line: its receipt first, then ops/INSTALL.md's Recovery notes for the state it names
  - a new pair that already serves is kept and app run again; that second app replaces release 6.8's own pair and moves the web 9150 -> 9151
  (STAGE_9151), so the post-check's ingress line and app's two lines about the pair and the ports are UNEXPECTED for that reason alone and are
  judged by hand beside the first app's receipt, the live check's rows are read by hand, one for one, and a switch-back then puts release 6.7 on
  9150; rollback-app, by hand through the door, only for the layouts named there, the database judged row by row first (RUNBOOK-r68.md item 12).

## Known limits

Release 6.6's declaration (docs/foundation/mutations/20261226-cpt-studio-release-6-6-install.md, Known limits) tells them whole, each with its
tries, its numbers and its smaller parts, and release 6.7's (docs/foundation/mutations/20261227-cpt-studio-release-6-7-install.md) says what
that release cured of them and what it brought. They stand for this release but for what it cures ("What moves"). The ones of a Discard and of
the pages come first here, then the ones that weigh most, in short.

- **The send that is out at a Discard is paid for, and the company has the words already.** The copy at the speech company is queued as any
  other is, and none is deleted there while that is on hold (`CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`).
- **A send marked as going out at the moment of the press may leave some milliseconds after the doctor was told that it is gone**, the time that
  its connection takes; it is paid for and told once. What is on its way goes on leaving after the press: the sound of a long dictation for
  some seconds (15 minutes of it for about two, measured against a stand-in for a line of 100 Mbit/s). **An agent's free count of the words
  may still go out** in the milliseconds before its send is reserved.
- **While a visit records, Pause comes before Discard, and one that is still being sent after Finish has no Discard in that browser** until all
  of its sound has arrived, as in release 6.7: on a slow line that takes minutes.
- **After a worker's crash** a Discard within thousandths of a second of the new worker's first pass leaves the row that stands in for 930
  seconds instead of 30. It goes by itself, and nothing is lost or told twice.
- **A false error in the web's log, and a like warning in the worker's.** Where the worker's sweep takes a folder away within a few millionths
  of a second of a Discard that empties it, the web's log says "a dictation file could not be unlinked after its rows were deleted"; where such
  a Discard falls on the worker as it takes away the pieces that it has joined, the worker's says of a segment file that it "could not be
  removed" and that "the orphan sweep removes it". Nothing is left on the disk either way. Next to never, and as in release 6.7.
- **A practice deleted within the half minute after the end of such a send** takes the record of what that send cost with it.
- **The installer's forecast of what the sweeps will delete** (DICTATION_EXPIRIES, `overdue`) counts a row that stands in for a discarded one as
  a recording past its date as long as it stands, now also behind a hold, though the sweep leaves that one alone until the hold is released. Its
  read before a switch-back (DICTATION_SWITCH_BACK_READ) counts that row too, and its sentence, "the first sweep after the switch forward
  deletes them", promises what the hold prevents. No phase of the installer calls either, and no program of this act. Where a receipt counts the
  dictations by their state, such a row stands there as `held`; none of these is a doctor's.
- **An operator's own act on a send of unknown outcome** (`dictation_reconcile`) names the id of the row that stands in, not of what was
  discarded, as it does for a hold's. What an operator writes after the press about such a send, or at the release of the discarded dictation's
  own hold (`dictation_hold --release`), stays with that row until it goes, at the first pass of the sweep that finds no send out and no
  hold standing. A send of unknown outcome does not keep the row by itself, so what became of one is written down before the hold is
  released, or not at all. A row that release 6.7 made while a hold stood keeps the date it was given, 30 days after the press.
- **A page of release 6.6 that is still open in another tab** does not say whether the sign-in ran out or a hand signed out. Until it is loaded
  again, a visit's sound that is not sent yet can go as before where that page hears first that the doctor was signed out from another device.
- **Small things of the pages that stay.** The doctor's own pause is still told as time that was not recorded, as in release 6.7, after the most
  usual sign-in in a pause (signed out after a quarter of an hour, the visit opened from the list), where they had left the visit for the list
  or for a next one before the new sign-in, and where the page was loaded again by hand. New with this release, on the road that it mends ("What
  moves", 3): the doctor's own pause since the other device's last sound is told as lost too. The other way round on one rare road, as in
  release 6.7: after a Resume of which not one piece was stored, the old sign-in page used once more tells the loss as the doctor's pause (9 of
  13,200 random ways through a visit). "Tried again just now: still the same." is still said wrongly on a page that CPT Studio has outgrown, and
  between a dictation and its own addendum. A list that cannot be read while a visit is at work offers only "Back to the visit", and a paused
  visit of which all is sent can stand on the screen for up to a minute after somebody else has signed in there. With a phone's text at 200 %
  the skip link's second line stands over the header, "Back to CPT Studio" is wider than its box, and "Play" breaks into three lines.
- **Three small things of the coding page.** An Undo, an approval or a rejection that is refused because the review was changed elsewhere, once
  its person has gone on to another document, says there its code and "its coding review has changed, so nothing was recorded.", but not which
  document it was pressed on. Where the one read after a recorded act fails by a fault of the server, the message says "Nothing was changed by
  this attempt" though the act was recorded; and the button that sends the answers to questions stays busy after such a read until the document
  is opened again: both as in release 6.7. And a document opened again from the list while its act is on its way can, very rarely, stand
  scrolled down, or say "The review could not be loaded." for a moment, where the read after the act fails, until the review comes by itself.
- **And on the coding page as in release 6.7:** the word that an act was taken, or that a Stop, a Resume, a Retry or "Don't code it" was
  refused, is said wherever the person is by then and names no document. A second Stop pressed while a step finishes (from another tab, say) is
  written into the history once more; nothing is charged.
- **A visit cannot be recorded again.** A phone's tab in the background that loses its microphone loses that time. What was lost or paused is
  not in the note, and the page says how long and where, to about two seconds. What is not sent yet is in its tab alone and goes with it.
- **The agents read the written-down talk and not the sound.** A word that the speech service misheard and that still makes sense (a medicine, a
  side, a number) is found by no check, so the doctor reads every line before Sign and plays what looks odd.
- **What else a doctor can meet at a visit**: it ends at 60 minutes, and it is for one patient, in English, in a room of its own, not by video
  or telephone. One person has a new voice number in each part of the talk: no rule joins two voices, and the agent that writes names each where
  the talk tells who it is. Nobody can correct the written-down talk or write a visit's note by hand.
- **What a visit costs, and how long its note takes, is reckoned and not measured.** Were no cost of a send ever known, the five sends of a
  visit of 10,000 words would hold back 11.49 of its 12 US dollars.
- **Two answers of the agents count as unreadable though they say something**, and are asked for once more: a note that names one voice twice or
  holds a broken character, and a correction that leaves a visit's note without any part.
- **An install, and any stop of the worker, waits for the visit whose recording is being written down**, up to 60 minutes.
- **What was tried of a visit's note was tried with stand-ins**: seventeen made-up visits went through the built app and nothing was paid.
  Counted against the talk as it was written down, 725 of 739 important facts stand in the notes, 14 with a detail missing and none false.
- **How well the voices are told apart has not been tried, and neither whether telling them apart costs more**: no real send of a visit was
  made, so the live AI has not written a visit's note either. Five made-up visits stand ready for that test (ops/eval_dictation/, #1642); it
  is paid, and waits for the owner's word. A visit was tried in the engines of Chrome, Firefox and Safari on this server, not on a phone.
- **Release 6.0's limits on what Dictation's agents write still stand**; they are in its own declaration
  (docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md).
- **The agents were tested on made-up dictations, and read by one reader.** No whole note was written in 41 of the 49 specialties. A correction
  inside a whole run, a change asked for in words, and the check of a document that the doctor wrote themself were not tried with real sends; no
  person's voice was in that test.
- **What the title says where the doctor chose no kind still rests on agents** (release 6.5's, #1626), and was tried by hand with stand-ins
  alone.
- **What was tried of an addendum with the agents' real sends**: nothing: no test has sent an addendum to the real agents yet (nothing was sent to a paid service; no file that makes a request of an agent or of the speech service moves in this release (git, both revisions: dictation/agents, dictation/speech, dictation/notetypes, dictation/compose.py, dictation/jobs.py, dictation/worker.py and studio/fable are the same), and release 6.7's requests are release 6.6's to the byte (120 made-up dictations with their addenda, drawn from both releases' own trees and compared on 2026-12-26: 1,339 requests, 1,201,898 values, nothing differs); the correcting agent's one sentence and one line that release 6.6 brought were tried by hand with fresh agents on 2026-12-26 on 22 corrected dictation notes, none of them an addendum; the addenda themselves were tried by hand on 2026-12-25 with every other word these agents still get: twelve made-up ones and five planted documents, every fact right, ten of ten planted mistakes found). What stands beside it is the server's own tests, in which
  the agents' answers are made up, the doctor's own reading, and Sign.
- **An agent can be wrong, and code does not judge what it wrote** (DA-5). What the check doubts is put to the doctor; what it misses is theirs
  to see.
- **A correction that the agents try by themselves and cannot make has no notice of its own.** Its doubts stay listed for the doctor to settle.
- **Whether the live coder follows an addendum has not been tried.** It was tried by hand with stand-ins, four of four as wanted. Until the paid
  requests are made, whoever has a note coded again reads the new codes beside the addendum.
- **Limits of coding a note again with its addendum**, found by its builder and its reviewers and accepted on 2026-12-25. They stand in release
  6.6's declaration, (a) to (n), with those of what is said of an addendum on the pages.
- **Only the doctor who signed a document adds to it** (DA-18), so nobody adds to one whose doctor has left the practice.
- **Nothing checks an address, a phone or a fax**: they print as an owner of the account typed them, and there is no logo (DA-19).
- **Dictation was tried in three browsers' engines on this server, not on a real phone or tablet**: what a real one does with a call, a lock, a
  headset or its own microphone question nobody has seen yet (DA-20). **Twelve smaller limits of the recording stay as they are**, accepted on
  2026-12-25.
- **The browser tests open the page of signed documents with one addendum on it, and press no "Copy text"**: what stands for that button is the
  tests of the two pages' code.
- **The legal hold, the recording's key and a passkey for signing had never been used on live after release 6.7's install** (its reading of
  2026-12-27T00:55:56Z counts none). None is set and none is made at install; what stands for them is the tests. A hold does not call back a
  recording already sent to the speech vendor.
- **No copy of the database is made before or by this act, and none is made on a schedule.** Should there ever be a backup, it knows only the
  holds of its own day, so after a restore they are set again before anything serves (ops/INSTALL.md, "Restoring the database").
- **Until a doctor has set up a passkey, their signature proves what it proved before**: that somebody pressed Sign in their session. Nobody is
  made to set one up while only made-up patients are allowed; from the day real ones are, every signature needs one (DA-16).
- **A passkey was set up and used in Chromium with a device that the browser plays, not in Firefox or WebKit, and not yet with a person's own
  phone or computer.** **After one lost device a doctor sets up every device anew**, because nothing tells which one was lost.
- **The key of the stored files is held, not used.** What stands for the sealing is the tests. No read of this act tells which key that file
  holds: before the release that seals, its fingerprint is held against release 6.2's files-key receipt and the owner's safe copy. Until the
  owner has taken their safe copy the key is on this server alone. **`verify` judges no key of the stored files.** A pair without it passes
  there; app's receipt and the post-check are what judges it.
- **A held practice stays held through a switch-back**, because release 6.7 reads the holds. A release before 6.1 knows none: never run its
  installer while a practice is held.
- **Dictation is for made-up patients alone**, until the five items of dictation/owed.py are done and the contracts with the two vendors are
  signed; a visit until its own list there, ten items now, is done as well.
- **That the limit outlives a real daemon-reload has been seen on the database, not yet on the web, the worker or the converter**: the host's of
  2026-12-22, 20:42:25Z, left the database's at 0. post_check_r68.sh reads in the systemd unit of each of the other three the line a reload puts
  back, MemorySwapMax=1. Were the database's lifted all the same, every reading of the baseline would say so (SWAP RESET).
- **What already stood in the swap file stays there** until it is used or its container is replaced.
- **A document in line at the switch goes on under this release.** pre_app_r68.sh requires no job queued or running, so this is a document sent
  in the minutes between its reading and the switch, against the stay-off. What it has paid for is kept: no request of coding moved. **So does a
  dictation begun in those minutes**: its form, its steps and its states are the same in both releases, and its open page goes on; a step that
  was under way when the old worker stopped is finished by that worker first.
- **The live key's access to the two models** is read once more before app: were the account refused claude-opus-5-6 or out of credit, coding
  would stop everywhere, and a switch-back would not help, because release 6.7 asks the same model. No script of the package makes the counts or
  would say they were not made.
- **Release 6.0's limits on how documents are coded still stand**; they are in its own declaration. Among them: every paid test was made on
  made-up documents, one run each, and no real doctor's document was tried; the bulk upload's date reads and the document search stay on
  claude-fable-5-2, because nobody has tested them on claude-opus-5-6; a damaged PDF can read otherwise than in release 5.1.
- **The switch-back** is read in both releases' code and rehearsed on a test copy. It was never made on the live host with this pair.

## What is not claimed

- That Dictation may be used for a real patient.
- That a stored file is encrypted: none is, and this act encrypts none.
- That a Discard calls back what was already sent.
- That the agents hear, write or check every kind of the 510 well, or that a visit's note holds all that matters of the talk (Known limits).
- That CPT Studio's libraries have no fault: the dependency audit names none it knows of on the day of SUITE_RESULT's run, but the one set aside
  by name (Pillow's ImageMath, CVE-2026-137940: nothing here imports it, and no release fixes it yet).
- That any code is better or worse for this release: how codes are made does not move.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so.
- That the live check exercises a dictation, a Discard, a coding round or an uploaded PDF, or that any check of this act does.

## Stop conditions

Release 6.7's: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act under this declaration (After a PRE-APP STOP) -
among them a migration pending; a dictation under way, there or at act_r68.sh's own look right before app, a send of one without an outcome, the
image's library or one of its four agents other than declared, its pypdf or sqlparse at another version, and the database's two numbers other
than 536870912 and 536870913; a coding model missing, extra or other than the declared line stops the act at its first preflight when the
revision's installer holds it, and is an UNEXPECTED line of the post-check when app's receipt or either container does; the free token counts of
claude-opus-5-6 and claude-haiku-5-5 with the installed key, either one refused, or not made, stops the act before app; an UNEXPECTED line or
any exit but 0 in the post-check or the live check keeps the QUIET-HOLD and the stay-off until judged (a systemd unit without MemorySwapMax=1 is
such a line, and by itself no reason to switch back); a 5xx of the new web in its first hour but /health/ is STOP AND JUDGE; an objection of the
owner's to a told item stops the act before the next phase up to app (after app, the lead decides the switch-back before the live check);
MAIN_DIFF 1 stops before the commit or the merge; a baseline reading that baseline_r68.sh judges SWAP RESET (its exit 5) is restored under its
own ruled act before any number of it is used.

## The window

STAY_OFF_FROM Sunday 27 December 2026, 04:00 UTC = Saturday 26 December 2026, 20:00 Pacific (PST), until the owner is told the install finished; WINDOW Sunday 27 December 2026, 04:00 to Sunday 27 December 2026, 06:00 UTC = Saturday 26 December 2026, 20:00 to Saturday 26 December 2026, 22:00 Pacific (PST) (the phases about 2 minutes on the test copy, about 13 on live by release 6.7's
act; the site kept online), placed away from MAINTENANCE_TIMES last_maintenance_daily 2026-12-26T19:19:58Z and last_maintenance_weekly 2026-12-23T19:06:11Z (baseline_r68.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r68-act-20261227/lead/before-told/baseline-r68-before-told-20261227T035828Z.exit -, its stderr empty, read_at 2026-12-27T03:58:28Z - 25 min 35 s AFTER the told message (03:32:53Z): the order said as it happened (PLACEHOLDERS.md): /home/claude/cpt-r68-act-20261227/lead/before-told/baseline-r68-before-told-20261227T035828Z.txt, lines 334 and 335, sha256 bfe18e86d1319b34, its swap limit held): a daily at the same time of day (19:19:58Z) falls outside the WINDOW (2026-12-27T04:00Z to 06:00Z); the weekly ran Wednesday 23 December 2026 19:06Z and falls next on Wednesday 30 December 2026 19:06Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at 2026-12-27T03:32:53Z (line 329405 of the session's transcript, the last message of its turn, 2835 characters, sha256 41bcf001185daf5ec6dc33bdb17f755e1d8760cdb9b5939609cf2bfd566c9124, its text kept at /home/claude/cpt-r68-act-20261227/lead/told/told-1.md); no changing phase up to
app starts after the window's end.
