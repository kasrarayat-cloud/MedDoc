# Prospective declaration: CPT Studio release 5.1 (b3d1b21b71e4 to e39a44bbe97e), the right words shown, looked for again and marked on scanned pages - blue/green over release 5.0 with the site kept online: no coding model moved, no migration, no reference data, no new package, two static files, no provisioning, no nginx change, billing off, Dictation as release 5.0 left it

<!-- DRAFT. It becomes docs/foundation/mutations/20261222-cpt-studio-release-5-1-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). The lead commits it - never the package's preparation. Every upper-case name
in double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read); act_r51.sh refuses the
committed declaration while one is left. The binding lines below - the revision, the pair this act replaces, the act
checkout in parentheses, the package as run, the feature, coding-model, coding-figure, worker-memory, billing and
payment lines (no approval line: billing is off), the three Dictation lines (and NO access line: release 5.1 runs no
access act), the stages, the Baseline block, the database container's line below it and the deltas table (NO row:
release 5.1 declares no database delta) - are read by act_r51.sh, pre_app_r51.sh, baseline_diff_r51.sh,
post_check_r51.sh and live_check_r51.py in exactly these forms. Written from release 5.0's draft and its committed
declaration (docs/foundation/mutations/20261222-cpt-studio-release-5-0-install.md); the draft's own consistency is held
by tests/t_decl_r51.py and tests/t_docs_r51.py. The package was derived at M0 (REPOINT-r51.md names it); repoint_r51.py
moves it to the release PR's merge commit on main, from which the revision's placeholders are filled
(PLACEHOLDERS.md). -->

Authority: the owner's messages of 2026-12-22, in their own words - "i find another issue like highliting does work on all
files? is it fixeble or what?" and "number 6 7 is done also what about the low quiality pdf to dected better did you install
taht update and do we need more updates or we are good?"; the ruling recorded with the release's code
(docs/foundation/rulings/2026-12-22-cpt-studio-release-5-1.md: R51-1, a citation on a page with no text of its own is not the
document's words for a line; R51-2, the second reading also says where it found each quote; R51-3, a place decides nothing;
R51-4, the page marks the place and says whose mark it is; R51-5, no new engine, package or migration; R51-6, a page nobody
looked at waits for a person; R51-7, a line with nothing to show waits for a person); the lead's D1277 and D1278 (what was
found on live, and the order of the work), D1281 (the paid check's rule, written before any send), D1289, D1293 and D1294 (three
independent reviews and their repairs; the last repairs had no review of their own: the reviewers' attacks were run on them again and
found nothing) and D1291 (the paid check's result); and D458 (no questions: decide, do, record; money, keys and deletion of data stay
the owner's).
Standing authority (AGENTS.md: build, prove, ship, record); the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 5.0's installed revision to the revision)

`b3d1b21b71e4e55db1c7a614e09a14a6e685d77e..e39a44bbe97e633dd1a12aa2467c91084ba92ea0`: 41 files changed, 9162 insertions(+), 204 deletions(-) - 38 under cpt-studio/ (38 files changed, 8104 insertions(+), 204 deletions(-)) and 3 under docs/ (git diff --shortstat, read at this fill); of the application itself 9 files move: studio/console.py, studio/customer.py, studio/fable/quotecheck.py, studio/jobs.py, studio/pagecheck.py, studio/quotecheck.py, studio/static/studio/app.js, studio/static/studio/styles.css, studio/templates/studio/ops_encounter.html; first-parent merges #1600 (e39a44bbe, fix/cpt-scan-marks-20261222, release 5.1's own: 40 files changed, 8216 insertions(+), 204 deletions(-)) and #1599 (4cc60220c, release 5.0's declaration, docs alone: 1 file changed, 946 insertions(+)); release_r51.json re-derived at the revision by repoint_r51.py - written from DELTAS-r51.md and `git diff --shortstat b3d1b21b71e4... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 5.0 named (DIFF_MERGES: one docs merge, release 5.0's declaration, #1599 -
outside cpt-studio/, the door and the co-tenant check, so nothing of it is built or installed by this act -, and release 5.1's
own release PR, #1600, fix/cpt-scan-marks-20261222: ONE declaration for its one change. Release 5.0's act report, #1601, is
merged after this act (D1296), so it is not in this range).

What was wrong: a scan whose file also holds one line of typed text, such as a fax header, let the coding service cite that
line for every code. So the page showed the fax line as each code's quote and marked it, and the second reading of the page
image, which release 4.7 brought, was never made for it. The codes themselves are not made from the quotes.

What moves: (1) on a page that the page check calls a picture or drawn text, with no typed words outside its edges, what the
service cited is no longer shown as a code's words; the coding review's own quotes are, and in a new round they are looked for
again on the page image, as on a scan with no text at all since release 4.7. (2) That second reading also says where it found
each quote, and the viewer draws a box there. (3) In a new round, two kinds of ready code wait for a person and say why: one with
no citation that may rest on a page CPT Studio could not look at, and one for which such a line was all that was cited and the coding
review gave no quote of its own. (4) A page check that left pages out is made again on a later pass, and the one that read more pages is
kept. The files are named in DELTAS-r51.md section 7.

What does not move: every coding model; every request but one, the second reading's, whose question now also asks for the place
and which is otherwise release 5.0's - its model, effort, document and output limit; the installer, byte for byte, and with it
its seven feature settings, its documents at once (8) and its worker's memory cap (2560m); the deploy diff none (deploy/ and the
Dockerfile unchanged since release 5.0); NO migration (studio stays at 0032_codinground_page_facts, dictation at
0007_choose_mode: release_r51.json migrations.pending []); requirements.txt, requirements.in and requirements-dev.* unchanged;
the client build (`customer-2026-12-19`, so no open page is told to reload); every static file but app.js and
styles.css; no route, job kind, run purpose, audit kind, state or hold reason of a document added (a code's own stored reading gains two
reasons, `unlooked` and `no_quote`); the worker's stage
kinds (`code, date`).

Revision to install: `e39a44bbe97e633dd1a12aa2467c91084ba92ea0`, the merge commit on main of release 5.1's branch (#1600, fix/cpt-scan-marks-20261222, at
the final head 3014df191918481a09fbb5de3f0a2c75a5289a81, its tree the final head's on the install paths: REPOINT-r51.md). Release 5.0's installed
revision, the pair this act replaces: `b3d1b21b71e4e55db1c7a614e09a14a6e685d77e` (installed 2026-12-22, D1290: image
cpt-studio:b3d1b21b71e4 = sha256:ff80826c475826f5f50162bbbd5ba61707a5dff6eda4e0396545bf006d80933b, its web on
127.0.0.1:9151 behind STAGE_9151 since its own app's blue/green switch, 9150 -> 9151 at 11:24:14Z,
app-20261222T112645351051Z.json; read before app by pre_app_r51.sh: the running web's and worker's revision labels, the web on
127.0.0.1:9151; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r51-act-20261222), every phase through /home/claude/cpt-r51-act-20261222/release/act_r51.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261222-cpt-studio-release-5-1-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision e39a44bbe97e633dd1a12aa2467c91084ba92ea0 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r51.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r51.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r51.sh its
own four, a difference a bound stop): act_r51.sh dc04d39a4995bbcc, pre_app_r51.sh 57d7985b0a9b444d, post_check_r51.sh
f981e37706e85c27, baseline_r51.sh eb69e2d4c4394e0b, baseline_compare_r51.py e9975e9e28376761,
baseline_diff_r51.sh c72d3211861988f9, live_check_r51.py 87e2bd0f14eda1d1, access_report_r51.sh b85370529b3720c7,
and the reads made around the act, held_check_r51.sh 5d7543a34796a303, main_diff_r51.sh b4d648b18f8fc820 and
switchback_read_r51.sh 0c9480a7cab78c0b; release 5.0's baseline_r50.sh daba6d34d660b7b3, unchanged, run by
baseline_r51.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r51.sh and post_check_r51.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The
agent's flat file the live check reads is made by release 4.4's own script, run by its path and unchanged (RUNBOOK-r51.md
item 6): it stands in no binding paragraph of release 5.1 and is never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The revision's installer's seven literals - release 5.0's, unchanged: release_r51.json seven_settings; AUTO_ANSWER off,
so no D-F-45 line; neither check's effort given, each the coder's: a container or an installer that names
CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 5.0. QUOTE_CHECK is the switch of
the second reading and of the two holds this release adds.)

Coding models before: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
(NO MODEL MOVES: the two lines hold the same nine. The line at install is the model of each coding send as the revision's
installer writes it (install.py CODING_MODELS) into the web, the worker and every one-shot but the image phase's own checks of
the image. The line before is release 5.0's own nine: what release 5.0's post-check read in its web and its worker
(2026-12-22, 11:36:58Z), and what a switch-back gives them again, read from release 5.0's own installer in git. By name:
CODER_MODEL is what a send with no name of its own would take; READER, CHECKER and QUOTE_CHECK are a document's own round,
QUOTE_CHECK the second reading of its quotes; SPECIALTY is the check that a document is the practice's own specialty; ANSWER is
the document search, which is off (AUTO_ANSWER); DATE is the bulk upload's date reads; ANESTHESIA is an anesthesia round's
reader, checker and quote check; ANSWERED is the reader and the checker of a round made after the practice answered a question
or corrected the date of service. Held: decl_precheck_r51.sh both lines to release_r51.json before the commit; act_r51.sh the
revision's own nine to the line at install at every phase, so a difference stops the act at its first preflight;
post_check_r51.sh app's receipt's coding_models and the web's and the worker's environment to the line at install after app
- a name missing, a name more or another model is an UNEXPECTED line.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 5.0's, unmoved: 8 documents at once, the installer's own INSTALLED_FIGURES, and the settings' 25 US dollars a
document; the revision's installer gives every container it starts the same, a switch-back's earlier pair too. Read from
release_r51.json coding_figures and held: pre_app_r51.sh to the running web's and worker's environment before app,
post_check_r51.sh to app's receipt's coding.figures and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354560`.
Worker memory at install: `memory=2684354560 memory_swap=2684354560`.
(Release 5.0's, unmoved: 2560m with its swap equal (the lead's D1097), and the revision's installer keeps WORKER_LIMITS
('2560m', 256, '1g') - derive_release_r51.py refuses any move of it, at M0 and at the repoint's --final. Held:
pre_app_r51.sh the running worker to the line before app, post_check_r51.sh the worker app starts to the line at install,
decl_precheck_r51.sh both lines to release_r51.json.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by releases 4.3 to 5.0, unchanged here: app's line names both modes live again, so the
restarted pair keeps Dictation as it is. No "Dictation access at install:" line - release 5.1 runs no access act;
act_r51.sh and post_check_r51.sh refuse such a line. The workspaces with no Dictation switch row - every workspace whose
r46_access row reads none in the Baseline: five after release 5.0's act, a bariatrics-weight-loss, an orthopedic-surgery, a
gastroenterology, the eyes practice's and the anesthesia practice's - stay off: the owner's to ask for, unchanged here.)

The stages: STAGE_9150
`5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` and STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 5.0's, 5939fd71656a... and 994705fe8e61..., deploy/ unchanged since
release 5.0; quillmd-cpt holds STAGE_9151 before app, written by release 5.0's own app at its S3, 2026-12-22 11:24:14Z;
app's S3 writes STAGE_9150).

## The phases, in order (act_r51.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 5.0's on 9151).
2. `image` - the revision's image `cpt-studio:e39a44bbe97e`, built as the installer builds it, on baseline_diff_r51.sh's
   BASELINE PASS at most 900 s old. Its requirements are release 5.0's, so its requirements (pip) layer is a cache hit
   only if release 5.0's act-built layer survived (COPY's key is the file's bytes and mode), else it is built again from
   the same pins - pip install against PyPI, WITH the network. About 16 s for that layer: the
   rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said which).
3. `converter` - the revision's converter (sealed, no network), replacing release 5.0's. After it, and before the next
   preflight, the lead's free token count of claude-opus-5-6 with the installed key (MODEL_ACCESS_RESULT's condition; no
   phase, nothing generated, nothing written).
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r51.sh, not a phase - PRE-APP PASS: NO migration pending; the serving pair release 5.0's, its coding figures and
   its worker's memory cap the lines before; no job queued or running and no send in flight; the count of rounds stopped with
   their second reading already asked, a reading and never a stop: Known limits) then `app` -
   `--coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live
   --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live
   --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (applies
   nothing), the blue/green switch 9151 -> 9150, the new pair given the nine coding models of the line above beside release
   5.0's seven feature settings, 8 documents at once and its worker the 2560m cap, the stored states recomputed (none
   expected to change).
6. `verify` - read-only, holding app's availability gate.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase.

## What the owner and members see after the install

**Scans coded before the install.** Only one kind changes: a scan whose file also holds a typed line at the edge of its pages,
such as a fax header, and whose codes were shown with that line as their quote. Three documents on live are such scans, af449a42,
6b6a6eac and f312283b: 53 codes and diagnoses in five of their rounds, 34 of them in the three rounds that their pages show today. This is
the lead's count of 2026-12-22, 12:12:52Z, by ids and page numbers alone, and it is taken again before this declaration is filled
(CODED_BEFORE_SCANS below). Such a scan coded before release 4.5 (2026-12-17) has no page check, so it would keep the fax line and is not
in the count. None stands out on live (D1295: read on 2026-12-22 at 14:14:10Z, by fingerprints and lengths alone).
- What changes, as soon as such a document is opened: in place of the fax line, each code and diagnosis shows the words the coding
  review itself quoted, with a note such as: "The quotes for this code come from page 1, a scan or photo of a page, and were not matched to
  the file word for word. Compare them with the page before approving." A quote that is chosen opens its page, and nothing is
  marked there.
- What never changes: every code, diagnosis, status, reason, question, answer, decision and approval; the stored citations; the cost
  and the model's name of every run; the stored files. Nothing is sent again and nothing is paid. A code that was ready stays ready.
- They have no second reading and no box. Those come only with a new coding round, and CPT Studio offers one on a finished document
  only when a person answers one of its open questions or corrects its date of service. A finished scan with neither gets a second
  reading only if its file is uploaded again, as a new document that is coded and paid for. One of the three, f312283b, still waits for
  two answers. If they are given after the install, the round they start has the second reading and the boxes; if before it, that
  round is made by release 5.0 and changes at the install as the others do.
- Its PDF report: the stored one stays in the list, marked "Earlier", and downloads as it was. Asked for again, a new one is made with
  the right quotes: no AI request, one report counted. A record bundle carries the newest stored PDF, so the old one until a new one
  is made. The Excel file prints no quotes and stays as it is.
- A code for which the coding review gave no words of its own would show "No passage of the document is quoted for this code.", with no
  note, and stay as it was. None of the 53 is one: each has at least one quote of its own.
- Every other document coded before looks as it did: typed PDFs, Word files, pasted text, and scans with no typed line at all.

**Scans coded after the install.**
- The same scan now shows the coding review's own quotes, and Claude Opus 5.6 looks for each of them again on the page image, as it
  already did for a scan with no text at all. A ready code whose quotes were not every one found on the page waits for a person. So
  more codes of such scans can ask for a review than before: that is the check doing its work. Only codes and diagnoses that are ready
  or need review have this second look, and so a box; one that waits for an answer, or is not supported, shows its quotes with the note to
  compare them with the page.
- A quote that this second reading found is marked with a box on the page, and the page says whose mark it is: "Marked on page 1,
  where the second reading of the page image found this quote. The mark is that reading's, not a match to the file." Where it gave
  no place, the page opens with nothing marked and says so, as before.
- A ready code for which such a line was all that was cited, and for which the coding review gave no quote of its own, waits for a person
  too: "CPT Studio shows no quote for this code, so it waits for your review: find it in the document before approving." A code that
  never had a citation or a quote is as it was: "No passage of the document is quoted for this code."

**Any PDF, Word file or photo coded after the install,** typed ones too. A ready code with no citation that may rest on a page CPT Studio
could not look at waits for a person: "CPT Studio could not look at every page of this file, so this code waits for your review."

**Everyone.** No button, page or other word of a member's screen moves. An open page goes on working (the client build stays
customer-2026-12-19): it shows the right quotes the next time it loads a document, and draws the boxes once it is reloaded. In CPT
Studio's admin site, the page of one document counts the quotes with a place and the codes that wait for one of the two new reasons.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new (GET and HEAD, the GI
  agent's own sign-in and sign-out).
- After install, on the owner's funded Anthropic account, billing off: a scan with a typed line at its edge now has one more send in
  each round that codes it, the second reading of its quotes on claude-opus-5-6, about 3 to 5 US cents by the lead's estimate for a scan of
  two or three pages. The one such send live had made by 2026-12-22 cost $0.027, for a file of two pages with quotes from one (D1278); the
  paid check's four, of two and three pages, with the places asked for, cost 4 to 5 cents each (D1291). The whole file is sent, so a longer
  scan costs more: about 10 cents at twelve pages, by the size of the other reads of such a file on live (D1295). A scan with no text at all
  already had this send. Every other document costs what it did.
- The second reading adds about half a minute to a round that has it: the paid check's four sends took 92 seconds in all (D1291).
- A document's ceiling stays 25 US dollars, and the second reading reserves against it before it is sent, like every other send. A
  reserve is never a charge. Where the ceiling does not leave room for it, the reading is not made and the codes it was for wait for a
  person, as in release 5.0.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  its ACT_MINUTES line: r1's build time, its pip layer built or cached as it says (PIP_LAYER_SECONDS), plus the converter,
  the pre-app reads, app and verify; never the rehearsal's warm rebuild).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 1762 of 1762 passed; summary sha256 5a14272bfba30bce` - the whole runner at the revision: tests/run_tests.sh e39a44bbe97e633dd1a12aa2467c91084ba92ea0 /opt/meddoc-pro/.worktrees/cpt-opus56-followup-20261222, after the repoint's --apply (REPOINT-RECORD-20261222T152306Z.md) and derive/sha_list_r51.py; and the whole mutation batch at the revision, tests/run_mutants.sh in 8 parts at once (--only, every id in exactly one part, the test database's part after run_tests.sh had ended): 213 of 213 breakages caught by their own check, each restored sha256-equal, their 32 unbroken controls passed, every file of the package unchanged by each part (lead/proof/prove.py, sha256 b48e35fa37f2f054; /home/claude/cpt-r51-act-20261222/lead/proof/e39a44bbe97e/result.json, sha256 ddefa64e35561fff; /home/claude/cpt-r51-act-20261222/lead/proof/e39a44bbe97e/console.log, sha256 3b4ead28b9c4da76). For e39a44bbe97e
- CANDIDATE_TREE: main_diff_r51.sh with the revision e39a44bbe97e against itself: the line after `diff rc` 0 (console /home/claude/cpt-r51-act-20261222/release/act/main-diff-r51-20261222T152313Z.console, sha256 8058d6ab7611bcb6) - an identity by design: the candidate (act_r51.sh's, release_r51.json's and derive_r51.py's) is since repoint_r51.py's move (REPOINT-RECORD-20261222T152306Z.md) the revision itself, whose tree 8fa01b5e7a9642e1829fe2588fe1697429304932 is the pull request's final head's, 3014df191918481a09fbb5de3f0a2c75a5289a81; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r51.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the whole suite as CI runs it, on the revision's own tree: the pull request's cpt-studio run 51071878214 checked out 603ea0053f76561afb6be494aacbea9374f863a6, GitHub's test merge of its head 3014df191918 into main, whose tree 8fa01b5e7a9642e1829fe2588fe1697429304932 is the revision's; main's own run on the revision still went at this fill, and is read to completed/success before the act's first phase (CI_CITATION). Success: the Django suite - Ran 6575, OK (skipped=31); identity - Ran 30, OK; the release 3 list - Ran 438, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1537, OK (skipped=29); verification - Ran 59, OK; ops/test_walk.cjs 126 passed of 140, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r51-act-20261222/lead/ci/cpt-studio-3014df191918481a09fbb5de3f0a2c75a5289a81.log, sha256 83b8e26a0fe5cef0). CI skips every browser test (BROWSER_GATE)
- BROWSER_GATE: run, not carried: app.js and styles.css move, so nothing of release 5.0's result stands for them. Here, on the clean head 3014df191918, 2026-12-22T13:39:59Z to 2026-12-22T14:15:35Z: the 13 Chromium modules with Playwright, each piece its own process and database, eight at a time, all exit 0, 114 tests, all OK, none skipped (test_lists 64, test_session_news 5, test_dictation_walk 3, test_dictation_page_browser 33, test_ax_browser 1, test_bulk_layout_browser 1, test_d820_browser 1, test_empty_box_browser 1, test_hold_browser 1, test_redraw_browser 1, test_room_browser 1, test_stall_browser 1, test_place_browser 1; test_lists was run once more with the browser on, for its two tests that need it; /home/claude/cpt-scan-quotes-20261222/lane-l/final3/RESULT.txt, sha256 4d6a78d40ca99944); ops/test_walk.cjs with Playwright 183 of 183, none skipped, and the page tests 1128 of 1128 in five files (/home/claude/cpt-scan-quotes-20261222/lane-l/final3/js-test_walk.log, sha256 38ad4b27ddd303d8; js-app.test.log, sha256 0d75908742c1143d; js-billing.test.log, sha256 042690a7d12a7cd3; js-bulk.test.log, sha256 12cc30f78f481810; js-dictation.test.log, sha256 cea91f86fb03a022; js-main_parity.test.log, sha256 3cb542d34ba9d8ea). The revision's cpt-studio/ is that head's, file for file (git diff --name-only 3014df191918 e39a44bbe97e -- cpt-studio is empty at this fill). Of the whole run, 369 pieces, 369 passed at the first time. As CI runs the walk, without Playwright: 126 passed of 140, 14 skipped (/home/claude/cpt-r51-act-20261222/lead/ci/cpt-studio-3014df191918481a09fbb5de3f0a2c75a5289a81.log, sha256 83b8e26a0fe5cef0) (app.js and styles.css move, so the browser tests are run on the release's own tree - none of
  release 5.0's is carried for them)
- CI_CITATION: read 2026-12-22T15:50:05Z by full SHA (e39a44bbe97e633dd1a12aa2467c91084ba92ea0; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r51-act-20261222/lead/ci/main-reading-20261222T155003Z.txt, sha256 a76d1b19e923d673): CI (push) run 51094065697 (2026-12-22T15:20:02Z to 2026-12-22T15:49:57Z, attempt 1); secrets-scan (push) run 51094065728 (2026-12-22T15:20:02Z to 2026-12-22T15:20:47Z, attempt 1) - each completed/success on that SHA; cpt-studio (push) run 51094065733 on that SHA still going at this reading (from 2026-12-22T15:20:02Z): NOT YET A PASS. The merge commit's tree is 8fa01b5e7a9642e1829fe2588fe1697429304932 (git, at this fill), the very tree the pull request's three runs ran on: GitHub's own test merge 603ea0053f76561afb6be494aacbea9374f863a6 of the head 3014df191918 into main 4cc60220c9e0, named by each run's checkout (/home/claude/cpt-r51-act-20261222/lead/merge/tested); cpt-studio passed on it (below), and main's own run is read to completed/success before the act's first phase, or the act waits (DECISIONS D1262 point 2, release 5.0's rule kept; its reading goes into the act's report). The pull request #1600's runs at its final head 3014df191918481a09fbb5de3f0a2c75a5289a81, read 2026-12-22T15:40:35Z by full SHA and by branch (/home/claude/cpt-r51-act-20261222/lead/ci/pr-reading-20261222T154034Z.txt, sha256 4846bafb141ad75f): CI (pull_request) run 51071878180 (2026-12-22T13:39:36Z to 2026-12-22T14:02:15Z, attempt 1); cpt-studio (pull_request) run 51071878214 (2026-12-22T13:39:36Z to 2026-12-22T15:40:12Z, attempt 1); secrets-scan (pull_request) run 51071878216 (2026-12-22T13:39:36Z to 2026-12-22T13:40:16Z, attempt 1) - each completed/success; the required checks before the merge of 2026-12-22T15:19:57Z, cpt-studio after it (DECISIONS D1266 point 3 and D1280)
- REHEARSAL_RESULT: PASS - `rehearsal_r51.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r51-act-20261222/rehearsal-1; the lead's run; r1 built as cpt-r51-test:e39a44bbe97e from e39a44bbe97e633dd1a12aa2467c91084ba92ea0, r0 as cpt-r51-test:b3d1b21b71e4 from release 5.0) after its selftest (15:23:18Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 15:23:19Z, its verdict at 15:28:41Z: REHEARSAL PASS - every GATE line of both logs a PASS, 70 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 13, forward 22, bulk 8, back 15, again 12 gates passed, 0 failed; the load lines m 14, s 95, b 116 and f 212, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 5.0 served with the same nine, its own (D1273); no model moves; PIP_LAYER_SECONDS e39a44bbe97e: 16 cached; IMAGE_BUILD_TIME e39a44bbe97e: docker build 4.7 s; ACT_MINUTES 2 (68 s, measured on the test copy: image 4.7 s - r1's build -, PIP_LAYER_SECONDS 16 s added (r1's pip layer: 16 cached); the teardown at 15:28:43Z (the images cpt-r51-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 5adc379b1e765523 and harness/logs/rh.log sha256 7f4fe8cfd1889145
- PAID_CHECKS_RESULT: The second reading that says where it found each quote (D1281; result D1291): PASSED. On 2026-12-22 from 12:05:13Z to 12:06:45Z, never live, four made-up documents of ten quotes each were sent once each on claude-opus-5-6, by the requests the app itself builds at fe7263331f23. All 40 answers were the ones the key gives: none of the 8 quotes with one fact changed was said to be on its page, and none of the 32 others was missed. All 32 places lay on their quote's own words (31 of the 31 the rule counts, 8 of 8 on the scan like the ones seen on live), the farthest a tenth of a line off. The lead also looked at the boxes drawn on all nine pages (D1291, D1292): each lay on its quote's words. So the box ships as built. The money: $0.192948 for the four. The carry: the check ran on the code of the candidate this package was derived at, so it holds for the revision if the second reading's request does not move between the two; the repoint's record names every path that moved. Not tried: handwriting, crowded tables, very small print, photographs, a real doctor's document, and a whole coding round, for the quotes were written for the check. One run of each document is one sample. (its rule was written before its first send, and how the evidence carries to the
  revision is said there: PAID-CHECKS.md)
- MODEL_ACCESS_RESULT: read with the INSTALLED key itself, inside release 5.0's act: the app's own free token count naming claude-opus-5-6, in a throwaway container of release 5.0's image, answered COUNTED at 2026-12-22T11:23:24Z (/home/claude/cpt-r50-act-20261222/release/act/model-access-20261222T112321Z.txt, sha256 ce43b1e402ee8c34). No key was copied or rotated since: no receipt of a secrets phase is later than that reading (the names of the install receipts, read at this fill), and this act runs none. What that does not say is that the account still may at the hour of this act: so the same free count is made again inside the act, after image and converter and before app, in a container of the revision's image (no document, nothing generated, nothing billed); an unanswered count is made again; refused, or never answered, app does not run. The owner was told of it (OWNER_TOLD). For the revision e39a44bbe97e (what is known at the commit of the live key's account and claude-opus-5-6.
  **The act has its own condition beside it, before app: one free token count naming claude-opus-5-6, made with the
  installed key and answered**, as release 5.0's act made it (RUNBOOK-r51.md item 11.3). No model moves here; the count shows,
  minutes before the switch, that the installed key still answers and has credit. Refused or not made, app does not run)
- CODED_BEFORE_SCANS: 4 documents, in 6 rounds, 65 codes and diagnoses, by the lead's read-only count on live at 2026-12-22T17:34:29Z (ids, page numbers and statuses alone, by the revision's own bare_pages; /home/claude/cpt-opus56-20261221/r51-live-read/RESULT-20261222T173429Z.txt, sha256 643fb69ebe0c51df): 6b6a6eac round 1 and 2, af449a42 round 1 and 2, de7204a5 round 1, f312283b round 1. Each of them loses its citations and shows the coding review's own quotes; every one has at least one. Stored reports of these documents: 0. Of 30 rounds with a page check record, in 11 documents, the others show what they show now; no status, answer, decision or count moves. Second readings on live: 2 made, 2 answered; rounds not finished with one already made: 0 (the documents coded before the install that show other quotes after it, read on live
  by ids and numbers alone, no document's words opened: the count of 12:12:52Z on 2026-12-22, said above, taken again)
- HELD_CHECK_RESULT: held_check_r51.sh b3d1b21b71e4e55db1c7a614e09a14a6e685d77e e39a44bbe97e633dd1a12aa2467c91084ba92ea0, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-opus56-followup-20261222, as lead/after_merge.sh reads gives it; held_check_r51.sh 5d7543a34796a303; its output /home/claude/cpt-r51-act-20261222/release/act/held-check-e39a44bbe97e-20261222T152310Z.txt, sha256 dca943f8b4eea51e, 38 lines, its stderr empty), its last line `possibly held: 0`: first-parent merges #1600 #1599; 12 runtime files (12 under cpt-studio/: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 80 files; 33 declarations and reports naming a runtime file of the range - 5 report(s) (not held by kind) and 28 declarations, each with every named revision an ancestor of the running revision, and no READ IT line: the four judged by name for releases 4.3 to 5.0 (20261129-quillmd-front-page.md, 20261130-cpt-studio-db-swap-restore.md, 20261202-cpt-studio-db-swap-restore.md, 20261205-cpt-studio-db-swap-restore.md) name the installer and none of the files that move, each read at the revision at this fill - the installer does not move in this range (git diff -- cpt-studio/ops/install.py is empty); no POSSIBLY HELD line
- MAIN_DIFF (reading 1): main_diff_r51.sh /opt/meddoc-pro/.worktrees/cpt-opus56-followup-20261222 e39a44bbe97e633dd1a12aa2467c91084ba92ea0 origin/main --fetch at 2026-12-22T17:34:52Z: fetch rc 0, origin/main e39a44bbe97e633dd1a12aa2467c91084ba92ea0, the line after `diff rc` 0 (console /home/claude/cpt-r51-act-20261222/release/act/main-diff-r51-20261222T173452Z.console, sha256 f2862ee8139427df)
- OWNER_TOLD: 2026-12-22T15:30:13Z (line 36465 of the session's transcript, the last message of its turn, 3684 characters, sha256 ec5debe32b48a02566e163b87903fc0ef837f4e40a4486e8e0ac88e2f801aa57, its text kept at /home/claude/cpt-r51-act-20261222/lead/told/told-1.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 36465, 2026-12-22T15:30:13Z) in the transcript read through line 37890 at this fill (the reader positive-controlled: from line 1 it reads the owner's 3 messages of the session)

## Baseline (read-only, `2026-12-22T17:34:50Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r51.sh are binding)

baseline_r51.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r51.sh, baseline_diff_r51.sh and
post_check_r51.sh hold the declared baseline file to this block byte for byte). Its chain, release 5.0's baseline_r50.sh at
its pin and the chain under it, and baseline_r51.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max
0 and memory.max 536870912, exit 0: release 4.5's act report):

    read_at 2026-12-22T17:34:50Z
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
    login_attempts 270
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
    last_audit coding.round_done 2026-12-22T17:06:13Z 1717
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
    r1_table studio_accessrecord 1304
    r1_table studio_accessrecordrepeat 92
    r1_table studio_securityevent 43167
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 29
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 0
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870912 shm 134217728
    encounters_coded 156
    encounters_round_state_outside_eight 2
    jobs_code_active 0
    table_rows studio_encounter 245
    table_rows studio_providerrun 693
    table_rows studio_codinground 196
    table_rows studio_accessrecord 1304
    table_bytes studio_encounter 311296
    table_bytes studio_providerrun 20054016
    table_bytes studio_codinground 2318336
    table_bytes studio_accessrecord 1630208
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-21T19:17:06Z
    last_maintenance_weekly 2026-12-16T19:06:08Z
    web_db_connections 4
    web_db_connection_ages 317,286,256,43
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
    r42_security_events dictation.sweep 43088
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
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-18T06:58:43.560974347Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r51.sh holds it before app
and post_check_r51.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:e39a44bbe97e;
  converter replaces release 5.0's converter with the revision's image.
- app: the migrate applies nothing - no row of the database moves (no table, column, content type, permission, index or
  beat row; the stored states recomputed, none changed; no export made; no stored page check, reading or status touched); the
  containers web and worker replaced 9151 -> 9150, each given the nine names of "Coding models at install:" beside release 5.0's
  seven feature settings, and nothing moved in either environment but CPT_STUDIO_RELEASE_SHA, the image's own, which names the
  revision (CPT_STUDIO_CONCURRENT_DOCUMENTS 8 and CPT_STUDIO_DOCUMENT_CEILING_USD 25 as before); the worker started with the same
  memory cap and swap (2560m) and every other limit of either container release 5.0's; quillmd-cpt's upstream to 9150
  (STAGE_9150); release 5.0's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads - written after the
  post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r51.py's list, which pre_app_r51.sh,
baseline_diff_r51.sh and post_check_r51.sh all carry - are not compared by number; post_check_r51.sh alone sets aside
r4_table studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r51.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r51.sh judges every sweep since the Baseline reading by its content (its
standing counts one set throughout, every other count 0). Release 4.3's r43_bulk_rate - the bulk upload's rate windows -
falls with no member's use when the daily maintenance removes the windows older than a day, so baseline_compare_r51.py
before app and post_check_r51.sh after it take it as a count that may only fall (a rise DIFFERS). Release 5.1 declares no
row (it adds no migration, imports no reference data and provisions nothing), so every other row of the reading is
unchanged - the studio migrations (32, 0032_codinground_page_facts last), release 4.2's dictation rows (content types 17,
permissions 68, the indexes as read), release 4.3's other five bulk rows, release 4.4's rows, release 4.5's rows (the count of
stored page checks among them), release 4.6's rows (every workspace's Dictation switch row and category, workspace by workspace -
r46_access and r46_workspace; the eyes accounts' password rows), release 4.8's rows (the anesthesia accounts' password rows and
every other account's digest - r48_password_*), the reference sources and their facts (10 and 81,792 after release 4.8's act) -
and the clinical counts - encounters, documents, rounds, runs, answers, decisions, exports, dictations - identical, and the
members and accounts as before (a password changed in the window is a finding).

## After the install: the live check (ordinary use, not a phase)

After post_check_r51.sh ends `post-check exit 0`: `live_check_r51.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 5.0's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk, read
first as the agent and held to that count; the review dialog's hidden page paragraph; release 4.6's plain page words, its
upload name rule and the shell's accept list; release 4.7's quote check words; release 4.8's anesthesia words; and one row of
release 5.1's own, the sentence beside a mark that the second reading placed) - every word cut from the revision's own app.js,
never retyped. /api/session with the revision's client header (customer-2026-12-19) 200
and release 4.7's (customer-2026-12-18) 409 client_outdated: the client build does not move, so a page of release 5.0 left
open goes on working. The shell names the revision's hashed app.js and styles.css, which moved, with billing.js, bulk.js and
bulk.css, and the revision's hashed dictation.js and dictation.css are read by their URLs - HEAD, signed out: no page the agent
may open names them - each 200 and immutable, those that did not move by release 5.0's own names (app.js 6754fcd273ad, styles.css 100ec5fa47e4, dictation.js 2b4f351fcbc5, dictation.css 44daf502d3e1, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f - app.js and styles.css moved, the others release 5.0's own; each the md5 (first 12) of the revision's blob, recomputed at this fill). The live
check opens no document and sends nothing new as the GI agent: no route was added, and the GI agent sends no POST but its own
sign-in and sign-out. It does not see a coding model - the nine are the post-check's, read in app's receipt and in both
containers -, nor a quote, a box or a second reading, which only a document would show, nor the admin site's page of a document,
which only an operator may open. No live walk is planned: the new mark shows only on a scan coded after the install, a paid round,
and what shows it before is the branch's browser tests (BROWSER_GATE) and the paid check, sent from a test copy
(PAID_CHECKS_RESULT), never a real doctor's visit (AGENTS.md: production verification); no account the lead can sign in with on live may dictate
(release 4.4's act report; D689). The post-check log it takes is the newest post-check-r51-<stamp>.log in act/ (release
4.6's review, R3: a later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r51-act-20261222/release/live_check_r51.py --tree
<act>/cpt-studio --revision e39a44bbe97e633dd1a12aa2467c91084ba92ea0 --mode live --agent-credentials <the GI agent's flat file> --post-check-log
<the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r51.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 5.0 printed them
(no route added); any 5xx of the new web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; every account's password hash, membership and workspace; the
studio and dictation migrations; release 4.2's dictation tables, their rows and every workspace's switch row; release
4.3's bulk rows; release 4.4's, release 4.5's, release 4.6's and release 4.8's rows; every reference source and its facts;
the stored codes, statuses, quotes, citations, page checks, reports and exports (no export made, no stored PDF made again at
install); the seven feature settings; the nine coding models; the coding figures; the client build and every static file but app.js
and styles.css; the speech key's copy and the coder's copy (unrotated; read only by
the application's own loaders: app's two checks of their form, the worker, and the one free token count); every variable of
the web's and the worker's environment but CPT_STUDIO_RELEASE_SHA, the image's own - no name added and none taken out; every limit
of the web and the worker; nginx's quillmd vhost and every co-tenant; the database container; /etc/cpt-studio/; release 5.0's image
(kept: the switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; the free token count of claude-opus-5-6
with the installed key answered, and PRE-APP PASS, before app (no migration pending, release 5.0's pair on 9151 with 8
documents at once and its worker the declared 2560m cap, no job queued or running, release 4.6's and 4.8's rows as their use
left them); verify ok; post-check exit 0 (no row moved but the set-aside ones; THE NINE CODING
MODELS as declared in app's receipt and in both containers, none missing, none more; the seven feature settings in the
receipt and both containers and neither check's effort; the coding figures 8 and 25; the worker's memory cap and swap the
declared ones; every workspace's switch row as before; release 5.0's pair replaced 9151 -> 9150); live check exit 0; the
access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 5.0's pair serves throughout; the new converter speaks the converter's protocol -
  release 5.0's worker takes any CPT Studio converter that runs: install.py converter_problem with no revision).
- From app on: `act_r51.sh switch-back` to release 5.0's kept pair, its web on 127.0.0.1:9151 (`--provider-mode disabled
  --coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`), after
  switchback_read_r51.sh and a recorded decision; quillmd-cpt back to STAGE_9151. Nothing of the database is undone - there
  is no migration, and release 5.0 reads every row release 5.1 writes. Its limits, the ones a person would meet told to the owner before the commit:
  1. release 5.0's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer) - Dictation Studio shows, nothing is
     transcribed or written, until a forward install; Try again and Write it again fail unavailable with nothing sent; it
     codes 8 documents at once and runs its worker under 2560m, as before;
  2. an unknown coding run touched since app refuses it until the owner reconciles on admin.quillmd.com (release 4.2's
     limit, kept); an unknown read of the specialty check or of the quote check does not. Release 5.0 runs the date stage, so
     a batch waiting for its date never refuses it;
  3. NO MODEL MOVES BACK, because none moved. The switch-back gives release 5.0's web and worker the line "Coding models before"
     above, release 5.0's own nine read from its own installer in git - refused before anything starts if they cannot be read -,
     and its receipt records them (`coding_models`): the same nine as the line at install. So it is no way back from
     claude-opus-5-6, which both releases ask for the same sends;
  4. every document queued for coding, or still in its specialty check, stops: the switch-back's close ends its round, and it goes on
     only by a person's Resume, or by Try again where a reading of it had failed. One whose coding reads have begun is finished first -
     the switch-back waits for the worker, up to 60 minutes - and keeps its codes; on a scan its quotes are then not read again, so the
     ready codes that rest on them wait for a person. A document of a bulk upload still waiting for its date of service is not stopped:
     release 5.0's worker reads the date and codes it by itself. What a resumed round has paid for is kept - the specialty check's reads,
     and a first reading, whose second goes to the model that made the first (R49-4) -, but for limit 5. Try again starts a new round,
     which reads the document again, under either release;
  5. A SECOND READING BOUGHT BY RELEASE 5.1 IS NOT KNOWN TO RELEASE 5.0. Its question has other words, and release 5.0 looks for a
     paid one by the whole request (its studio/quotecheck.py _reading; studio/jobs.py kept_check). So a round stopped after that
     reading was sent and before the round was done has it asked and billed again when a person resumes it: once, about 3 to 5
     cents, never a coding read. For codes that were cited on a scan's fax line release 5.0 makes no second reading, so there it is not
     bought again and what was paid is left unused. A finished round is never asked again;
  6. SCANS READ AS THEY DID BEFORE THIS RELEASE. A scan with a fax line shows that line again as the quote of each code it was cited
     for, with no note and no second reading beside it, also where release 5.1 made one; no box is drawn anywhere. Nothing stored is
     lost, and an install of release 5.1 shows it again. A code that release 5.1 held for a person stays held; on a scan with a fax line
     the page no longer says why, and for one of the two new reasons it says so nowhere. A PDF made by release 5.1 of such a scan reads
     "Earlier"; asked for again, the report shows the fax line as the quote.
     Scans coded after the switch-back have the old fault again. Every other document, its codes, decisions and reports are as they
     were; no anesthesia practice closed, no page told to reload (one client build on both sides).
  switchback_read_r51.sh lists the runs, rounds and documents of limits 2, 4, 5 and 6 by id before the decision: of limit 6 the rounds
  with a box, the codes held for one of the two new reasons (decided since or not) and the PDFs, not a code held because a quote was not
  found, nor the scans coded before this install, which CODED_BEFORE_SCANS names.
- An app that did not end exit 0, or whose log has no exit line: its receipt first, then ops/INSTALL.md's Recovery notes for the
  state it names - a new pair that already serves is kept and app run again; rollback-app, by hand through the door, only for
  the layouts named there, the database judged row by row first (RUNBOOK-r51.md item 12).

## Known limits

- **Codes coded before the install are not held**: a code of such a scan that was ready stays ready, though nothing has looked for
  its quotes again. Its note asks the person to compare them with the page; a decision already made on it stands. Holding codes that
  a practice may have finished with would change its records, and this release changes none.
- **What stays as it was on a scan** (the ruling's own limits). A code also cited on a typed page keeps that passage alone, and its
  quotes from the scanned page are neither shown nor read again. A scan with words typed on it outside its edges, such as an
  electronic signature, keeps what it had. A passage is judged by its first page, the only one stored. A code that quotes both a typed
  page and a scanned one is not read again (release 4.7's R47-3); its note stands. On a page CPT Studio could not look at, a code
  that cites a fax line is still a cited one; the document's own warning stands over every code. A page that the page check passes
  over without an error, or does not count (a PDF whose pages it counts fewer than the coding service does), counts as looked at. A scan
  coded before release 4.5 has no page check, so nothing of it changes.
- **A page of pictures with a word or two of type is taken for such a scan** (the ruling's R51-1). The page check cannot tell two photos
  captioned in a word each, or a chart whose title stands at its very foot, from a scan with a stamp or a fax line. A code cited on
  such words alone shows the coding review's own quotes - looked for again where each of them names such a page, else with the note to
  compare them with the document - and waits when it has none.
- **The box is the second reading's own word.** It can be off, or missing, or a tall strip or a large block over other words too, and
  nothing else rests on it: no code, status, note or report changes with one. What it was tried on is PAID_CHECKS_RESULT's: made-up
  pages, each sent once.
- **A round stopped at its second reading before the switch** has that reading asked again, in the new words, when a person resumes
  it. The lead counted none on live on 2026-12-22 at 12:12Z: live had made one second reading in all, and its round was finished.
  pre_app_r51.sh counts them again and prints their ids; one would cost a few cents, and only if it is resumed. In a round of this
  release, too, quotes can be asked about a second time, a few cents, once: after a pass that stopped, where the next look at the file
  reads more of its pages, the quotes already asked about are asked about again with the new ones (D1293).
- **A document in line at the switch goes on under this release.** pre_app_r51.sh requires no job queued or running, so this is a
  document sent in the minutes between its reading and the switch, against the stay-off. What it has paid for is kept, but for the
  second reading of the limit above.
- **The list of downloads gives the wrong reason for an old PDF.** It says "Earlier: made before a later decision or coding review; it
  may not show the current codes". For the PDFs that this release makes earlier the codes are the same; what moved is the words shown
  as quotes. The sentence is older than this release, and it is left as it is.
- **The document search**, which is off (AUTO_ANSWER) and had never taken an answer from a document when the ruling was written, can
  still take a fax line for a passage. Whoever switches it on settles that first.
- **The live key's access to claude-opus-5-6** was read by release 5.0's act on 2026-12-22 at 11:23:24Z, answered. It is read once more
  before app because the read is free and what it guards is every practice: were the account refused the model or out of credit, coding
  would stop everywhere, and a switch-back would not help, because release 5.0 asks the same model. No script of the package makes the
  count or would say it was not made.
- **Release 5.0's limits on how documents are coded still stand**, all but one: they are in its own declaration
  (docs/foundation/mutations/20261222-cpt-studio-release-5-0-install.md), and the one this release repairs is the scan that carries
  one machine-readable line. The ones that touch this release: every paid test was made on made-up documents, one run each, and no real
  doctor's document was tried. Very poor scans were tried little: two pages, one made-up note, both read right (D1285); handwriting,
  dense tables and small print on such a page were not. The bulk upload's date reads and the document search stay on claude-fable-5-2,
  because nobody has tested them on claude-opus-5-6. A request that claude-opus-5-6 declines may be answered by claude-opus-5-5,
  claude-opus-5 or claude-opus-4-8, and is recorded so. The word "Opus" standing alone is not taken out of a customer's page.
- **The switch-back's limits above** are read in release 5.0's code beside release 5.1's (its customer.py, pagecheck.py, quotecheck.py,
  jobs.py, exports.py and install.py). What a page and a report show after it was also run, with each release's own functions, on
  fifteen made-up rounds, with release 5.1's code as it stood at M0. The rehearsal makes the switch-back itself, on a test copy where nothing is coded. It was never made on the
  live host with this pair.

## What is not claimed

- That the second reading is always right, on a real page or a made-up one, or that its box is exactly on the words: its evidence is
  PAID_CHECKS_RESULT's, and the first real scan is a member's.
- That any code is better or worse for this release: how codes are made does not move.
- That every fault in what is shown on a scan is found. CODED_BEFORE_SCANS counts the kind that was seen; the limits above name what
  is known to be left.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so, or the paid check until PAID_CHECKS_RESULT says
  so.
- That the live check exercises a coding round, a second reading or a box, or that any check of this act does.

## Stop conditions

Release 5.0's: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act under this declaration (After a
PRE-APP STOP); a coding model missing, extra or other than the declared line stops the act at its first preflight when the
revision's installer holds it, and is an UNEXPECTED line of the post-check when app's receipt or either container does; the
free token count of claude-opus-5-6 with the installed key refused, or not made, stops the act before app; an UNEXPECTED
line or any exit but 0 in the post-check or the live check keeps the QUIET-HOLD and the stay-off until judged; a 5xx of the
new web in its first hour but /health/ is STOP AND JUDGE; an objection of the owner's to a told item stops the act before
the next phase up to app (after app, the lead decides the switch-back before the live check); MAIN_DIFF 1 stops before the
commit or the merge; a baseline reading that baseline_r51.sh judges SWAP RESET (its exit 5) is restored under its own ruled
act before any number of it is used.

## The window

STAY_OFF_FROM Tuesday 22 December 2026, 16:20 UTC = Tuesday 22 December 2026, 08:20 Pacific (PST), until the owner is told the install finished; WINDOW Tuesday 22 December 2026, 16:45 to Tuesday 22 December 2026, 18:45 UTC = Tuesday 22 December 2026, 08:45 to Tuesday 22 December 2026, 10:45 Pacific (PST) (the phases about 2 minutes on the test copy,
about 5 on live by release 5.0's act; the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-21T19:17:06Z and last_maintenance_weekly 2026-12-16T19:06:08Z (baseline_r51.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r51-act-20261222/lead/before-told/baseline-r51-before-told-20261222T152849Z.exit -, its stderr empty, read_at 2026-12-22T15:28:49Z - 1 min 24 s BEFORE the told message (15:30:13Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r51-act-20261222/lead/before-told/baseline-r51-before-told-20261222T152849Z.txt, lines 332 and 333, sha256 9a6b852b0988bc27, its swap limit held): a daily at the same time of day (19:17:06Z) falls outside the WINDOW (2026-12-22T16:45Z to 18:45Z); the weekly ran Wednesday 16 December 2026 19:06Z and falls next on Wednesday 23 December 2026 19:06Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at 2026-12-22T15:30:13Z (line 36465 of the session's transcript, the last message of its turn, 3684 characters, sha256 ec5debe32b48a02566e163b87903fc0ef837f4e40a4486e8e0ac88e2f801aa57, its text kept at /home/claude/cpt-r51-act-20261222/lead/told/told-1.md); no changing phase up to app starts after the
window's end.
