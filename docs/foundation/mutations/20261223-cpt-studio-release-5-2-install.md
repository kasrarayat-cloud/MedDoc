# Prospective declaration: CPT Studio release 5.2 (e39a44bbe97e to 092e31de84f3), two libraries with a published fix and a no-swap limit that stays - blue/green over release 5.1 with the site kept online: no coding model moved, no migration, no reference data, no static file changed, two packages' versions and the two application files that read a PDF moved, no provisioning, no nginx change, billing off, Dictation as release 5.1 left it

<!-- DRAFT. It becomes docs/foundation/mutations/20261223-cpt-studio-release-5-2-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). The lead commits it - never the package's preparation. Every upper-case name
in double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read); act_r52.sh refuses the
committed declaration while one is left. The binding lines below - the revision, the pair this act replaces, the act
checkout in parentheses, the package as run, the feature, coding-model, coding-figure, worker-memory, billing and
payment lines (no approval line: billing is off), the three Dictation lines (and NO access line: release 5.2 runs no
access act), the stages, the Baseline block, the database container's line below it and the deltas table (NO row:
release 5.2 declares no database delta) - are read by act_r52.sh, pre_app_r52.sh, baseline_diff_r52.sh,
post_check_r52.sh and live_check_r52.py in exactly these forms. Written from release 5.1's draft and its committed
declaration (docs/foundation/mutations/20261222-cpt-studio-release-5-1-install.md); the draft's own consistency is held
by tests/t_decl_r52.py and tests/t_docs_r52.py. The package was derived at M0 (REPOINT-r52.md names it); repoint_r52.py
moves it to the release PR's merge commit on main, from which the revision's placeholders are filled
(PLACEHOLDERS.md). -->

Authority: the owner's message of 2026-12-22, 15:18:26Z, in their own words - "yeah i stall fixes as soon as you can dont wait for a long
time already told ya never wait for fixing" (D1296); the ruling recorded for this release
(docs/foundation/rulings/2026-12-22-cpt-studio-release-5-2.md: R52-1, CPT Studio reads PDFs with pypdf 7.4.2, and both applications take
sqlparse 0.6.1; R52-2, the older QuillMD application keeps pypdf 6.21.4 for now, by a named exception; R52-3, every container asks for one
byte more than its memory as memory + swap; R52-4, nothing a person sees changes in daily use; R52-5, a page of which pypdf left something
out without an error is never "checked"; R52-6, the date stage reads a page's text with the pieces it draws apart kept apart, as before);
the lead's D1296 (a ready fix is installed the same day) and D1297 (why the limit falls, and the cure); and D458 (no questions: decide, do,
record; money, keys and deletion of data stay the owner's).
Standing authority (AGENTS.md: build, prove, ship, record); the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 5.1's installed revision to the revision)

`e39a44bbe97e633dd1a12aa2467c91084ba92ea0..092e31de84f3ada54b238f43632f6f0865da710e`: 38 files changed, 1894 insertions(+), 127 deletions(-) - 33 under cpt-studio/ (33 files changed, 739 insertions(+), 121 deletions(-)), 2 under docs/, 2 under rebuild/ and 1 under .github/ (git diff --shortstat, read at this fill); of the application itself (studio/, dictation/, cptstudio/, deploy/, the Dockerfile) two files move, studio/dates.py and studio/pagecheck.py (R52-5, R52-6); cpt-studio/requirements.txt moves two pins, pypdf 6.21.4 to 7.4.2 and sqlparse 0.6.0 to 0.6.1; first-parent merges #1603 (092e31de8, fix/cpt-swap-limit-persists-20261222, release 5.2's own: 36 files changed, 751 insertions(+), 127 deletions(-)), #1601 (97f3cd727, release 5.0's act report, docs alone: 1 file changed, 166 insertions(+)) and #1602 (399184568, release 5.1's declaration, docs alone: 1 file changed, 977 insertions(+)); release_r52.json re-derived at the revision by repoint_r52.py - written from DELTAS-r52.md and `git diff --shortstat e39a44bbe97e... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 5.1 named (DIFF_MERGES: release 5.2's own release PR, #1603,
fix/cpt-swap-limit-persists-20261222, and pull requests of documents alone, release 5.1's declaration (#1602) and release 5.0's act
report (#1601) among them). Nothing outside cpt-studio/ is built or installed by this act.

What was wrong: (1) two libraries CPT Studio has installed have a published fault, both notices of 2026-12-22. A specially made PDF makes
pypdf before 7.2.0 use much memory (CVE-2026-150312); CPT Studio reads PDFs only in a child of the worker held to 768 MiB and 45 seconds,
one at a time, so such a file could cost one refused page check each time it is coded, and its ready codes with no matched quote would wait
for a person. sqlparse before 0.6.1 has a fault in an output format Django never asks for (CVE-2026-112307). (2) CPT Studio's containers may
not use the host's swap file, which is not encrypted. That limit was asked for in a form that the next daemon-reload on the host lifts, and
any other program's installer runs one: the database's was put back by hand six times since 2026-11-30, and the web, the worker and the
converter have been without it since about 18:33Z on 2026-12-22 (D1297).

What moves: (1) requirements.txt and requirements.in: pypdf 6.21.4 to 7.4.2 and sqlparse 0.6.0 to 0.6.1, nothing else. (2) Two application
files move: studio/pagecheck.py and studio/dates.py. No static file, template, migration, setting, prompt or label moves. pypdf says nothing
when it cannot read a nested part of a page, as the old version said nothing; and since 7.2.0 it says nothing when a damaged object leaves a
page empty, where the old version mostly gave an error. The page check now says of such a page that it could not be looked at - for parts
that cannot be read, where the places they may cover come to a quarter of the page or more together (R52-5). The new version may also join
two pieces of text that a page draws apart, for two reasons. Since 7.2.0 pypdf compares only the last move of the text position before the
next words, not every one; and version 7 takes a font that gives no width for a space, as a browser embeds one, to have a wider one than
version 6 did, so that a small gap reads as none. The date reading now has pypdf do both as version 6 did: every move is compared at once,
and such a space counts as 200 thousandths of the type's size. So '2/14/2026' is not read as '12/14/2026' beside 'Page 1 of 1', drawn on one
line as ReportLab, wkhtmltopdf or Google Docs place it, nor beside a row's number 1 in a table printed from a browser (R52-6; what can still
be joined stands under Known limits). (3) The installer: every container it starts asks for memory + swap one byte above its memory, which
systemd keeps through a daemon-reload and the kernel counts as no swap; its checks hold the web, the worker and the converter to that
number, and take release 5.1's equal one of the database alone, whose own cgroup they read. (4) ops/scan_customer.py, an operator's tool
that no container runs, reads a report's text objects one a line. With them tests and documents. The files are named in DELTAS-r52.md.

What does not move: every other file of the application itself (studio/, dictation/, cptstudio/, manage.py) and every file of deploy/, the
Dockerfile in it; every coding model, and what is asked of one; the installer's seven feature settings, its documents at once (8) and its
worker's memory (2560m); NO migration (studio stays at 0032_codinground_page_facts, dictation at 0007_choose_mode: release_r52.json
migrations.pending []); the client build (`customer-2026-12-19`, so no open page is told to reload) and every static file and template; no
route, job kind, run purpose, audit kind, state, reason or hold reason added; the page check's label and the date reads' own
(cptstudio-page-check@3: a stored check stands); the worker's stage kinds (`code, date`).

Revision to install: `092e31de84f3ada54b238f43632f6f0865da710e`, the merge commit on main of release 5.2's branch (#1603, fix/cpt-swap-limit-persists-20261222, at
the final head 5f799419c8a60d1145de551873ba2d9048c375a6, its tree the final head's on the install paths: REPOINT-r52.md). Release 5.1's installed
revision, the pair this act replaces: `e39a44bbe97e633dd1a12aa2467c91084ba92ea0` (installed 2026-12-22, D1297: image
cpt-studio:e39a44bbe97e = sha256:2d926a577f3353d9d592c7127a28794634635b7bdcbb2892889e0ac05405b20c, its web on
127.0.0.1:9150 behind STAGE_9150 since its own app's blue/green switch, 9151 -> 9150 at 18:12:12Z,
app-20261222T182233916150Z.json; read before app by pre_app_r52.sh: the running web's and worker's revision labels, the web on
127.0.0.1:9150; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r52-act-20261223), every phase through /home/claude/cpt-r52-act-20261222/release/act_r52.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261223-cpt-studio-release-5-2-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision 092e31de84f3ada54b238f43632f6f0865da710e --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r52.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r52.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r52.sh its
own four, a difference a bound stop): act_r52.sh 2f18433ccdbaeaa2, pre_app_r52.sh aedccc7440c15dcb, post_check_r52.sh
37a468f614bda953, baseline_r52.sh 779b4796d438dbff, baseline_compare_r52.py c58fbb2a319cf346,
baseline_diff_r52.sh 8dc5f33eb6d888dd, live_check_r52.py 1d63e0427a9294d7, access_report_r52.sh 87b6bf7c655d81c9,
and the reads made around the act, held_check_r52.sh cd21e79ed30c5760, main_diff_r52.sh b851bb042bdb4e8a and
switchback_read_r52.sh 922c01524434e548; release 5.1's baseline_r51.sh eb69e2d4c4394e0b, unchanged, run by
baseline_r52.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r52.sh and post_check_r52.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The
agent's flat file the live check reads is made by release 4.4's own script, run by its path and unchanged (RUNBOOK-r52.md
item 6): it stands in no binding paragraph of release 5.2 and is never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The revision's installer's seven literals - release 5.1's, unchanged: release_r52.json seven_settings; AUTO_ANSWER off,
so no D-F-45 line; neither check's effort given, each the coder's: a container or an installer that names
CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 5.1.)

Coding models before: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
(NO MODEL MOVES: the two lines hold the same nine. The line at install is the model of each coding send as the revision's
installer writes it (install.py CODING_MODELS) into the web, the worker and every one-shot but the image phase's own checks of
the image. The line before is release 5.1's own nine: what release 5.1's post-check read in its web and its worker
(2026-12-22, 18:23:08Z), and what a switch-back gives them again, read from release 5.1's own installer in git. By name:
CODER_MODEL is what a send with no name of its own would take; READER, CHECKER and QUOTE_CHECK are a document's own round,
QUOTE_CHECK the second reading of its quotes; SPECIALTY is the check that a document is the practice's own specialty; ANSWER is
the document search, which is off (AUTO_ANSWER); DATE is the bulk upload's date reads; ANESTHESIA is an anesthesia round's
reader, checker and quote check; ANSWERED is the reader and the checker of a round made after the practice answered a question
or corrected the date of service. Held: decl_precheck_r52.sh both lines to release_r52.json before the commit; act_r52.sh the
revision's own nine to the line at install at every phase, so a difference stops the act at its first preflight;
post_check_r52.sh app's receipt's coding_models and the web's and the worker's environment to the line at install after app
- a name missing, a name more or another model is an UNEXPECTED line.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 5.1's, unmoved: 8 documents at once, the installer's own INSTALLED_FIGURES, and the settings' 25 US dollars a
document; the revision's installer gives every container it starts the same, a switch-back's earlier pair too. Read from
release_r52.json coding_figures and held: pre_app_r52.sh to the running web's and worker's environment before app,
post_check_r52.sh to app's receipt's coding.figures and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354560`.
Worker memory at install: `memory=2684354560 memory_swap=2684354561`.
(The worker's memory is release 5.1's, 2560m (the lead's D1097), and the revision's installer keeps WORKER_LIMITS ('2560m', 256, '1g'). What
moves is the second number, memory + swap: one byte above the first instead of equal to it (R52-3). The kernel counts swap in whole pages,
so the worker still has none. derive_release_r52.py refuses any other pair, at M0 and at the repoint's --final. Held: pre_app_r52.sh the
running worker to the line before app, post_check_r52.sh the worker app starts to the line at install - with the web's, the converter's and
the database's own two numbers, in each of the four the cgroup's memory.swap.max 0 and, in all but the database, MemorySwapMax=1 in the
systemd unit -, decl_precheck_r52.sh both lines to release_r52.json.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by releases 4.3 to 5.1, unchanged here: app's line names both modes live again, so the
restarted pair keeps Dictation as it is. No "Dictation access at install:" line - release 5.2 runs no access act;
act_r52.sh and post_check_r52.sh refuse such a line. The workspaces with no Dictation switch row - every workspace whose
r46_access row reads none in the Baseline: five after release 5.1's act, a bariatrics-weight-loss, an orthopedic-surgery, a
gastroenterology, the eyes practice's and the anesthesia practice's - stay off: the owner's to ask for, unchanged here.)

The stages: STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` and
STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 5.1's, 5939fd71656a... and 994705fe8e61..., deploy/ unchanged since
release 5.1; quillmd-cpt holds STAGE_9150 before app, written by release 5.1's own app at its S3, 2026-12-22 18:12:12Z;
app's S3 writes STAGE_9151).

## The phases, in order (act_r52.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 5.1's on 9150).
2. `image` - the revision's image `cpt-studio:092e31de84f3`, built as the installer builds it, on baseline_diff_r52.sh's BASELINE PASS at
   most 900 s old. requirements.txt moved, so its requirements (pip) layer is BUILT ANEW at this phase - pip install against PyPI, WITH the
   network, no earlier layer serving it (BuildKit's COPY cache key is the file's bytes and mode, and no build of this requirements.txt from
   the installer's own 0644 context precedes the act; the rehearsal's own build extracts its context under umask 077, 0600, so it never
   warms the act's). What it installs is what requirements.txt pins, each package at one exact version; the file holds no hashes, so
   pre_app_r52.sh asks the image itself for the two versions before anything is switched. About 18 s for that layer: the
   rehearsal's r1 build, its PIP_LAYER_SECONDS line reading 'built'. A download that fails ends this phase alone: nothing of live has
   changed, and the phase is run again once the network answers, after a new preflight and a new BASELINE PASS at most 900 s old.
3. `converter` - the revision's converter (sealed, no network), replacing release 5.1's. After it, and before the next
   preflight, the lead's free token count of claude-opus-5-6 with the installed key (MODEL_ACCESS_RESULT's condition; no
   phase, nothing generated, nothing written).
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r52.sh, not a phase - PRE-APP PASS: NO migration pending; the image's own pypdf 7.4.2 and sqlparse 0.6.1, and three made-up
   pages read there as they were drawn, one by the page check and all by the date reading; the database's limit as DB_LIMIT_ACT left it; the
   serving pair release 5.1's, its coding figures and its worker's memory the lines before; no job queued or running and no send in flight)
   then `app` - `--coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live
   --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (applies nothing), the blue/green switch 9150 ->
   9151, the new pair given the nine coding models of the line above beside release 5.1's seven feature settings, 8 documents at once and
   its worker the 2560m cap, the stored states recomputed (none expected to change).
6. `verify` - read-only, holding app's availability gate.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase, and no db phase: the database's limit was
set before, by a ruled act of its own (DB_LIMIT_ACT). No phase before `app` touches the web, the worker or the database. `converter`
replaces the container that turns a Word file into a PDF; a conversion asked for in those few seconds fails as busy and can be retried
(ops/INSTALL.md).

## What the owner and members see after the install

**Nothing changes for a person** (R52-4). No page, word, button, code, status, price or report moves, and an open page goes on working (the
client build stays customer-2026-12-19): nobody has to reload. A document coded before the install is not read again: its page check, its
quotes and its reports stand.

**What was compared.** Release 5.1 and release 5.2 read the same 8,097 test PDFs, each with its own code and its own pypdf (R52-1). On 615
of the 616 that were not built to break a reader the page check found the same facts; the last is a locked file that neither can open, and
release 5.2 says that it is password-protected. Of the 4,830 passages with a date that an independent reader finds in those 616, both
releases find the same ones.

**A damaged PDF, or one built to break a reader, is the exception**: of the 7,481 such test files 7,254 read the same. In the others, 144
pages that release 5.1 read could not be looked at, and 78 the other way round; besides, 45 whole files that it read are unreadable now, and
9 that were unreadable are read. In these files no page that both read lost a warning. What a member then meets is what release 5.1 already
does: the document says that its pages could not be looked at, with their numbers only where other pages of the same file were read, and a
ready code with no quote matched to the file, which may rest on one of them, waits for a person.

**A specially made PDF** could cost one refused page check before, in its bounded child, each time it was coded, and its ready codes with no
matched quote waited for a person. By the notice, pypdf from 7.2.0 no longer takes much memory on it; the bounds stay.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new (GET and HEAD, the GI
  agent's own sign-in and sign-out).
- After install, on the owner's funded Anthropic account, billing off: no request to a model moves, so a document costs what it did. A
  document's ceiling stays 25 US dollars.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  its ACT_MINUTES line: r1's build time, its pip layer built in it (PIP_LAYER_SECONDS), plus the converter,
  the pre-app reads, app and verify; never the rehearsal's warm rebuild). On live, release 5.1's phases took 12 min 34 s from the image's
  start to verify's end, ten of them app's wait for the old web's connections, which ran to its bound of 600 s (D1297).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 1918 of 1918 passed; summary sha256 bf8585c21301d5a3` - the whole runner at the revision: tests/run_tests.sh 092e31de84f3ada54b238f43632f6f0865da710e /opt/meddoc-pro/.worktrees/cpt-r52-read-20261222, after the repoint's --apply (REPOINT-RECORD-20261222T230721Z.md) and derive/sha_list_r52.py; and the whole mutation batch at the revision, tests/run_mutants.sh in 13 parts at once (--only, every id in exactly one part, the test database's part after run_tests.sh had ended): 264 of 264 breakages caught by their own check, each restored sha256-equal, their 37 unbroken controls passed, every file of the package unchanged by each part (lead/proof/prove.py, sha256 4945ae514d486dc0; /home/claude/cpt-r52-act-20261222/lead/proof/092e31de84f3/result.json, sha256 71c6a7c9ca6b6061; /home/claude/cpt-r52-act-20261222/lead/proof/092e31de84f3/console.log, sha256 45688a9ffca0916f). For 092e31de84f3
- CANDIDATE_TREE: main_diff_r52.sh with the revision 092e31de84f3 against itself: the line after `diff rc` 0 (console /home/claude/cpt-r52-act-20261222/release/act/main-diff-r52-20261222T230738Z.console, sha256 38e88d8efd92b122) - an identity by design: the candidate (act_r52.sh's, release_r52.json's and derive_r52.py's) is since repoint_r52.py's move (REPOINT-RECORD-20261222T230721Z.md) the revision itself, whose tree a107cc93ea30bc4dd044e9b6eed176de59eb76a0 is the pull request's final head's, 5f799419c8a60d1145de551873ba2d9048c375a6; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r52.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the whole suite as CI runs it, on the revision's own tree: the pull request's cpt-studio run 51187865792 checked out 3a7d687b27a2b5a5a4af9c433be1cca7d9752a0f, GitHub's test merge of its head 5f799419c8a6 into main, whose tree a107cc93ea30bc4dd044e9b6eed176de59eb76a0 is the revision's; main's own run on the revision still went at this fill, and is read to completed/success before the act's first phase (CI_CITATION). Success: the Django suite - Ran 6588, OK (skipped=31); identity - Ran 30, OK; the release 3 list - Ran 438, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1542, OK (skipped=29); verification - Ran 59, OK; ops/test_walk.cjs 126 passed of 140, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r52-act-20261222/lead/ci/cpt-studio-5f799419c8a60d1145de551873ba2d9048c375a6.log, sha256 f5ec5a8c289898ef). CI skips every browser test (BROWSER_GATE). Read after the merge, a limit beyond those named below: 336 pages printed from Chrome in 7 fonts of this server, 11 to 16 px, a line of text or a table whose cells stand 0 to 2 px apart, by release 5.1 and by the revision. In plain and slanted type (168 pages) the revision finds a date the page does not hold on 2 pages more (24 of the 126 tight tables, release 5.1 on 22): the one font IPAGothic at 11 px with cells 1 px apart, where a row's number runs into the date beside it in the laid-out text; no right quote is lost. In bold that Chrome makes itself for a font without one (168 pages) release 5.1 reads the letters apart and finds all the right dates of 12 of 126 tight tables and a wrong one on 0; the revision reads such type as it reads plain type, 68 and 24; and in IPAGothic at 16 px a line's right quotes are not found on 2 pages. 168 more pages, a date right behind a word and a space, 9 to 20 px, plain and in bold that Chrome makes itself: release 5.1 finds every date and no shortened one; the revision does too on the 84 plain pages and on 78 of the 84 bold ones, and on the other 6, IPAGothic again, 12/14/2026 is not found and 2/14/2026 is (/home/claude/cpt-r53-20261222/synth2/live.json dbd23b1b2da44120, r52.json 68ba9f0330581de8). This text is only the guard behind the reads the AI makes of a bulk document: a date settles with no person only where two of them gave that same date. The repair is written and tested and comes with the next release; it does not hold this one back (/home/claude/cpt-r53-20261222/synth/live.json dc4c3bcf30220cca, M.json 27ea90827a71bf30)
- BROWSER_GATE: run, not carried, though no page file moves: here, on the clean head 5f799419c8a6 and with release 5.2's two libraries, 2026-12-22T22:35:17Z to 2026-12-22T23:14:26Z: the 13 Chromium modules with Playwright, 45 pieces, each its own process and database, 6 at a time: 114 tests, all OK, none skipped (test_lists 64, test_session_news 5, test_dictation_walk 3, test_dictation_page_browser 33, test_ax_browser 1, test_bulk_layout_browser 1, test_d820_browser 1, test_empty_box_browser 1, test_hold_browser 1, test_redraw_browser 1, test_room_browser 1, test_stall_browser 1, test_place_browser 1; /home/claude/cpt-r52-20261222/logs/browser-e/RESULT.txt, sha256 bf17958ee34192ce); ops/test_walk.cjs with Playwright 183 of 183, none skipped, and the page tests 1128 of 1128 in five files (/home/claude/cpt-r52-20261222/logs/browser-e/js-test_walk.log, sha256 07770312e9b045d5; js-app.test.log, sha256 5ee75733f77dd9ff; js-billing.test.log, sha256 5db5dda73bd1b9cd; js-bulk.test.log, sha256 5e9ce2b3722f63d1; js-dictation.test.log, sha256 83609e35c865ba98; js-main_parity.test.log, sha256 faf1b10724e9c406). All 45 passed at the first time. The revision's cpt-studio/ is that head's, file for file (git diff --name-only 5f799419c8a6 092e31de84f3 -- cpt-studio is empty at this fill). As CI runs the walk, without Playwright: 126 passed of 140, 14 skipped (/home/claude/cpt-r52-act-20261222/lead/ci/cpt-studio-5f799419c8a60d1145de551873ba2d9048c375a6.log, sha256 f5ec5a8c289898ef) (no page file moves; the browser tests were run all the same, on this release's own code with its two
  libraries: none of release 5.1's is carried for them)
- CI_CITATION: read 2026-12-23T01:05:55Z by full SHA (092e31de84f3ada54b238f43632f6f0865da710e; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r52-act-20261222/lead/ci/main-reading-20261223T010554Z.txt, sha256 99b025630c439551): CI (push) run 51193579121 (2026-12-22T23:05:30Z to 2026-12-22T23:36:15Z, attempt 1); secrets-scan (push) run 51193579419 (2026-12-22T23:05:30Z to 2026-12-22T23:06:07Z, attempt 1) - each completed/success on that SHA; cpt-studio (push) run 51193579014 on that SHA still going at this reading (from 2026-12-22T23:05:30Z): NOT YET A PASS. The merge commit's tree is a107cc93ea30bc4dd044e9b6eed176de59eb76a0 (git, at this fill), the very tree the pull request's three runs ran on: GitHub's own test merge 3a7d687b27a2b5a5a4af9c433be1cca7d9752a0f of the head 5f799419c8a6 into main 97f3cd727ba4, named by each run's checkout (/home/claude/cpt-r52-act-20261222/lead/merge/tested); cpt-studio passed on it (below), and main's own run is read to completed/success before the act's first phase, or the act waits (DECISIONS D1262 point 2, release 5.1's rule kept; its reading goes into the act's report). The pull request #1603's runs at its final head 5f799419c8a60d1145de551873ba2d9048c375a6, read 2026-12-23T00:49:01Z by full SHA and by branch (/home/claude/cpt-r52-act-20261222/lead/ci/pr-reading-20261223T004900Z.txt, sha256 91569f0690458d46): CI (pull_request) run 51187865773 (2026-12-22T22:35:14Z to 2026-12-22T23:04:39Z, attempt 1); cpt-studio (pull_request) run 51187865792 (2026-12-22T22:35:14Z to 2026-12-23T00:48:51Z, attempt 1); secrets-scan (pull_request) run 51187865662 (2026-12-22T22:35:14Z to 2026-12-22T22:36:07Z, attempt 1) - each completed/success; the required checks before the merge of 2026-12-22T23:05:27Z, cpt-studio after it (DECISIONS D1266 point 3 and D1280)
- REHEARSAL_RESULT: PASS - `rehearsal_r52.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r52-act-20261222/rehearsal-1; the lead's run; r1 built as cpt-r52-test:092e31de84f3 from 092e31de84f3ada54b238f43632f6f0865da710e, r0 as cpt-r52-test:e39a44bbe97e from release 5.1) after its selftest (23:07:44Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 23:07:44Z, its verdict at 23:13:32Z: REHEARSAL PASS - every GATE line of both logs a PASS, 70 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 13, forward 22, bulk 8, back 15, again 12 gates passed, 0 failed; the load lines m 14, s 94, b 118 and f 216, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 5.1 served with the same nine, its own (D1273); no model moves; PIP_LAYER_SECONDS 092e31de84f3: 18 built; IMAGE_BUILD_TIME 092e31de84f3: docker build 25.2 s; ACT_MINUTES 2 (72 s, measured on the test copy: image 25.2 s - r1's build, its pip layer built anew with the network -, PIP_LAYER_SECONDS 0 s added (r1's pip layer: 18 built); the teardown at 23:13:34Z (the images cpt-r52-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 684fc84eda2270f8 and harness/logs/rh.log sha256 9f5d50e59b9669a5
- PAID_CHECKS_RESULT: none is needed: no request to a model moves (PAID-CHECKS.md).
- MODEL_ACCESS_RESULT: read with the INSTALLED key itself, inside release 5.1's act: the app's own free token count naming claude-opus-5-6, in a throwaway container of release 5.1's image, answered COUNTED at 2026-12-22T18:11:24Z (/home/claude/cpt-r51-act-20261222/release/act/model-access-20261222T181120Z.txt, sha256 68af3257bee93138). No key was copied or rotated since: no receipt of a secrets phase is later than that reading (the names of the install receipts, read at this fill), and this act runs none. What that does not say is that the account still may at the hour of this act: so the same free count is made again inside the act, after image and converter and before app, in a container of the revision's image (no document, nothing generated, nothing billed); an unanswered count is made again; refused, or never answered, app does not run. The owner was told of it (OWNER_TOLD). For the revision 092e31de84f3 (what is known at the commit of the live key's account and claude-opus-5-6.
  **The act has its own condition beside it, before app: one free token count naming claude-opus-5-6, made with the
  installed key and answered**, as release 5.1's act made it (RUNBOOK-r52.md item 11.3). No model moves here; the count shows,
  minutes before the switch, that the installed key still answers and has credit. Refused or not made, app does not run)
- DB_LIMIT_ACT: a ruled act of its own, before this declaration (docs/foundation/mutations/20261222-cpt-studio-db-no-swap-one-byte.md, `0a5531c49bf5`, 2026-12-22T20:05:35+00:00; /home/claude/cpt-r52-act-20261222/lead/swap/act-20261222T200555Z.log, sha256 bcfd073c61be5971): `docker update --memory 512m --memory-swap 536870913 cpt-studio-db`, 2026-12-22T20:05:59Z to 2026-12-22T20:06:05Z, exit 0, no restart; docker's Memory and MemorySwap 536870912 536870912 -> 536870912 536870913, the cgroup's memory.swap.max max -> 0, and the container's systemd unit, which held no swap limit, holds MemorySwapMax=1, so a daemon-reload puts the same limit back; read again at this fill (2026-12-22T23:51:45Z): 536870913, 0 and MemorySwapMax=1
- HELD_CHECK_RESULT: held_check_r52.sh e39a44bbe97e633dd1a12aa2467c91084ba92ea0 092e31de84f3ada54b238f43632f6f0865da710e, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-r52-read-20261222, as lead/after_merge.sh reads gives it; held_check_r52.sh cd21e79ed30c5760; its output /home/claude/cpt-r52-act-20261222/release/act/held-check-092e31de84f3-20261222T230734Z.txt, sha256 b3811a6738c45462, 63 lines, its stderr empty), its last line `possibly held: 6`: first-parent merges #1603 #1601 #1602; 8 runtime files (6 under cpt-studio/, the others: .github/workflows/test.yml, rebuild/requirements.txt: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 81 files; 58 declarations and reports naming a runtime file of the range - 8 report(s) (not held by kind) and 44 declarations, each with every named revision an ancestor of the running revision, and 6 READ IT lines, each judged by name and NOT HELD: docs/foundation/deploys/20260904-180fb3c9.md (an executed deploy of the retired Next.js application, its revision an ancestor of the running one; it names of this range the CI workflow file alone, which no image holds); docs/foundation/deploys/20260912-d5b1380e.md (an executed deploy of the retired Next.js application, its revision an ancestor of the running one; it names of this range the CI workflow file alone, which no image holds); docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done); docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md (a database swap-limit restore, done). This range's own change to the installer is how the no-swap limit is asked for, what the three restores put back by hand (R52-3): it overtakes nothing; no POSSIBLY HELD line
- MAIN_DIFF (reading 1): main_diff_r52.sh /opt/meddoc-pro/.worktrees/cpt-r52-read-20261222 092e31de84f3ada54b238f43632f6f0865da710e origin/main --fetch at 2026-12-23T01:06:08Z: fetch rc 0, origin/main b5db60307e3cd91a1d3147adb4d1fc905c296345, the line after `diff rc` 0 (console /home/claude/cpt-r52-act-20261222/release/act/main-diff-r52-20261223T010608Z.console, sha256 7248a0ce34ab3826)
- OWNER_TOLD: 2026-12-23T00:49:48Z (line 56042 of the session's transcript, the last message of its turn, 3662 characters, sha256 ef2a89811950c553d7425cc18559fe52009fee9440b013fb72fbc50ec3916d3c, its text kept at /home/claude/cpt-r52-act-20261222/lead/told/told-1.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 56042, 2026-12-23T00:49:48Z) in the transcript read through line 56128 at this fill (the reader positive-controlled: from line 1 it reads the owner's 3 messages of the session)

## Baseline (read-only, `2026-12-23T01:06:06Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r52.sh are binding)

baseline_r52.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r52.sh, baseline_diff_r52.sh and
post_check_r52.sh hold the declared baseline file to this block byte for byte). Its chain, release 5.1's baseline_r51.sh at
its pin and the chain under it, and baseline_r52.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max
0 and memory.max 536870912, exit 0), and its db_hostconfig row holds the database's numbers as DB_LIMIT_ACT left them (memory 536870912,
memory_swap 536870913), which pre_app_r52.sh requires:

    read_at 2026-12-23T01:06:06Z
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
    login_attempts 271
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
    last_audit coding.round_done 2026-12-22T17:06:13Z 28793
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
    r1_table studio_accessrecord 1305
    r1_table studio_accessrecordrepeat 93
    r1_table studio_securityevent 44068
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 29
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
    table_rows studio_accessrecord 1305
    table_bytes studio_encounter 311296
    table_bytes studio_providerrun 20054016
    table_bytes studio_codinground 2318336
    table_bytes studio_accessrecord 1630208
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-22T19:17:26Z
    last_maintenance_weekly 2026-12-16T19:06:08Z
    web_db_connections 4
    web_db_connection_ages 2630,2600,2569,2357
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
    r42_table dictation_dictationaccess 5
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
    r42_access anesthesia none
    r42_access bariatrics-weight-loss none
    r42_access bariatrics-weight-loss on
    r42_access gastroenterology none
    r42_access gastroenterology on
    r42_access neurosurgery on
    r42_access ophthalmology-eyes none
    r42_access orthopedic-surgery none
    r42_access orthopedic-surgery on
    r42_access vascular-surgery-vein on
    r42_security_events dictation.sweep 43987
    r42_security_events dictation.access_set 5
    r42_app_role_super cptstudio t
    r42_indexes dictation 61
    r42_indexes_invalid dictation 0
    r43_jobs_date 3
    r43_runs_date 8
    r43_bulk_documents 3
    r43_bulk_states 0
    r43_bulk_events 12
    r43_bulk_rate 1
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
    r46_access 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde none
    r46_access 187a392d-29a7-4852-850d-16b61a2eba13 on
    r46_access 22d897fa-f6b7-4ebf-80ec-d33ba181b236 none
    r46_access 49680997-2a2e-450b-8140-5109105f95bc on
    r46_access a2ce9b87-5a80-46fa-89f7-8eb30b18e527 none
    r46_access a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d on
    r46_access ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8 on
    r46_access c19e918c-e640-4a8d-b11a-c27723bc861d on
    r46_access d5b0242e-83cc-44dd-b2c7-d7c3f10996aa none
    r46_access ff9fa40e-fcc2-40b2-87d0-ee74f24089c5 none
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
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-18T06:58:43.560974347Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r52.sh holds it before app
and post_check_r52.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:092e31de84f3, pypdf 7.4.2 and sqlparse
  0.6.1 in it; converter replaces release 5.1's converter with the revision's image, its memory release 5.1's (1610612736 bytes) and its
  memory + swap one byte above it.
- app: the migrate applies nothing - no row of the database moves (no table, column, content type, permission, index or
  beat row; the stored states recomputed, none changed; no export made; no stored page check, reading or status touched); the
  containers web and worker replaced 9150 -> 9151, each given the nine names of "Coding models at install:" beside release 5.1's
  seven feature settings, and nothing moved in either environment but CPT_STUDIO_RELEASE_SHA, the image's own, which names the
  revision (CPT_STUDIO_CONCURRENT_DOCUMENTS 8 and CPT_STUDIO_DOCUMENT_CEILING_USD 25 as before); docker's memory + swap of each one
  byte above its memory, where release 5.1's two numbers are equal - the web 1073741824 and 1073741825, the worker 2684354560 and
  2684354561 - and memory.swap.max 0 in each one's own cgroup; every other limit of either container release 5.1's; quillmd-cpt's
  upstream to 9151 (STAGE_9151); release 5.1's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads - written after the
  post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r52.py's list, which pre_app_r52.sh,
baseline_diff_r52.sh and post_check_r52.sh all carry - are not compared by number; post_check_r52.sh alone sets aside
r4_table studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r52.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r52.sh judges every sweep since the Baseline reading by its content (its
standing counts one set throughout, every other count 0). Release 4.3's r43_bulk_rate - the bulk upload's rate windows -
falls with no member's use when the daily maintenance removes the windows older than a day, so baseline_compare_r52.py
before app and post_check_r52.sh after it take it as a count that may only fall (a rise DIFFERS). Release 5.2 declares no
row (it adds no migration, imports no reference data and provisions nothing), so every other row of the reading is
unchanged - the studio migrations (32, 0032_codinground_page_facts last), release 4.2's dictation rows (content types 17,
permissions 68, the indexes as read), release 4.3's other five bulk rows, release 4.4's rows, release 4.5's rows (the count of
stored page checks among them), release 4.6's rows (every workspace's Dictation switch row and category, workspace by workspace -
r46_access and r46_workspace; the eyes accounts' password rows), release 4.8's rows (the anesthesia accounts' password rows and
every other account's digest - r48_password_*), the reference sources and their facts (10 and 81,792 after release 4.8's act) -
and the clinical counts - encounters, documents, rounds, runs, answers, decisions, exports, dictations - identical, and the
members and accounts as before (a password changed in the window is a finding).

## After the install: the live check (ordinary use, not a phase)

After post_check_r52.sh ends `post-check exit 0`: `live_check_r52.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 5.1's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk, read
first as the agent and held to that count; the review dialog's hidden page paragraph; release 4.6's plain page words, its
upload name rule and the shell's accept list; release 4.7's quote check words; release 4.8's anesthesia words; and release 5.1's,
the sentence beside a mark that the second reading placed) - every word cut from the revision's own app.js,
never retyped. Release 5.2 has no row of its own there. /api/session with the revision's client header (customer-2026-12-19) 200
and release 4.7's (customer-2026-12-18) 409 client_outdated: the client build does not move, so a page of release 5.1 left
open goes on working. The shell names the revision's hashed app.js and styles.css, with billing.js, bulk.js and
bulk.css, and the revision's hashed dictation.js and dictation.css are read by their URLs - HEAD, signed out: no page the agent
may open names them - each 200 and immutable, all by release 5.1's own names (app.js 6754fcd273ad, styles.css 100ec5fa47e4, dictation.js 2b4f351fcbc5, dictation.css 44daf502d3e1, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f - none moved, each release 5.1's own; each the md5 (first 12) of the revision's blob, recomputed at this fill). The live
check opens no document and sends nothing new as the GI agent: no route was added, and the GI agent sends no POST but its own
sign-in and sign-out. It does not see a coding model, a library or a limit: the post-check reads those, in app's receipt and in the
containers themselves. No live walk is planned: nothing a person sees moves, so a walk would show nothing of this release; what stands for
it is the branch's browser tests (BROWSER_GATE) and the comparison of the two readers (R52-1), never a real doctor's visit (AGENTS.md:
production verification); no account the lead can sign in with on live may dictate
(release 4.4's act report; D689). The post-check log it takes is the newest post-check-r52-<stamp>.log in act/ (release
4.6's review, R3: a later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r52-act-20261222/release/live_check_r52.py --tree
<act>/cpt-studio --revision 092e31de84f3ada54b238f43632f6f0865da710e --mode live --agent-credentials <the GI agent's flat file> --post-check-log
<the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r52.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 5.1 printed them
(no route added); any 5xx of the new web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; every account's password hash, membership and workspace; the
studio and dictation migrations; release 4.2's dictation tables, their rows and every workspace's switch row; release
4.3's bulk rows; release 4.4's, release 4.5's, release 4.6's and release 4.8's rows; every reference source and its facts;
the stored codes, statuses, quotes, citations, page checks, reports and exports (no export made, no stored PDF made again at
install); the seven feature settings; the nine coding models; the coding figures; the client build and every static file; the speech
key's copy and the coder's copy (unrotated; read only by
the application's own loaders: app's two checks of their form, the worker, and the one free token count); every variable of
the web's and the worker's environment but CPT_STUDIO_RELEASE_SHA, the image's own - no name added and none taken out; every limit
of the web, the worker and the converter but the one byte of memory + swap; nginx's quillmd vhost and every co-tenant; the database
container, its two numbers and its limit among them; /etc/cpt-studio/; release 5.1's image
(kept: the switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; the free token count of claude-opus-5-6 with the
installed key answered, and PRE-APP PASS, before app (no migration pending; the image's own two versions and its reading of the three
made-up pages; the database's numbers 536870912 and 536870913 with memory.swap.max 0; release 5.1's pair on 9150 with 8 documents at once
and its worker the declared memory before, no job queued or running, release 4.6's and 4.8's rows as their use left them); verify ok;
post-check exit 0 (no row moved but the set-aside ones; THE NINE CODING MODELS as declared in app's receipt and in both containers, none
missing, none more; the seven feature settings in the receipt and both containers and neither check's effort; the coding figures 8 and 25;
pypdf 7.4.2 and sqlparse 0.6.1 in the web and in the worker themselves; the web's, the worker's and the converter's two numbers one byte
apart, memory.swap.max 0 in each one's cgroup and MemorySwapMax=1 in each one's systemd unit, which a daemon-reload of the host puts back;
every workspace's switch row as before; release 5.1's pair replaced 9150 -> 9151); live check exit 0; the access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 5.1's pair serves throughout; the new converter speaks the converter's protocol -
  release 5.1's worker takes any CPT Studio converter that runs: install.py converter_problem with no revision). The database keeps its
  number, which release 5.1's pair runs on as it did.
- From app on: `act_r52.sh switch-back` to release 5.1's kept pair, its web on 127.0.0.1:9150 (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`), after switchback_read_r52.sh and a recorded
  decision; quillmd-cpt back to STAGE_9150. Nothing of the database is undone - there is no migration, and release 5.1 reads every row
  release 5.2 writes. Its limits, the ones a person would meet told to the owner before the commit:
  1. release 5.1's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer) - Dictation Studio shows, nothing is
     transcribed or written, until a forward install; Try again and Write it again fail unavailable with nothing sent; it
     codes 8 documents at once and runs its worker under 2560m, as before;
  2. an unknown coding run touched since app refuses it until the owner reconciles on admin.quillmd.com (release 4.2's
     limit, kept); an unknown read of the specialty check or of the quote check does not. Release 5.1 runs the date stage, so
     a batch waiting for its date never refuses it;
  3. NO MODEL MOVES BACK, because none moved. The switch-back gives release 5.1's web and worker the line "Coding models before"
     above, release 5.1's own nine read from its own installer in git - refused before anything starts if they cannot be read -,
     and its receipt records them (`coding_models`): the same nine as the line at install. So it is no way back from
     claude-opus-5-6, which both releases ask for the same sends;
  4. every document queued for coding, or still in its specialty check, stops: the switch-back's close ends its round, and it goes on only
     by a person's Resume, or by Try again where a reading of it had failed. One whose coding reads have begun is finished first - the
     switch-back waits for the worker, up to 60 minutes - and keeps its codes; on a scan its quotes are then not read again, so the ready
     codes that rest on them wait for a person. A document of a bulk upload still waiting for its date of service is not stopped: release
     5.1's worker reads the date and codes it by itself. What a resumed round has paid for is kept: the specialty check's reads, a second
     reading of its quotes, and a first reading, whose second goes to the model that made the first (R49-4). That second reading of its
     quotes may be asked once more where release 5.1 finds a picture on a page that release 5.2 could not look at. Try again starts a new
     round, which reads the document again, under either release;
  5. THE TWO LIBRARIES GO BACK WITH THE IMAGE. Release 5.1's image holds pypdf 6.21.4 and sqlparse 0.6.0, so both notices apply to it again
     until a forward install. What each can cost there is what was wrong before (above): the first, one refused page check each time such a
     file is coded, its ready codes with no matched quote waiting for a person; the second, nothing;
  6. NOTHING STORED READS OTHERWISE. What moved is how a PDF is read, not how a stored record is, so release 5.1 reads every code, quote,
     reading, box, note, page check, report and decision as release 5.2 does, and looks for a paid answer by the same words. A page that
     release 5.2's check said could not be looked at keeps that stored result, until its document is coded again; a file that is no PDF, is
     locked or cannot be read at all keeps it even then, under either release. A page checked after the switch-back is read by pypdf 6.21.4
     and release 5.1's own code again: the same facts for an ordinary file, not always for a damaged one, and of a page that release 5.2
     says could not be looked at it can say checked; no anesthesia practice closed, no page told to reload (one client build on both sides).
     switchback_read_r52.sh lists the runs and rounds of limits 2 and 4 by id before the decision.
- The no-swap limit stays through a switch-back: this release's installer makes it, so release 5.1's web and worker are started with the one
  byte too, and the database keeps its number. The switch-back itself reads no number and no cgroup of the database, so a reset of that
  limit does not hold it up: the limit is restored afterwards. Release 5.1's OWN installer, like every earlier one, takes equal numbers
  alone, so it finds fault with what this release's set although nothing is wrong with it: its `verify` refuses the database and the
  containers, and its `db` phase puts the equal numbers back on a database that has run 7 days and whose peak use is under 80% of its limit,
  which the host's next daemon-reload lifts; at 80% or more it refuses, and a younger one's number it leaves and says why (ops/INSTALL.md;
  RUNBOOK-r52.md item 12 says what to do if it has to run).
- An app that did not end exit 0, or whose log has no exit line: its receipt first, then ops/INSTALL.md's Recovery notes for the
  state it names - a new pair that already serves is kept and app run again; rollback-app, by hand through the door, only for
  the layouts named there, the database judged row by row first (RUNBOOK-r52.md item 12).

## Known limits

- **A damaged PDF can read otherwise, in both directions** (above: 144 pages against 78, on files built to break a reader). The comparison
  was made on test files, none a real doctor's document. A code whose words the coding service matched to the file stays ready whatever page
  they are on (release 5.1's R51-6 holds the others); the document's own warning says that its pages could not be looked at, and gives their
  numbers only where other pages of the same file were read. On a scanned page that release 5.2 cannot look at, a code can again be ready
  with the fax line shown as its quote, as before release 5.1; the document's own warning is all that says so. A part that cannot be read
  and that may cover less than a quarter of its page, together with others like it, is left out without a word, as in release 5.1. A page
  whose compressed content breaks off is read as far as it goes, which is what a viewer shows; of some such pages release 5.1 said that it
  could not look at them. In one of 121,500 copies that a reviewer damaged at random, two damages at once hid an object of the page, and the
  page was "checked" without release 5.1's warning.
- **Some shapes that a reviewer built by hand are "checked" although a person sees more**: after an update of the file, an object table with
  an odd line, or with a reference where a number belongs (an older state of the page is read, or nothing); a part of a page that cannot be
  read and whose kind or place is written in an unusual way; a picture whose kind is given by a reference; an empty inline picture. On most
  of them release 5.1 gave its warning or could not look at the page, and it has holes of some of these kinds in other spellings. No program
  is known to write one, and none of 1,814 ordinary files has one (the 616 of the comparison and 1,198 made for this with eight programs). A
  small change of its own is to close them after this install.
- **Three rare forms of a page now count as "could not be looked at"**, where release 5.1 read them: a page whose own content uses a short
  filter name (/Fl, /AHx, /A85, /LZW, /RL: the standard allows these in inline images only); one with a font map of some 39,000 to 65,000
  entries or more, by the way it is written; and one whose embedded Type 1 font program has a glyph name that is no UTF-8. None of the 1,814
  ordinary files is of such a form; the largest of their 1,440 font maps has 85 entries. The bulk upload's date check has no text of such a
  page either, so its date may need a third read or a person. A part of a page in one of these forms that may cover less than a quarter of
  it is now left out without a word, where release 5.1 read it: so a warning release 5.1 gave because of that part, such as the one for
  hidden text, is not given.
- **The text of a page breaks its lines and words at other places** since pypdf 7.2.0, which its notes do not say. For the date reading
  pypdf is made to do two things as version 6 did (above): of 2,403 pages of the ordinary PDFs, 2,095 part into words exactly as in release
  5.1, 1,890 without that. For the rest, both of the application's readers fold or skip white space. In the text the bulk upload's date
  reads are checked against, a passage is found a little more often than before (412,604 of the 469,284 that an independent reader gives,
  against 408,844: 3,783 in the new text alone, 23 in the old alone); a passage with a date, alone or with up to three words before it, in
  both or in neither. So now and then a date whose quoted words are longer can settle by itself where a third read, or a person, was asked
  before because they were not found, and more rarely the other way round.
- **Two pieces of text that a page draws apart can still be read as one**, as in release 5.1: where the second starts less than about half a
  space after the first ended (up to 3 pt in fixed-width type of 11 pt that has a space), where the right one is drawn before the left, or
  where a small line follows close under a large title. New, and seen on made-up pages alone, are the right one drawn first with extra
  letter or word spacing; letter-spaced pieces less than about a seventh of the type's size apart; in a bitmap font (Type3), a gap under
  about a seventh of the type's size, or a wider one with letter spacing; and, in the laid-out text alone (the second of the two texts a
  quote is looked up in), a gap of about a tenth of the type's size, 1.0 to 1.3 pt in 10 pt type, inside one text object, in an embedded
  font that has no space and gives a default width below its letters' average, as Ghostscript writes such fonts, or up to 2.8 pt where such
  a font says that all its signs have one width. On a reviewer's 4,212 made-up pages no right quote is newly refused, 142 that the page does
  not hold are no longer found, and 20 such are newly found, all 20 with extra spacing. On 1,162 pages printed from Chrome, tables in
  fixed-width type among them, no quote that the page does not hold is newly found, and no right one is newly refused; nor on 581 of a
  reviewer's Chrome tables written again by cairo.
- **That the limit outlives a real daemon-reload has been seen on the database, not yet on the web, the worker or the converter**. At the
  host's daemon-reload of 2026-12-22, 20:42:25Z, the database, which had its one byte since 20:06Z that day, kept memory.swap.max 0, and so
  did the two test containers with the byte; the one with equal numbers read max
  (/home/claude/cpt-r52-act-20261222/lead/swap/reload-20261222T204225Z.txt). The other three get the same form of the limit at this act, and
  post_check_r52.sh reads in the systemd unit of each the line a reload puts back, MemorySwapMax=1. They are read again after the host's
  next one. Were the database's lifted all the same, every reading of the baseline would say so (SWAP RESET).
- **What already stood in the swap file stays there** until it is used or its container is replaced: 5,689,344 bytes of the database's
  memory when its limit was set. The web, the worker and the converter are replaced by this act.
- **The older QuillMD application keeps pypdf 6.21.4** (R52-2), with the advisory set aside by name in its audit: it opens an uploaded PDF
  only in a worker held to 512 MiB and 12 seconds of processor time. This act builds and installs nothing of it.
- **A document in line at the switch goes on under this release.** pre_app_r52.sh requires no job queued or running, so this is a
  document sent in the minutes between its reading and the switch, against the stay-off. What it has paid for is kept: no request moved.
- **The live key's access to claude-opus-5-6** was read by release 5.1's act on 2026-12-22 at 18:11:24Z, answered. It is read once more
  before app because the read is free and what it guards is every practice: were the account refused the model or out of credit, coding
  would stop everywhere, and a switch-back would not help, because release 5.1 asks the same model. No script of the package makes the
  count or would say it was not made.
- **Release 5.1's limits on how documents are coded still stand**, all but one: a page of which a quarter or more was passed over without an
  error no longer counts as looked at (R52-5). They are in its own declaration
  (docs/foundation/mutations/20261222-cpt-studio-release-5-1-install.md). Among them: every paid test was made on made-up documents, one run
  each, and no real doctor's document was tried; the bulk upload's date reads and the document search stay on claude-fable-5-2, because
  nobody has tested them on claude-opus-5-6; a scan with words typed inside its pages, such as an electronic signature, can still show those
  words as a quote; and the box on a scanned page is the second reading's own word.
- **The switch-back** is read in both installers' code and rehearsed on a test copy where nothing is coded. It was never made on the
  live host with this pair.

## What is not claimed

- That CPT Studio's libraries have no other fault: the dependency audit names none it knows of on the day of SUITE_RESULT's run, but the
  one set aside by name (Pillow's ImageMath, CVE-2026-137940: nothing here imports it, and no release fixes it yet).
- That any code is better or worse for this release: how codes are made does not move.
- That every damaged PDF reads as it did: the numbers above say how many pages and files did not.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so.
- That the live check exercises a coding round or an uploaded PDF, or that any check of this act does: the three made-up pages of
  pre_app_r52.sh are read in a container of their own, from the image, with no network.

## Stop conditions

Release 5.1's: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act under this declaration (After a PRE-APP STOP) -
among them the image's pypdf or sqlparse at another version, a made-up page read otherwise than drawn, and the database's two numbers other
than 536870912 and 536870913; a coding model missing, extra or other than the declared line stops the act at its first preflight when the
revision's installer holds it, and is an UNEXPECTED line of the post-check when app's receipt or either container does; the free token count
of claude-opus-5-6 with the installed key refused, or not made, stops the act before app; an UNEXPECTED line or any exit but 0 in the
post-check or the live check keeps the QUIET-HOLD and the stay-off until judged (a systemd unit without MemorySwapMax=1 is such a line, and
by itself no reason to switch back); a 5xx of the new web in its first hour but /health/ is STOP AND JUDGE; an objection of the owner's to a
told item stops the act before the next phase up to app (after app, the lead decides the switch-back before the live check); MAIN_DIFF 1
stops before the commit or the merge; a baseline reading that baseline_r52.sh judges SWAP RESET (its exit 5) is restored under its own ruled
act before any number of it is used.

## The window

STAY_OFF_FROM Wednesday 23 December 2026, 01:05 UTC = Tuesday 22 December 2026, 17:05 Pacific (PST), until the owner is told the install finished; WINDOW Wednesday 23 December 2026, 01:10 to Wednesday 23 December 2026, 02:30 UTC = Tuesday 22 December 2026, 17:10 to Tuesday 22 December 2026, 18:30 Pacific (PST) (the phases about 2 minutes on the test copy, about 13 on
live by release 5.1's act; the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-22T19:17:26Z and last_maintenance_weekly 2026-12-16T19:06:08Z (baseline_r52.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r52-act-20261222/lead/before-told/baseline-r52-before-told-20261223T004903Z.exit -, its stderr empty, read_at 2026-12-23T00:49:03Z - 45 s BEFORE the told message (00:49:48Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r52-act-20261222/lead/before-told/baseline-r52-before-told-20261223T004903Z.txt, lines 334 and 335, sha256 46be892f327972cf, its swap limit held): a daily at the same time of day (19:17:26Z) falls outside the WINDOW (2026-12-23T01:10Z to 02:30Z); the weekly ran Wednesday 16 December 2026 19:06Z and falls next on Wednesday 23 December 2026 19:06Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at 2026-12-23T00:49:48Z (line 56042 of the session's transcript, the last message of its turn, 3662 characters, sha256 ef2a89811950c553d7425cc18559fe52009fee9440b013fb72fbc50ec3916d3c, its text kept at /home/claude/cpt-r52-act-20261222/lead/told/told-1.md); no changing phase up to app starts after the
window's end.
