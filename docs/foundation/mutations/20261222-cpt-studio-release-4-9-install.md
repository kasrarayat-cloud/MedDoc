# Prospective declaration: CPT Studio release 4.9 (2bd81d4e443f to 0ed1c68c16aa), the reader, the checker and the quote check of a document's own round move from claude-fable-5-2 to claude-opus-5-6 - blue/green over release 4.8 with the site kept online: no migration, no reference data, no new package, no page file, no provisioning, the nine coding models written by the installer (CODING_MODELS), no nginx change, billing off, Dictation as release 4.8 left it

<!-- DRAFT. It becomes docs/foundation/mutations/20261222-cpt-studio-release-4-9-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). The lead commits it - never the package's preparation. Every upper-case name
in double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read); act_r49.sh refuses the
committed declaration while one is left. The binding lines below - the revision, the pair this act replaces, the act
checkout in parentheses, the package as run, the feature, coding-model, coding-figure, worker-memory, billing and
payment lines (no approval line: billing is off), the three Dictation lines (and NO access line: release 4.9 runs no
access act), the stages, the Baseline block, the database container's line below it and the deltas table (NO row:
release 4.9 declares no database delta) - are read by act_r49.sh, pre_app_r49.sh, baseline_diff_r49.sh,
post_check_r49.sh and live_check_r49.py in exactly these forms. Written from release 4.8's committed declaration
(docs/foundation/mutations/20261221-cpt-studio-release-4-8-install.md), its cms-facts phase and its anesthesia
provisioning taken out, and release 4.7's (20261220-cpt-studio-release-4-7-install.md: the same phases, the same way
9151 -> 9150); the draft's own consistency is held by tests/t_decl_r49.py and tests/t_docs_r49.py. The package was
derived at M0, release 4.9's branch as it stood when the package was begun (REPOINT-r49.md names it); repoint_r49.py
moves it to the release PR's merge commit on main, from which the revision's two placeholders are filled
(PLACEHOLDERS.md). -->

Authority: the owner's orders of 2026-12-21, in their own words - "ok then run test for Opus 5.6 and report me asap we have
around $49.80 left i need to know if Opus5.6 works better since it has higher accuracy tho" and "if opus 5.6 doing less
lrice with higher accuracy then run it tell me what is the new workflow i dont wanna waste time"; the ruling recorded with
the code (docs/foundation/rulings/2026-12-21-cpt-studio-opus-5-6.md: R49-1 the order and its condition, the rule it is
judged by fixed before the hard documents were sent; R49-2 only what was tested moves; R49-3 nothing else changes; R49-4 a
round's reader and checker are one model's; R49-5 each run priced and recorded as the model it was sent to); the lead's
D1255-D1266 (the paid test ordered, judged, answered and its count corrected; the change; its refutation triaged and
repaired; one fault of that repair found by the pull request's own suite and repaired; this package reviewed, corrected
and proved; the merge); D1228-D1237 (release 4.8 installed and live) and D458 (no questions: decide, do, record; money, keys and deletion
of data stay the owner's). Standing authority (AGENTS.md: build, prove, ship, record); the ruled act through the door,
`scripts/run-ruled-mutation.sh`.

## Delta shipped (release 4.8's installed revision to the revision)

`2bd81d4e443fe11c94ce268a8e86b14b10db56f1..0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643`: 40 files changed, 4116 insertions(+), 141 deletions(-) - 33 under cpt-studio/ (33 files changed, 2427 insertions(+), 137 deletions(-)), 4 under docs/, the CI script scripts/ci/verify-cpt-studio.sh, the CI workflow .github/workflows/test.yml and rebuild/README.md (git diff --shortstat, read at this fill); first-parent merges #1594 (0ed1c68c1, feat/cpt-opus56-20261221, release 4.9's own: 38 files changed, 2500 insertions(+), 141 deletions(-)), #1593 (2ab74ccc0, release 4.8's act report: 1 file changed, 638 insertions(+)) and #1592 (73928e0ae, release 4.8's declaration: 1 file changed, 978 insertions(+)) - #1592 and #1593 docs alone; release_r49.json re-derived at the revision by repoint_r49.py - written from DELTAS-r49.md and `git diff --shortstat 2bd81d4e443f... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 4.8 named (DIFF_MERGES: the docs merges #1592 and #1593 - release 4.8's
declaration and its act report - outside cpt-studio/, the door and the co-tenant check, so nothing of them is built or
installed by this act -, and release 4.9's own release PR, feat/cpt-opus56-20261221: ONE declaration for its one change).

What moves: the model named in three requests. The reader's, the checker's and the quote check's of a document's own round
name claude-opus-5-6 in place of claude-fable-5-2 and are otherwise release 4.8's: the same instructions, effort, document,
output limit and fallback setting, no cache (cpt-studio/tests/test_coding_models.py puts the model's name back in each and
finds the request tests/test_request_identity.py pins for release 4.8). A quote check already paid for is reused whichever
model made it (studio/quotecheck.py _kept), so the install buys none twice. The installer names the model of every coding
send in one constant (CODING_MODELS) and writes the nine into every container it gives the coder's effort
(coding_models_env), recorded in its app and switch-back receipts as `coding_models`. Each run is recorded as the model it was
sent to and priced at that model's rates, or at those of the model that answered when a fallback served it (R49-5). In all, fifteen files of the application move, the ones release_r49.json declares by name
(DELTAS-r49.md section 7), and the installer.

What does not move: every other request, byte for byte release 4.8's - the specialty check, an anesthesia round's three, the
reader and the checker of a round made after the practice answered a question or corrected the date of service, the bulk
upload's date reads, the document search, Dictation's note writer; the deploy diff none (deploy/ and the Dockerfile
unchanged since release 4.8); NO migration (studio stays at 0032_codinground_page_facts, dictation at 0007_choose_mode:
release_r49.json migrations.pending []); requirements.txt, requirements.in and requirements-dev.* unchanged; the installer's
seven feature settings, its documents at once (8) and its worker's memory cap (2560m) release 4.8's; the client build
(`customer-2026-12-19`, so no open page is told to reload), every static file and every template; no route, job kind, run
purpose, audit kind, state or hold reason added; the worker's stage kinds (`code, date`).

Carried in the code and not switched on: the settings can name three other Claude models, an effort of its own for the
reader and for the checker (CPT_STUDIO_READER_EFFORT, CPT_STUDIO_CHECKER_EFFORT) and a prompt cache
(CPT_STUDIO_PROMPT_CACHE). The installer gives none of them, so both efforts stay the coder's and the cache stays off.

Revision to install: `0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643`, the merge commit on main of release 4.9's branch (feat/cpt-opus56-20261221, at the
final head b016dcec5531617979d305dc98124d72c79baade, its tree the final head's on the install paths: REPOINT-r49.md). Release 4.8's installed
revision, the pair this act replaces: `2bd81d4e443fe11c94ce268a8e86b14b10db56f1` (installed 2026-12-21, D1228-D1237: image
cpt-studio:2bd81d4e443f = sha256:1dd4928a495b7e0561490e0ce7ba985fe9f246e9c1044c286a364c122a309b17, its web on
127.0.0.1:9151 behind STAGE_9151 since its own app's blue/green switch, 9150 -> 9151 at 12:36:24Z, D1235; read before app
by pre_app_r49.sh: the running web's and worker's revision labels, the web on 127.0.0.1:9151; anything else a PRE-APP
STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r49-act-20261222), every phase through /home/claude/cpt-r49-act-20261221/release/act_r49.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261222-cpt-studio-release-4-9-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision 0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r49.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r49.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r49.sh its
own four, a difference a bound stop): act_r49.sh 74ebf0bceece3e96, pre_app_r49.sh 0fb7260a35cf31b1, post_check_r49.sh
8413483d6841656a, baseline_r49.sh d386149db1b9917c, baseline_compare_r49.py 257daae8d835bb18,
baseline_diff_r49.sh f64c56df5578bf22, live_check_r49.py 814da8e111d04aa7, access_report_r49.sh e3912979ce0ee47f,
and the reads made around the act, held_check_r49.sh aa232903b13351f1, main_diff_r49.sh e0c59b83f0e91602 and
switchback_read_r49.sh 772757748e2aa04e; release 4.8's baseline_r48.sh 61acadb35773a7d1, unchanged, run by
baseline_r49.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r49.sh and post_check_r49.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The
agent's flat file the live check reads is made by release 4.4's own script, run by its path and unchanged (RUNBOOK-r49.md
item 6): it stands in no binding paragraph of release 4.9 and is never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The revision's installer's seven literals - release 4.8's, unchanged: release_r49.json seven_settings; AUTO_ANSWER off,
so no D-F-45 line; neither check's effort given, each the coder's: a container or an installer that names
CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 4.8.)

Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-fable-5-2 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-fable-5-2 CPT_STUDIO_MODEL_ANSWERED=claude-fable-5-2`.
(THE CHANGE. The model of each coding send, as the revision's installer writes it (install.py CODING_MODELS, D1259) into the
web, the worker, every one-shot but the image phase's own checks of the image, and a switch-back's earlier pair alike.
Three on claude-opus-5-6: the reader, the checker and the quote check of a document's own round (R49-2; what their paid
tests showed is PAID_CHECKS_RESULT's to say). Six on claude-fable-5-2: what a send with no name of its own would take
(CODER_MODEL), the specialty check, the document search (off: AUTO_ANSWER), the bulk upload's date reads, an anesthesia
round's reader, checker and quote check, and the reader and the checker of a round made after the practice answered a
question or corrected the date of service - its quote check goes where the document's own does. Release 4.8's pair holds
none of the nine names, and release 4.8's code reads none. Held: act_r49.sh the revision's own nine to this line at every
phase, so a difference stops the act at its first preflight; post_check_r49.sh app's receipt's coding_models and the web's
and the worker's environment to it after app - a name missing, a name more or another model is an UNEXPECTED line;
decl_precheck_r49.sh this line to release_r49.json before the commit.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 4.8's, unmoved: release 4.8's act gave its pair the installer's own INSTALLED_FIGURES, 8 documents at once, and
the settings' 25 US dollars a document (D1235), and the revision's installer gives every container it starts the same -
the web, the worker, each one-shot, and a switch-back's earlier pair alike. Read from release_r49.json coding_figures -
each revision's own coding_figures run on its own settings - and held: pre_app_r49.sh to the running web's and worker's
environment before app, post_check_r49.sh to app's receipt's coding.figures and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354560`.
Worker memory at install: `memory=2684354560 memory_swap=2684354560`.
(Release 4.8's, unmoved: release 4.6's repair round 2 raised the worker container's memory cap to 2560m with its swap
equal (the lead's D1097), release 4.8's act started its worker so (D1235), and the revision's installer keeps
WORKER_LIMITS ('2560m', 256, '1g') - derive_release_r49.py refuses any move of it, at M0 and at the repoint's --final.
Held: pre_app_r49.sh the running worker to the line before app, post_check_r49.sh the worker app starts to the line at
install, decl_precheck_r49.sh both lines to release_r49.json.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by releases 4.3 to 4.8, unchanged here: app's line names both modes live again, so the
restarted pair keeps Dictation as it is. No "Dictation access at install:" line - release 4.2's act switched the five
practices on, D768, and release 4.9 runs no access act; act_r49.sh and post_check_r49.sh refuse such a line. The
workspaces with no Dictation switch row - every workspace whose r46_access row reads none in the Baseline: five after
release 4.8's act, a bariatrics-weight-loss, an orthopedic-surgery, a gastroenterology, the eyes practice's and the
anesthesia practice's - stay off: the owner's to ask for, unchanged here.)

The stages: STAGE_9150
`5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` and STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 4.8's, 5939fd71656a... and 994705fe8e61..., deploy/ unchanged since
release 4.8; quillmd-cpt holds STAGE_9151 before app, written by release 4.8's own app at its S3, 2026-12-21 12:36:23Z,
D1235; app's S3 writes STAGE_9150).

## The phases, in order (act_r49.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 4.8's on 9151).
2. `image` - the revision's image `cpt-studio:0ed1c68c16aa`, built as the installer builds it, on baseline_diff_r49.sh's
   BASELINE PASS at most 900 s old. Its requirements are release 4.8's, so its requirements (pip) layer is a cache hit
   only if release 4.8's act-built layer survived (COPY's key is the file's bytes and mode), else it is built again from
   the same pins - pip install against PyPI, WITH the network. About 16 s for that layer: the
   rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said which).
3. `converter` - the revision's converter (sealed, no network), replacing release 4.8's. After it, and before the next
   preflight, the lead's free token count of claude-opus-5-6 with the installed key (MODEL_ACCESS_RESULT's condition; no
   phase, nothing generated, nothing written).
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r49.sh, not a phase - PRE-APP PASS: NO migration pending; the serving pair's coding figures and its worker's
   memory cap the lines before; no job queued or running and no send in flight) then `app` - `--coding-mode live
   --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live --speech-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (applies nothing), the blue/green
   switch 9151 -> 9150, the new pair given the nine coding models of the line above beside release 4.8's seven feature
   settings, 8 documents at once and its worker the 2560m cap, the stored states recomputed (none expected to change).
6. `verify` - read-only, holding app's availability gate.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase.

## What the owner and members see after the install

- Nothing new to look at, in CPT Studio or in Dictation Studio: no page file, word, button or notice moved, and an open page
  goes on working (the client build stays customer-2026-12-19).
- A document sent after the switch is read and checked by Claude Opus 5.6 in place of Claude Fable 5.2, with the same
  instructions and the same effort. The codes can differ from the ones Fable 5.2 would have given, as two readings by one
  model can; what the paid tests showed is PAID_CHECKS_RESULT's. Two kinds of round are read as before, by Fable 5.2: an
  anesthesia practice's, and the round made after a practice answers a question or corrects a date of service.
- CPT Studio's own pages, reports and exports name no model, as in release 4.8 (the owner's D1148); the filter that takes a
  model's name out of what the coding review writes is release 4.8's too, with one gap that matters more now (Known
  limits).
- The operator's console alone shows the move: an encounter page's "Model requested / returned" row reads claude-opus-5-6
  for the three moved sends, and its total, the Spending page and the Billing page's "AI cost of one document, on average
  over the last 30 days" read each run at its own model's rates. Every document coded before the switch keeps its codes, and
  its cost too but for one kind of run: one a fallback model answered is now priced at that model's own rates, where release
  4.8 priced it at Fable 5.2's.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new (GET and HEAD, the GI
  agent's own sign-in and sign-out).
- After install, on the owner's funded Anthropic account (D1062-D1069), billing off: a moved send is priced at half of
  Claude Fable 5.2's rates, $4 a million input tokens and $20 a million output against $8 and $40 (Anthropic's published
  rates, read 2026-12-20 and 2026-12-21: cpt-studio/studio/fable/pricing.py). How many tokens each model spends on a
  document, and so what a document costs, is measured by the paid tests alone (PAID_CHECKS_RESULT). A send that did not move
  costs what it did.
- A document's ceiling stays 25 US dollars. What a send reserves against it before it is sent moves with its model: at
  20,000 counted input tokens and the two attempts a send may make, $4.998 for a Claude Opus 5.6 request and $9.996 for a
  Claude Fable 5.2 one, which release 4.8 reserved at $8.80 (each revision's own pricing.py run on those figures: release 4.9
  prices the second attempt at the dearest model a declined Fable 5.2 request may fall back to, Claude Fable 5.1, whose rates
  are higher). A reserve is never a charge.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  its ACT_MINUTES line: r1's build time, its pip layer built or cached as it says (PIP_LAYER_SECONDS), plus the converter,
  the pre-app reads, app and verify; never the rehearsal's warm rebuild).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 1740 of 1740 passed; summary sha256 92cd03f7046a3492` - the whole runner at the revision: tests/run_tests.sh 0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643 /opt/meddoc-pro/.worktrees/cpt-opus56-20261221, after the repoint's --apply (REPOINT-RECORD-20261222T024501Z.md) and derive/sha_list_r49.py; and the whole mutation batch at the revision, tests/run_mutants.sh in 8 parts at once (--only, every id in exactly one part, the test database's part after run_tests.sh had ended): 183 of 183 breakages caught by their own check, each restored sha256-equal, their 31 unbroken controls passed, every file of the package unchanged by each part (lead/proof/prove.py, sha256 432f63f784bbbba0; /home/claude/cpt-r49-act-20261221/lead/proof/0ed1c68c16aa/result.json, sha256 35b224ee215b03f6; /home/claude/cpt-r49-act-20261221/lead/proof/0ed1c68c16aa/console.log, sha256 f13a6188df28ba5c). For 0ed1c68c16aa
- CANDIDATE_TREE: main_diff_r49.sh with the revision 0ed1c68c16aa against itself: the line after `diff rc` 0 (console /home/claude/cpt-r49-act-20261221/release/act/main-diff-r49-20261222T024516Z.console, sha256 573e84f417adfd86) - an identity by design: the candidate (act_r49.sh's, release_r49.json's and derive_r49.py's) is since repoint_r49.py's move (REPOINT-RECORD-20261222T024501Z.md) the revision itself, whose tree 63a4b389bc24198f3270621a4d48935bc227200f is the pull request's final head's, b016dcec5531617979d305dc98124d72c79baade; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r49.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the whole suite as CI runs it, at the pull request's final head b016dcec5531617979d305dc98124d72c79baade, whose tree 63a4b389bc24198f3270621a4d48935bc227200f is the revision's (git, at this fill): cpt-studio run 50952605047, success: the Django suite - Ran 6512, OK (skipped=30); identity - Ran 30, OK; the release 3 list - Ran 436, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1530, OK (skipped=29); verification - Ran 58, OK; ops/test_walk.cjs 124 passed of 138, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r49-act-20261221/lead/ci/cpt-studio-b016dcec5531617979d305dc98124d72c79baade.log, sha256 95e5255f7e994720). The first full run, 50907666204 at 640a2020b5c0, failed on three tests, all one fault of the refutation's own repair - the web process loaded the AI library, against rule R2-4 -, repaired in d5efd8357c6c (D1265); the second, 50929517446 at d5efd8357c6c, passed every test and failed at its last step alone, the dependency audit, the advisory having been published while it ran. CI skips every browser test: those ran on this server (BROWSER_GATE). On this server besides, at d5efd8357c6c, from which the head differs in four files, none of them code the app runs, 23:57:34Z on 2026-12-21 to 00:34:51Z on 2026-12-22, the whole suite again, one process a module, eight at a time: 336 modules, 7,749 tests, 32 skipped, 329 modules clean in that run (/home/claude/cpt-opus56-20261221/logs/suite-r2/summary, sha256 dcd7137c87883871) and the seven others each alone: six installer modules the runner had given one test database between them (/home/claude/cpt-opus56-20261221/logs/suite-r2-again/summary, sha256 7895317ab8eaa736), and tests.test_second_factor, whose race of eight sign-ins deadlocks under load as it did before this change (D911; its files unmoved since release 4.8), 54 of 54 (/home/claude/cpt-opus56-20261221/logs/r2-second-factor.log, sha256 9782df4b759fbb5b); the one test module of the four files, tests.test_r46_formats, run again at the head: 81 tests, OK, 2 skipped (/home/claude/cpt-opus56-20261221/logs/r3-formats.log, sha256 0b56b5d08db67c06). The change's deliberate breakages all caught, nine of nine since its refutation and twenty-six of twenty-six before it (D1259 to D1261)
- BROWSER_GATE: run, not carried from release 4.8: the twelve Chromium modules with Playwright on a frozen copy of 80ab63693a2a, 2026-12-21 21:34:21Z to 22:06:22Z, in 44 parts, eight at a time, each its own process and fresh database: 44 of 44 exit 0, 113 tests, all OK, none skipped, none run again (test_lists 64, test_session_news 5, test_dictation_walk 3, test_dictation_page_browser 33, test_ax_browser 1, test_bulk_layout_browser 1, test_d820_browser 1, test_empty_box_browser 1, test_hold_browser 1, test_redraw_browser 1, test_room_browser 1, test_stall_browser 1; /home/claude/cpt-opus56-20261221/logs/browser-1/summary, sha256 693b437885ce8c1e); ops/test_walk.cjs with Playwright on the same copy: 180 tests, 179 passed, 1 failed, 0 skipped - the one failure, "after a switch-back the walk reads the revision served: R0 answers its release through nginx (B7, B-9)", asks git for its checkout's HEAD and the copy is no git checkout; run in the git worktree at 640a2020b5c0, the same file byte for byte: 1 of 1 passed (/home/claude/cpt-opus56-20261221/logs/walk-1.log, sha256 7d11e350be139b0f; /home/claude/cpt-opus56-20261221/logs/walk-1-test64-in-worktree.log, sha256 83ce4a462818ca30); as CI runs it, without Playwright: 124 passed of 138, 14 skipped (CI skips every browser test). To the revision 0ed1c68c16aa by file identity: no page, style, script, template, client contract, address table, Dictation file, test support file, walk file or browser module differs between 80ab63693a2a and it, and no static file, template or client contract between release 4.8 and it (git diff, empty at this fill) (no page file, template, script or client contract moves, so a browser result of release
  4.8 may be carried by file identity; it is then said to be carried, never said to have run)
- CI_CITATION: read 2026-12-22T04:30:11Z by full SHA (0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r49-act-20261221/lead/ci/main-reading-20261222T043009Z.txt, sha256 e1b634939c5b7e0d): CI (push) run 50956563072 (2026-12-22T02:43:27Z to 2026-12-22T03:16:17Z, attempt 2 - NOT its first attempt: attempt 1 (to 2026-12-22T03:09:02Z) ended in failure, its other jobs passed (Marketing build, Fresh application tests), Private browser and accessibility (job 157308599019) failed at its step "Coding save transport, recovery and keyboard focus (no provider access)": rebuild/ops/test_submission_recovery.cjs line 34 (QuillMD's own form test, no file of CPT Studio) read the form's data-submitting mark as 'true' where it expects none: the test waits a fixed 20 ms for the page's zero-delay timer to clear the mark, and the timer came later than that on this runner. Shown, not supposed: the same test with that timer served 60 ms late fails at the same assertion with the same values, unchanged it passed 12 of 12 on this host, and the same tree with the same workflow file passed the whole job 25 minutes earlier on the pull request's head (run 50952604938). Only the failed job was run again, on the same commit (docs/canon/84: a re-run is legitimate for flake, the definition unchanged); the test's own repair - wait for the mark to clear, not 20 ms - is a pull request of its own after the act -); secrets-scan (push) run 50956563067 (2026-12-22T02:43:27Z to 2026-12-22T02:44:08Z, attempt 1) - each completed/success on that SHA; cpt-studio (push) run 50956563144 on that SHA still going at this reading (from 2026-12-22T02:43:27Z): NOT YET A PASS. The merge commit's tree is the pull request head's, 63a4b389bc24198f3270621a4d48935bc227200f (git, at this fill), on which cpt-studio passed (below), and main's own run is read to completed/success before the act's first phase, or the act waits (DECISIONS D1262 point 2, declared before the merge; its reading goes into the act's report). The pull request #1594's runs at its final head b016dcec5531617979d305dc98124d72c79baade, read 2026-12-22T04:12:40Z by full SHA and by branch (/home/claude/cpt-r49-act-20261221/lead/ci/pr-reading-20261222T041239Z.txt, sha256 91f8e92fa76c5920): CI (pull_request) run 50952604938 (2026-12-22T02:17:59Z to 2026-12-22T02:42:34Z, attempt 1); cpt-studio (pull_request) run 50952605047 (2026-12-22T02:17:59Z to 2026-12-22T04:12:15Z, attempt 1); secrets-scan (pull_request) run 50952604937 (2026-12-22T02:17:59Z to 2026-12-22T02:18:40Z, attempt 1) - each completed/success; the required checks before the merge of 2026-12-22T02:43:24Z, cpt-studio after it (DECISIONS D1266)
- REHEARSAL_RESULT: PASS - `rehearsal_r49.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r49-act-20261221/rehearsal-1; the lead's run; r1 built as cpt-r49-test:0ed1c68c16aa from 0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643, r0 as cpt-r49-test:2bd81d4e443f from release 4.8) after its selftest (02:45:16Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 02:45:16Z, its verdict at 02:50:27Z: REHEARSAL PASS - every GATE line of both logs a PASS, 70 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 13, forward 22, bulk 8, back 15, again 12 gates passed, 0 failed; the load lines m 14, s 93, b 112 and f 211, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 4.8 served; PIP_LAYER_SECONDS 0ed1c68c16aa: 16 cached; IMAGE_BUILD_TIME 0ed1c68c16aa: docker build 4.4 s; ACT_MINUTES 2 (67 s, measured on the test copy: image 4.4 s - r1's build -, PIP_LAYER_SECONDS 16 s added (r1's pip layer: 16 cached); the teardown at 02:50:29Z (the images cpt-r49-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 cf28740447e594fa and harness/logs/rh.log sha256 6f01b8a6c9b05081
- PAID_CHECKS_RESULT: On 2026-12-21, at commit 8df18f0a7d34 (a copy of its own, never live): 47 runs of 46 made-up documents coded by claude-opus-5-6, one run each but one (ix-1, coded in X2 and again in X3) - a sample, not a rate -, every line read by hand against keys frozen before any document was sent. Runs X2 (12 documents) and X6 (9: seven eye documents and two tall photos) sent every step to claude-opus-5-6 with no prompt cache: 21 of 21 right. Runs X3, X4 and X5 (26 harder documents: gastroenterology and orthopedics, neurosurgery, vein and bariatrics) sent the coding and the quote check to claude-opus-5-6, with a one-hour cache marker on and the specialty check on claude-haiku-5-5, neither of which this release installs. Both models on the same 25 of those 26 (ns-03 left out: the specialty check had stopped claude-fable-5-2's run there): claude-opus-5-6 20 right, 4 held for a person, 1 wrong code; claude-fable-5-2 21 right, 3 held, 1 wrong code (the same one, 61645 without its side). By the rule fixed first (R49-1) that is "as good": no more wrong codes and a right count within two; and it costs less, so it moves. It hangs on one document, said plainly: on gi-06, a colonoscopy stopped at the splenic flexure, claude-opus-5-6 released 45378-53 and claude-fable-5-2 45330; published rules support each, and both are counted right; were 45330 alone right, the count would be 19, 4 and 2 against 21, 3 and 1, and the rule would say not good enough. Released diagnoses the blind readers called wrong, beside the codes: W18.09XA on or-07 (claude-opus-5-6); S46.111A on or-03 and G89.29 on ns-10 (claude-fable-5-2). The eight documents whose answers differed were read blind to the model by three readers on claude-sonnet-5-6, neither contestant: claude-opus-5-6's answer preferred on four, claude-fable-5-2's on one, three equal. The money, each send at its model's published rates from its own token counts: $13.092752 for the 47 runs. The coding sends alone, reckoned with no cache as this release sends them: $0.2834 a document on claude-opus-5-6 against $0.8137 on claude-fable-5-2 over the 25; the specialty check, which stays on claude-fable-5-2, adds about $0.15 (four documents measured), so a whole document costs about $0.43 against $0.96; its coding took a median 75.9 s against 135.5 s. Every moved send was exercised: the reader and the checker in all 47 runs, the quote check in 19, whose quotes stand on pages with no text, both tall photos among them; 222 sends, each answered by the model it named, none refused, cut or sent to another model. The carry: the tested copy under X2's settings and this release build the same requests - 70 requests over the four pinned tables (ICD-10 off, on, the checker, the checker told the release), each release 4.8's own with the model's name alone changed; every request table the two trees share is equal at the final head, and tests/test_coding_models.py passes there, 30 of 30. Not covered by the carry: X3 to X5's cache marker and specialty model. Left on claude-fable-5-2 (R49-2): the specialty check, which X2 and X6 did send to claude-opus-5-6 (42 sends on 21 documents, every one of the practice's own specialty and let through), because no document of another specialty, one it should stop, was tried; and what nobody tested at all: anesthesia rounds, the reader and the checker of a round made after the practice answered or corrected the date of service, the date reads and the document search. (Claude Opus 5.6 against Claude Fable 5.2 on the same made-up documents, and
  how that evidence carries to the revision: PAID-CHECKS.md)
- MODEL_ACCESS_RESULT: the live key's file was made as a copy of the paid tests' key's (D1067 to D1069), and every paid run of this test was made with that key: 47 runs, 222 sends, each answered by the model it named, claude-opus-5-6 among them as reader and checker in all 47 and as quote check in 19 (PAID_CHECKS_RESULT; D1262 point 3) - so the account answered claude-opus-5-6 on 2026-12-21. NOT read of the installed file itself, and not claimed: the act asks it once, after image and converter and before app, by the app's own free token count in a throwaway container of the revision's image (lead/access/model_access.sh, sha256 1ec45be5526805c1, and count_opus56.py, sha256 443461ca2773a5e7: the key file bound read-only by its path and read by the application's own loader alone, inside that container, never printed; no document, nothing generated, nothing billed; its own proof without a key, on the rehearsal's image: CANNOT TELL, exit 4); an unanswered count is made again; refused, or never answered, app does not run. The owner was told of it (OWNER_TOLD). For the revision 0ed1c68c16aa (what is known at the commit of the live key's account and claude-opus-5-6.
  **The act has its own condition beside it, before app: one free token count naming claude-opus-5-6, made with the
  installed key and answered** (D1260, D1261; RUNBOOK-r49.md item 11.3); refused or not made, app does not run. Were it
  skipped and the account refused the model, the first document's count would set the hold that stops coding in every
  practice)
- HELD_CHECK_RESULT: held_check_r49.sh 2bd81d4e443fe11c94ce268a8e86b14b10db56f1 0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-opus56-20261221, as lead/after_merge.sh reads gives it; held_check_r49.sh aa232903b13351f1; its output /home/claude/cpt-r49-act-20261221/release/act/held-check-0ed1c68c16aa-20261222T024510Z.txt, sha256 24b52de5cb23ed78, 53 lines, its stderr empty), its last line `possibly held: 6`: first-parent merges #1594 #1593 #1592; 20 runtime files (18 under cpt-studio/: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 78 files; 48 declarations and reports naming a runtime file of the range - 1 report(s) (not held by kind) and 41 declarations, each with every named revision an ancestor of the running revision, and 6 READ IT lines, each judged by name and NOT HELD: two are new, because this range moves the CI workflow .github/workflows/test.yml, the one file of it they name - docs/foundation/deploys/20260904-180fb3c9.md and docs/foundation/deploys/20260912-d5b1380e.md (deploys of the old application in September 2026, done, their revisions 180fb3c9 and d5b1380e ancestors of the running one) -, and four stand for the reasons of releases 4.3 to 4.8, which still hold: docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done); docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (a database swap-limit restore); docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md (a database swap-limit restore); docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md (a database swap-limit restore) - this range's installer change touches none of them (git diff -- cpt-studio/ops/install.py, 1 file changed, 37 insertions(+), 3 deletions(-): no moved line naming QUILLMD_VHOST, db_cgroup or swap); no POSSIBLY HELD line
- MAIN_DIFF (reading 1): main_diff_r49.sh /opt/meddoc-pro/.worktrees/cpt-opus56-20261221 0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643 origin/main --fetch at 2026-12-22T04:30:20Z: fetch rc 0, origin/main 0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643, the line after `diff rc` 0 (console /home/claude/cpt-r49-act-20261221/release/act/main-diff-r49-20261222T043020Z.console, sha256 f588baee79efab03)
- OWNER_TOLD: 2026-12-22T03:56:19Z (line 13463 of the session's transcript, the last message of its turn, 2811 characters, sha256 3234b83ae5bb8f22dddd7830fdf4c5f2f86dfca0c789fc1e146bbe57025815be, its text kept at /home/claude/cpt-r49-act-20261221/lead/told/told-1.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 13463, 2026-12-22T03:56:19Z) in the transcript read through line 13617 at this fill (the reader positive-controlled: from line 1 it reads the owner's 2 messages of the session)

## Baseline (read-only, `2026-12-22T04:30:17Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r49.sh are binding)

baseline_r49.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r49.sh, baseline_diff_r49.sh and
post_check_r49.sh hold the declared baseline file to this block byte for byte). Its chain, release 4.8's baseline_r48.sh
(release 4.7's baseline_r47.sh at its pin, and the chain under it), and baseline_r49.sh itself judged the swap limit in
this reading (db_cgroup memory.swap.max 0 and memory.max 536870912, exit 0: release 4.5's act report):

    read_at 2026-12-22T04:30:17Z
    transaction_read_only on
    encounters 240
    revisions 241
    source_files 234
    contexts 106
    routing_runs 116
    provider_runs 663
    provider_runs_sent 627
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 3213
    reports 209
    jobs 844
    jobs_active 0
    users 23
    memberships 21
    workspaces 10
    login_attempts 264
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
    run_participant anthropic coding_checker succeeded 172
    run_participant anthropic coding_reader succeeded 172
    run_participant anthropic date_reader succeeded 1
    run_participant anthropic date_viewer succeeded 1
    run_participant anthropic interpretation succeeded 3
    run_participant anthropic specialty_pages succeeded 13
    run_participant anthropic specialty_ref succeeded 4
    run_participant anthropic specialty_text succeeded 13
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
    encounter_state awaiting_answer 11
    encounter_state extraction_failed 1
    encounter_state needs_clarification 47
    encounter_state needs_review 9
    encounter_state no_codes 4
    encounter_state other_specialty 2
    encounter_state ready 123
    encounter_state ready_for_review 8
    encounter_state reviewed 35
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 172
    run anthropic coding_reader succeeded t f 172
    run anthropic date_reader succeeded t f 1
    run anthropic date_viewer succeeded t f 1
    run anthropic interpretation succeeded t f 3
    run anthropic specialty_pages succeeded t f 13
    run anthropic specialty_ref succeeded t f 4
    run anthropic specialty_text succeeded t f 13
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
    job code succeeded 172
    job date succeeded 1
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
    last_audit account.provisioned 2026-12-21T12:39:46Z 57032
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
    current_context_by_version none 152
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
    studio_codinground 190
    studio_codinganswer 29
    studio_codedecision 40
    studio_exportartifact 22
    jobs_code failed 18
    jobs_code succeeded 172
    runs_coding coding_checker succeeded 172
    runs_coding coding_reader succeeded 172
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
    password_hashes_digest c19362c899cdca6762f0163f62ca91da062fc5f958458f5ba8579aa50c49e0a7
    operator_grant ops-agent ended
    operator_grant platform-operator standing
    audit_event account.provisioned 15
    audit_event answers.recorded 23
    audit_event assessment.created 186
    audit_event assessment.recompute_queued 12
    audit_event assessment.refreshed 20
    audit_event bulk.date_queued 1
    audit_event bulk.file_sent 1
    audit_event coding.round_done 172
    audit_event coding.round_failed 18
    audit_event coding.round_queued 190
    audit_event context.changed 17
    audit_event decision.recorded 103
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 240
    audit_event encounter.service_date_corrected 2
    audit_event encounter.service_date_needed 1
    audit_event encounter.service_date_read 1
    audit_event export.created 22
    audit_event export.reused 2
    audit_event member.password_changed 6
    audit_event operator.member_added 6
    audit_event operator.password_reset 2
    audit_event operator.specialty_added 2
    audit_event operator.viewed 134
    audit_event operator.workspace_created 3
    audit_event pipeline.resumed 8
    audit_event pipeline.stopped 8
    audit_event provider.count_failed 12
    audit_event provider.counting 364
    audit_event provider.finished 627
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 627
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    audit_event specialty.checked 13
    audit_event specialty.code_it 4
    sessions 0
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 1234
    r1_table studio_accessrecordrepeat 81
    r1_table studio_securityevent 41602
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 6
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 0
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870912 shm 134217728
    encounters_coded 151
    encounters_round_state_outside_eight 2
    jobs_code_active 0
    table_rows studio_encounter 240
    table_rows studio_providerrun 663
    table_rows studio_codinground 190
    table_rows studio_accessrecord 1234
    table_bytes studio_encounter 303104
    table_bytes studio_providerrun 19070976
    table_bytes studio_codinground 2301952
    table_bytes studio_accessrecord 1581056
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-21T19:17:06Z
    last_maintenance_weekly 2026-12-16T19:06:08Z
    web_db_connections 4
    web_db_connection_ages 2347,1647,1160,856
    table_rows studio_codinganswer 29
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
    r41_column_set studio_codinground.specialty_check 17
    r41_password_others 31d9dcca5f8e428481f1755eaaeddafadd9ba9bc7075c20782daf93686e14dcb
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
    r42_security_events dictation.sweep 41524
    r42_security_events dictation.access_set 5
    r42_app_role_super cptstudio t
    r42_indexes dictation 61
    r42_indexes_invalid dictation 0
    r43_jobs_date 1
    r43_runs_date 2
    r43_bulk_documents 1
    r43_bulk_states 0
    r43_bulk_events 4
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
    r45_column_set studio_codinground.page_facts 24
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
    r46_password_others d3722b92676182c66bde09a1dbe7f029544c028d560b97baf684b3f1551c9085
    r46_password_set owner-eyes usable
    r46_password_set review-agent-eyes usable
    r46_password_change owner-eyes f
    r46_password_change review-agent-eyes f
    r48_password_others 006fc64f452d840b0d0ebfadd4b587c7586c4e174c8993b7fc9e68c4d87d151e
    r48_password_set owner-anesthesia usable
    r48_password_set review-agent-anesthesia usable
    r48_password_change owner-anesthesia t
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
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-18T06:58:43.560974347Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r49.sh holds it before app
and post_check_r49.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:0ed1c68c16aa;
  converter replaces release 4.8's converter with the revision's image.
- app: the migrate applies nothing - no row of the database moves (no table, column, content type, permission, index or
  beat row; the stored states recomputed, none changed; no export made); the containers web and worker replaced
  9151 -> 9150, each given the nine names of "Coding models at install:" beside release 4.8's seven feature settings, and
  nothing else new in either environment but CPT_STUDIO_RELEASE_SHA, the image's own, which names the revision
  (CPT_STUDIO_CONCURRENT_DOCUMENTS 8 and CPT_STUDIO_DOCUMENT_CEILING_USD 25 as
  before); the worker started with the same memory cap and swap (2560m) and every other limit of either container release
  4.8's; quillmd-cpt's upstream to 9150 (STAGE_9150); release 4.8's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads - written after the
  post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r49.py's list, which pre_app_r49.sh,
baseline_diff_r49.sh and post_check_r49.sh all carry - are not compared by number; post_check_r49.sh alone sets aside
r4_table studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r49.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r49.sh judges every sweep since the Baseline reading by its content (its
standing counts one set throughout, every other count 0). Release 4.3's r43_bulk_rate - the bulk upload's rate windows -
falls with no member's use when the daily maintenance removes the windows older than a day, so baseline_compare_r49.py
before app and post_check_r49.sh after it take it as a count that may only fall (a rise DIFFERS). Release 4.9 declares no
row (it adds no migration, imports no reference data and provisions nothing), so every other row of the reading is
unchanged - the studio migrations (32, 0032_codinground_page_facts last), release 4.2's dictation rows (content types 17,
permissions 68, the indexes as read), release 4.3's other five bulk rows, release 4.4's rows, release 4.5's rows, release
4.6's rows (every workspace's Dictation switch row and category, workspace by workspace - r46_access and r46_workspace; the
eyes accounts' password rows), release 4.8's rows (the anesthesia accounts' password rows and every other account's digest -
r48_password_*), the reference sources and their facts (10 and 81,792 after release 4.8's act) - and the clinical counts -
encounters, documents, rounds, runs, answers, decisions, exports, dictations - identical, and the members and accounts as
before (a password changed in the window is a finding).

## After the install: the live check (ordinary use, not a phase)

After post_check_r49.sh ends `post-check exit 0`: `live_check_r49.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 4.8's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk, read
first as the agent and held to that count; the review dialog's hidden page paragraph; release 4.6's plain page words, its
upload name rule and the shell's accept list; release 4.7's quote check words; release 4.8's anesthesia words) - every word
cut from the revision's own app.js, never retyped. /api/session with the revision's client header (customer-2026-12-19) 200
and release 4.7's (customer-2026-12-18) 409 client_outdated: the client build does not move, so a page of release 4.8 left
open goes on working. The shell names the revision's hashed app.js and styles.css with billing.js, bulk.js and bulk.css, and
the revision's hashed dictation.js and dictation.css are read by their URLs - HEAD, signed out: no page the agent may open
names them - each 200 and immutable, each release 4.8's own name, none moved (app.js e30ab05107cb, styles.css f1352056d7d6, dictation.js 2b4f351fcbc5, dictation.css 44daf502d3e1, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f - each the md5 (first 12) of the revision's blob, recomputed at this fill). The live check opens no
document and sends nothing new as the GI agent: no route was added, and the GI agent sends no POST but its own sign-in and
sign-out. It does not see a coding model: the nine are the post-check's, read in app's receipt and in both containers. No
live walk is planned: only a paid coding round would show the new model at work, and its paid end-to-end runs are the paid
tests on their test copies (PAID_CHECKS_RESULT), never a real doctor's visit (AGENTS.md: production verification); no
account the lead can sign in with on live may dictate (release 4.4's act report; D689). The post-check log it takes is the
newest post-check-r49-<stamp>.log in act/ (release 4.6's review, R3: a later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r49-act-20261221/release/live_check_r49.py --tree
<act>/cpt-studio --revision 0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643 --mode live --agent-credentials <the GI agent's flat file> --post-check-log
<the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r49.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 4.8 printed them
(no route added); any 5xx of the new web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; every account's password hash, membership and workspace; the
studio and dictation migrations; release 4.2's dictation tables, their rows and every workspace's switch row; release
4.3's bulk rows; release 4.4's, release 4.5's, release 4.6's and release 4.8's rows; every reference source and its facts;
the stored codes, reports and exports (no export made, no stored PDF made again at install); the seven feature settings; the
coding figures; the client build and every static file; the speech key's copy and the coder's copy (unrotated; read only by the
application's own loaders: app's two checks of their form, the worker, and the one free token count);
every variable of the web's and the worker's environment but the nine names added and CPT_STUDIO_RELEASE_SHA, the image's
own; every limit of the web and the worker;
nginx's quillmd vhost and every co-tenant; the database container; /etc/cpt-studio/; release 4.8's image (kept: the
switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; the free token count of claude-opus-5-6
with the installed key answered, and PRE-APP PASS, before app (no migration pending, release 4.8's pair on 9151 with 8
documents at once and its worker the declared 2560m cap, no job queued or running, release 4.6's and 4.8's rows as their use
left them); verify ok; post-check exit 0 (no row moved but the set-aside ones; THE NINE CODING MODELS as declared in app's
receipt and in both containers, none missing, none more; the seven feature settings in the receipt and both containers and
neither check's effort; the coding figures 8 and 25; the worker's memory cap and swap the declared ones; every workspace's
switch row as before; release 4.8's pair replaced 9151 -> 9150); live check exit 0; the access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 4.8's pair serves throughout; the new converter speaks the converter's protocol -
  release 4.8's worker takes any CPT Studio converter that runs: install.py converter_problem with no revision).
- From app on: `act_r49.sh switch-back` to release 4.8's kept pair, its web on 127.0.0.1:9151 (`--provider-mode disabled
  --coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`), after
  switchback_read_r49.sh and a recorded decision; quillmd-cpt back to STAGE_9151. Nothing of the database is undone - there
  is no migration, and no row of release 4.9 needs one. Its limits, told to the owner before the commit:
  1. release 4.8's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer) - Dictation Studio shows, nothing is
     transcribed or written, until a forward install; Try again and Write it again fail unavailable with nothing sent; it
     codes 8 documents at once and runs its worker under 2560m, as before;
  2. an unknown coding run touched since app refuses it until the owner reconciles on admin.quillmd.com (release 4.2's
     limit, kept); release 4.8 runs the date stage, so a batch waiting for its date never refuses it;
  3. RELEASE 4.8 READS NONE OF THE NINE NAMES. The revision's installer gives them to the earlier pair too and its receipt
     lists them, but release 4.8's settings know no model name: every round is coded on claude-fable-5-2 again, whatever the
     receipt or the containers' environment says - so neither is evidence, after a switch-back, of the model in use;
  4. release 4.8 prices every run at Claude Fable 5.2's rates, so a run Claude Opus 5.6 made reads there at TWICE its cost -
     on the encounter page, the Spending page and the Billing page's 30-day average - and counts at twice its cost toward
     its document's ceiling, which is reached sooner, never later. Nothing stored changes, and a forward install reads the
     true cost again;
  5. a round stopped after its Claude Opus 5.6 reader answered - the switch-back's close stops every round release 4.9's
     pair had queued or was coding - goes on under release 4.8 only by a person's Resume, which reuses every read the round
     already paid for (release 4.8's jobs._reused: a succeeded run of the purpose, its request never compared): the Opus
     reader is kept and its checker is asked of claude-fable-5-2, a pair no paid test has shown;
  6. a done round keeps its codes; the encounter page goes on naming the model each stored run was sent to; an open page
     goes on working (one client build on both sides, no reload); release 4.8 codes anesthesia, so no anesthesia round is
     failed and no anesthesia practice closed (install.py CLOSE_STAGES reads the modes the earlier image codes).
  switchback_read_r49.sh lists the runs and rounds of limits 2, 4 and 5 by id before the decision
  (limit 4's by document, each with its count of runs).
- An app that did not end exit 0: rollback-app by hand through the door, the database judged row by row first.

## Known limits

- **Only what was tested moves** (R49-2). The specialty check, anesthesia rounds, the reader and the checker of a round made
  after the practice answered a question or corrected the date of service, the bulk upload's date reads and the document
  search stay on claude-fable-5-2 because nobody has tested them on claude-opus-5-6 - but the specialty check, which two
  of the paid runs did send to it, on documents of the practice's own specialty alone: never on one it should stop. Each moves later by a reviewed change
  of its one line and its own paid test.
- **A round queued at the switch goes to the new model**, unless its reader is already paid for (the next limits). It has
  sent nothing yet. pre_app_r49.sh requires no job queued or running, so this is a document sent in the minutes between its
  reading and the switch, against the stay-off.
- **A document that gets a question, or a corrected date of service, is coded by both models in turn**: its first round by
  Claude Opus 5.6, the round after the practice's answer or correction by Claude Fable 5.2 (studio/jobs.py round_model).
  That round's quote check is told neither and reads quotes and pages alone, so it goes to Claude Opus 5.6 as the document's
  own does; the same quotes already read and paid for are not read again, whichever model read them.
- **A document a person sends on with Code it is coded on the new model, whatever it holds.** The specialty check, still
  Claude Fable 5.2's, stops a document that looks like another specialty's; sent on by a person, it is coded as the
  practice's own, so by Claude Opus 5.6, which no paid test showed on such a document (read before the install and accepted:
  D1260).
- **The word "Opus" alone is not taken out of a customer's page.** The filter (studio/customer.py, unmoved) replaces "Fable",
  "Claude Opus 5.6" and "claude-opus-5-6" by "the system", and leaves "Opus" or "Opus 5.6" standing alone as written, because
  alone it is an ordinary or a clinical word. The coding review is never told its model's name, so it has no reason to write
  it; if it ever did, a reason or a question would show it (the filter's own code run on each form; D1148's rule).
- **A round's reader and checker are one model's** (R49-4): resumed after the install, a round whose Fable 5.2 reader was
  paid for sends its checker to claude-fable-5-2 too. Its quote check, a separate reading, goes to the model installed
  unless the same quotes were already read and paid for. A new round that is told no answer and no corrected date is read by
  Claude Opus 5.6.
- **A Claude Fable 5.2 request reserves a little more than in release 4.8** (up to 14% more; $9.996 against $8.80 in the
  example of "Cost and time"): its fallback is now priced at its real rate. So a very long document may meet its
  25-dollar ceiling one send sooner where release 4.8 would have finished it: one that Claude Fable 5.2 read first, in a
  round made after an answer - from some 340,000 tokens in its first such round (release 4.8: 384,000), 230,000 in its
  second (260,000) and 170,000 in its third (191,000), at 10,000 output tokens a read -, or one of some 580,000 or more in
  an anesthesia practice's first round. A document Claude Opus 5.6 read first meets its ceiling later than in release 4.8. No charge moves.
- **A declined request falls back to other models than before.** The API may retry a declined Claude Opus 5.6 request on
  claude-opus-5-5, claude-opus-5 or claude-opus-4-8; Fable 5.2's targets were claude-fable-5-1, claude-opus-5 and
  claude-opus-4-8 (cpt-studio/studio/fable/catalog.py, from the documentation). Such an answer is recorded as a fallback's
  and read like any other, as in release 4.8.
- **The 30-day average mixes both models for a month**: the Billing page's "AI cost of one document" row, and any range of
  the Spending page that reaches back before the switch, hold documents of both. Neither is the cost of a document on
  Claude Opus 5.6 until the last document coded before the switch is 30 days old.
- **The switch-back's limits above**, read in release 4.8's code (its settings.py, pricing.py, operator.py, spend.py and
  jobs._reused) - never made on the live host. One more, a matter of cents: release 4.8 finds a paid quote check by its
  whole request, the model's name in it (studio/quotecheck.py _kept), so a document read again there has its quotes read,
  and paid for, again. And were this release installed again after that, a quote check release 4.8 made that failed or is
  still unknown hides this release's older paid one: the quotes are read once more, or their line is held for a person.
- **The live key's access to claude-opus-5-6** is shown by one read alone, the lead's free token count made with the
  installed key before app, its answer kept in act/; no script of the package makes it, asks for it or would say it was not
  made. Were the account refused the model (a 403 or a 404 on the first token count), release 4.6's named hold is set: the
  documents being coded then have paid their specialty check (about $0.15 each), and every later one fails at once with
  "Coding is paused", nothing paid, until the account has access, or release 4.8 serves again, and an operator releases the
  hold; a person then tries each again. The account's rate limits for the new model are its own and unread here: over them a document fails as
  "The coding service is busy", for a member to try again, as in release 4.8.
- The paid figures are the test copies' (made-up documents); no real doctor's document was paid-checked, and one run a
  document is one sample.
- Release 4.8's own limits stand (its act report's Known limits); the anesthesia owner's first sign-in window (72 hours from
  release 4.8's provisioning, by 2026-12-24 12:39:39Z) is release 4.8's, not this act's.

## What is not claimed

- That Claude Opus 5.6 codes a real doctor's document well: its paid evidence is made-up documents (PAID-CHECKS.md); the
  first real one is a member's.
- That the sends kept on claude-fable-5-2 would do as well, or badly, on claude-opus-5-6: nobody has tried them, but the
  specialty check on documents of the right specialty.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so, the paid tests until PAID_CHECKS_RESULT says so,
  or that the installed key may call the new model until the act's own free token count is answered.
- That the live check exercises a coding round, or that any check of this act does: the act proves which model each send is
  told to use, never what the model answers.

## Stop conditions

Release 4.8's, in release 4.9's phases: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act under
this declaration (After a PRE-APP STOP); a coding model missing, extra or other than the declared line stops the act at its
first preflight when the revision's installer holds it, and is an UNEXPECTED line of the post-check when app's receipt or
either container does; the free token count of claude-opus-5-6 with the installed key refused, or not made, stops the act
before app; an UNEXPECTED line or any exit but 0 in the post-check or the live check keeps the QUIET-HOLD and the stay-off
until judged; a 5xx of the new web in its first hour but /health/ is STOP AND JUDGE; an objection of the owner's to a told
item stops the act before the next phase up to app (after app, the lead decides the switch-back before the live check);
MAIN_DIFF 1 stops before the commit or the merge; a baseline reading that baseline_r49.sh judges SWAP RESET (its exit 5) is
restored under its own ruled act before any number of it is used.

## The window

STAY_OFF_FROM Tuesday 22 December 2026, 04:30 UTC = Monday 21 December 2026, 20:30 Pacific (PST), until the owner is told the install finished; WINDOW Tuesday 22 December 2026, 05:00 to Tuesday 22 December 2026, 06:30 UTC = Monday 21 December 2026, 21:00 to Monday 21 December 2026, 22:30 Pacific (PST) (the phases about 2 minutes on the test copy,
about 6 on live by release 4.8's act; the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-21T19:17:06Z and last_maintenance_weekly 2026-12-16T19:06:08Z (baseline_r49.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r49-act-20261221/lead/before-told/baseline-r49-before-told-20261222T025037Z.exit -, its stderr empty, read_at 2026-12-22T02:50:37Z - 1 h 5 min 42 s BEFORE the told message (03:56:19Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r49-act-20261221/lead/before-told/baseline-r49-before-told-20261222T025037Z.txt, lines 329 and 330, sha256 bedf4ee1870e1b9d, its swap limit held): a daily at the same time of day (19:17:06Z) falls outside the WINDOW (2026-12-22T05:00Z to 06:30Z); the weekly ran Wednesday 16 December 2026 19:06Z and falls next on Wednesday 23 December 2026 19:06Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at 2026-12-22T03:56:19Z (line 13463 of the session's transcript, the last message of its turn, 2811 characters, sha256 3234b83ae5bb8f22dddd7830fdf4c5f2f86dfca0c789fc1e146bbe57025815be, its text kept at /home/claude/cpt-r49-act-20261221/lead/told/told-1.md); no changing phase up to app starts after the
window's end.
