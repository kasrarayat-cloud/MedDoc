# Prospective declaration: CPT Studio release 6.0 (092e31de84f3 to 019b5b58c1be), Dictation finished by agents - blue/green over release 5.2 with the site kept online: no request of coding moved, no coding model moved, no migration, no reference data, no new package, four static files and the client build moved, no provisioning, no nginx change, billing off, Dictation switched on where it already is and nowhere else

<!-- DRAFT. It becomes docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). The lead commits it - never the package's preparation. Every upper-case name
in double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read); act_r60.sh refuses the
committed declaration while one is left. The binding lines below - the revision, the pair this act replaces, the act
checkout in parentheses, the package as run, the feature, coding-model, coding-figure, worker-memory, billing and
payment lines (no approval line: billing is off), the three Dictation lines (and NO access line: release 6.0 runs no
access act), the stages, the Baseline block, the database container's line below it and the deltas table (NO row:
release 6.0 declares no database delta) - are read by act_r60.sh, pre_app_r60.sh, baseline_diff_r60.sh,
post_check_r60.sh and live_check_r60.py in exactly these forms. Written from release 5.2's draft and its committed
declaration (docs/foundation/mutations/20261223-cpt-studio-release-5-2-install.md); the draft's own consistency is held
by tests/t_decl_r60.py and tests/t_docs_r60.py. The package was derived at M0 (REPOINT-r60.md names it); repoint_r60.py
moves it to the release PR's merge commit on main, from which the revision's placeholders are filled
(PLACEHOLDERS.md). -->

Authority: the owner's order of 2026-12-24, in their own words - "then go ahead and finish the dictation as far as you know no more old
rules with 20K codes use ai agents to handle things remmeber and dont forget no more oldmoney way also for dictaioin we use like top 10 in
us world wide and put it into out dictaion liabrary and is should be autoamted dected when doctor trying to make procedure with patiernt or
on report we have to support tables schudle any hting that related to any category of medical but not with old ruels and coding a lot with
agents" (D1304); the ruling recorded for this release (docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md: DA-1, agents
hear, write and check the note; DA-2, a library of the ten documents doctors make most in each specialty; DA-3, the kind of document is
heard automatically and the doctor may choose another; DA-4, a table or a schedule in any document of any specialty; DA-5, a mistake is
cured by an instruction, another agent's read or the doctor's edit, never by a rule that reads language in code; DA-6, Dictation is switched
on where it is off by acts of their own, after this one; DA-7, the doctor can always write the document themself; DA-8, every member of the
practice can download a signed note's files, the owner's D452; DA-9, what Dictation costs is shown on the operator's Spending page); the
lead's D1305 and D1307 (the design as built, its test, its review), D1308 (the last two reviews), D1309 (what DA-7 to DA-9 add) and D1310
(what the reviews of that part changed, and its known limits); and D458 (no questions: decide, do, record; money, keys and deletion of data
stay the owner's). Standing authority (AGENTS.md: build, prove, ship, record); the ruled act through the door,
`scripts/run-ruled-mutation.sh`.

## Delta shipped (release 5.2's installed revision to the revision)

`092e31de84f3ada54b238f43632f6f0865da710e..019b5b58c1becb61bb450e69b460227b19325c0a`: 309 files changed, 63786 insertions(+), 95050 deletions(-) - 299 under cpt-studio/ (299 files changed, 62062 insertions(+), 95041 deletions(-)), 9 under docs/ and 1 under .github/ (git diff --shortstat, read at this fill); of the application Dictation moves (56 files new, 20 changed, 67 gone under dictation/) and of studio/ api.py, client_contract.py, console.py, customer.py, physician_report.py, record_bundle.py, static/studio/app.js, static/studio/ops.css, templates/studio/ops_spending.html (a signed note's files for the practice's members, what Dictation costs on the operator's Spending page, the console's labels and the client build); nothing under studio/fable/, no studio/jobs*, worker*, coding*, prompts* or models* file, no migration, requirement, reference file, deploy file, setting or Dockerfile line; first-parent merges #1609 (019b5b58c, feat/dictation-everyday-20261224, release 6.0's second part: 41 files changed, 1739 insertions(+), 265 deletions(-)), #1608 (cc534770a, feat/dictation-agents-20261224, its first: 294 files changed, 60570 insertions(+), 94979 deletions(-)), #1607 (b51727342, release 5.2's act report, docs alone: 4 files changed, 273 insertions(+)), #1605 (2ca6df9d2, release 5.2's declaration, docs alone: 1 file changed, 979 insertions(+)) and #1604 (b5db60307, release 5.1's act report, docs alone: 5 files changed, 419 insertions(+)); release_r60.json re-derived at the revision by repoint_r60.py - written from DELTAS-r60.md and `git diff --shortstat 092e31de84f3... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 5.2 named (DIFF_MERGES: release 6.0's own two, #1608, feat/dictation-agents-20261224, and
#1609, feat/dictation-everyday-20261224, and pull requests of documents alone, release 5.2's declaration (#1605) and its act report (#1607)
among them). Nothing outside cpt-studio/ is built or installed by this act.

Why: the note path Dictation has had since December is coded rules around one writer (dictation/note/, 11,699 lines of Python). It offers
27 kinds of note, one of them with tables, and nobody has used it on live (D1303). The owner ordered it finished by agents.

What moves: (1) how Dictation makes a note (dictation/). Four steps of agents, one send each: HEAR which document was dictated, only when
the doctor chose no kind; WRITE it; CHECK every line against the words the doctor confirmed; FIX what the check found, and check once more.
December's coded path (dictation/note/, its templates) is removed. claude-opus-5-6 writes, checks and corrects; claude-haiku-5-5 hears the
kind. The two names stand in the code (dictation/agents/steps.py, AGENTS), in no line of the installer. (2) The library: the ten
documents doctors make most in each of 49 specialties, ten general ones and ten schedules, 510 kinds in all, each with its usual headings
and tables, an example to the writer and never a form to fill (dictation/library.py, dictation/notetypes/). (3) The Dictation page
(dictation.js, dictation.css and its template), on which the doctor can also write the document themself: the words they confirmed become
it, and nothing is sent for that (DA-7). (4) The client build, customer-2026-12-19 to customer-2026-12-24, which app.js and dictation.js
name on every request. (5) The operator's console: its words beside Dictation's events, and what Dictation costs, on the Spending page
(studio/console.py, the page's template and ops.css; DA-9). (6) The installer's words of the routes: `check-again` takes the place of
`check-lines`, and `by-hand` is new (ops/install.py ROUTE_WORDS). (7) The coded document of a signed dictated note: every member of the
practice can download the note's PDF and Word file from it, and that document's zip and the practice's export hold both (studio/customer.py,
studio/record_bundle.py, app.js; DA-8). With them tests and documents, and the December path's own test tools taken out. The files are named
in DELTAS-r60.md.

What does not move: everything that writes, asks or reads a request of coding (studio/fable/, studio/jobs.py, studio/specialty.py,
studio/quotecheck.py, studio/pagecheck.py, studio/dates.py and the worker's commands among it);
every coding model; the installer's seven feature settings, its documents at once (8), its worker's memory (2560m) and the one byte of
memory + swap that release 5.2 gave every container; NO migration (studio stays at 0032_codinground_page_facts, dictation at
0007_choose_mode: release_r60.json migrations.pending []); requirements.txt, the Dockerfile and every file of deploy/; and of Dictation what
the ruling keeps: the recording, the confirmed words, the signature, the hand-off of the signed text to coding, discard, the deletion of audio
after its days, the 3 US dollars a dictation may cost, one send at a time and never twice, the eight states, who may dictate, and made-up
patients alone. The PDF and the Word file of a signed note stay too, drawn by a newer form of their own (note-pdf@4, note-docx@4).

Revision to install: `019b5b58c1becb61bb450e69b460227b19325c0a`, the merge commit on main of release 6.0's second branch (feat/dictation-everyday-20261224, on top of
the first, at the final head cf05f24d7c119b9f772b11862087b49d0007a723, its tree the final head's on the install paths: REPOINT-r60.md). Release 5.2's installed
revision, the pair this act replaces: `092e31de84f3ada54b238f43632f6f0865da710e` (installed 2026-12-23, D1299: image cpt-studio:092e31de84f3
= sha256:a20be4f65154ad68d99f2ff0371f9f966c0e910224ec2ff8d15a2ddb1e4ef104, its web on 127.0.0.1:9151 behind STAGE_9151 since its own app's
blue/green switch, 9150 -> 9151 at 01:50:29Z, app-20261223T020053190625Z.json; read before app by pre_app_r60.sh: the running web's and
worker's revision labels, the web on 127.0.0.1:9151; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r60-act-20261224), every phase through /home/claude/cpt-r60-act-20261224/release/act_r60.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision 019b5b58c1becb61bb450e69b460227b19325c0a --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r60.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r60.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r60.sh its
own four, a difference a bound stop): act_r60.sh 3c71fb862c04f5ad, pre_app_r60.sh 7f013d28d478cbf4, post_check_r60.sh
0a2d28b94d91996a, baseline_r60.sh 2514414f16f3c0d9, baseline_compare_r60.py c03578c419398a3b,
baseline_diff_r60.sh 6fa1edc0f9c3eb29, live_check_r60.py d7dc31a245d0d49e, access_report_r60.sh ae87f6157721d9a6,
and the reads made around the act, held_check_r60.sh 6126e3ebdc50f3c9, main_diff_r60.sh dc66bbf5a397bb57 and
switchback_read_r60.sh 48b94acf9d873496; release 5.2's baseline_r52.sh 779b4796d438dbff, unchanged, run by
baseline_r60.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r60.sh and post_check_r60.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The
agent's flat file the live check reads is made by release 4.4's own script, run by its path and unchanged (RUNBOOK-r60.md
item 6): it stands in no binding paragraph of release 6.0 and is never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The revision's installer's seven literals - release 5.2's, unchanged: release_r60.json seven_settings; AUTO_ANSWER off,
so no D-F-45 line; neither check's effort given, each the coder's: a container or an installer that names
CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 5.2.)

Coding models before: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
(NO MODEL MOVES: the two lines hold the same nine. The line at install is the model of each coding send as the revision's
installer writes it (install.py CODING_MODELS) into the web, the worker and every one-shot but the image phase's own checks of
the image. The line before is release 5.2's own nine: what release 5.2's post-check read in its web and its worker
(2026-12-23, 02:01:34Z), and what a switch-back gives them again, read from release 5.2's own installer in git. By name:
CODER_MODEL is what a send with no name of its own would take; READER, CHECKER and QUOTE_CHECK are a document's own round,
QUOTE_CHECK the second reading of its quotes; SPECIALTY is the check that a document is the practice's own specialty; ANSWER is
the document search, which is off (AUTO_ANSWER); DATE is the bulk upload's date reads; ANESTHESIA is an anesthesia round's
reader, checker and quote check; ANSWERED is the reader and the checker of a round made after the practice answered a question
or corrected the date of service. Dictation's agents are none of the nine: their two models stand in the code (above), and
pre_app_r60.sh reads them in the image itself. Held: decl_precheck_r60.sh both lines to release_r60.json before the commit; act_r60.sh the
revision's own nine to the line at install at every phase, so a difference stops the act at its first preflight;
post_check_r60.sh app's receipt's coding_models and the web's and the worker's environment to the line at install after app
- a name missing, a name more or another model is an UNEXPECTED line.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 5.2's, unmoved: 8 documents at once, the installer's own INSTALLED_FIGURES, and the settings' 25 US dollars a
document; the revision's installer gives every container it starts the same, a switch-back's earlier pair too. Read from
release_r60.json coding_figures and held: pre_app_r60.sh to the running web's and worker's environment before app,
post_check_r60.sh to app's receipt's coding.figures and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354561`.
Worker memory at install: `memory=2684354560 memory_swap=2684354561`.
(The two lines are the same: 2560m (the lead's D1097) and, as memory + swap, the one byte more that release 5.2's act gave every container
(R52-3), which leaves the worker no swap and stays through a daemon-reload of the host. The revision's installer keeps WORKER_LIMITS
('2560m', 256, '1g') and the byte; derive_release_r60.py refuses any other pair, at M0 and at the repoint's --final. Held: pre_app_r60.sh the
running worker to the line before app, post_check_r60.sh the worker app starts to the line at install - with the web's, the converter's and
the database's own two numbers, in each of the four the cgroup's memory.swap.max 0 and, in all but the database, MemorySwapMax=1 in the
systemd unit -, decl_precheck_r60.sh both lines to release_r60.json.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by releases 4.3 to 5.2, unchanged here: app's line names both modes live again, under the same authority
file. No "Dictation access at install:" line - release 6.0 runs no access act; act_r60.sh and post_check_r60.sh refuse such a line. The five
practices that have Dictation keep it. The workspaces with no Dictation switch row - every workspace whose r46_access row reads none in the
Baseline: five after release 5.2's act, a bariatrics-weight-loss, an orthopedic-surgery, a gastroenterology, the eyes practice's and the
anesthesia practice's - stay off through this act; DA-6 switches them on afterwards, by a declaration of its own.)

The stages: STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` and
STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 5.2's, 5939fd71656a... and 994705fe8e61..., deploy/ unchanged since
release 5.2; quillmd-cpt holds STAGE_9151 before app, written by release 5.2's own app at its S3, 2026-12-23 01:50:29Z;
app's S3 writes STAGE_9150).

## The phases, in order (act_r60.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 5.2's on 9151).
2. `image` - the revision's image `cpt-studio:019b5b58c1be`, built as the installer builds it, on baseline_diff_r60.sh's BASELINE PASS at
   most 900 s old. Its requirements are release 5.2's, so its requirements (pip) layer is a cache hit only if release 5.2's act-built layer
   survived (COPY's key is the file's bytes and mode), else it is built again from the same pins - pip install against PyPI, WITH the
   network. About 18 s for that layer: the rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said
   which). A download that fails ends this phase alone: nothing of live has changed, and the phase is run again once the network answers,
   after a new preflight and a new BASELINE PASS at most 900 s old.
3. `converter` - the revision's converter (sealed, no network), replacing release 5.2's. After it, and before the next
   preflight, the lead's free token counts of claude-opus-5-6 and claude-haiku-5-5 with the installed key (MODEL_ACCESS_RESULT's condition;
   no phase, nothing generated, nothing written).
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r60.sh, not a phase - PRE-APP PASS: NO migration pending; live holds no dictation; in the image itself, asked once with no
   network, no database and no secret, Dictation's library - 51 groups (49 specialties, general documents, schedules), 510 kinds, release 1 -
   and its four agents on the two models above, and pypdf 7.4.2 and sqlparse 0.6.1; the database's limit as release 5.2 left it; the serving
   pair release 5.2's, its coding figures and its worker's memory the lines before; no job queued or running and no send in flight)
   then `app` - `--coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live
   --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (applies nothing), the blue/green switch 9151 ->
   9150, the new pair given the nine coding models of the line above beside release 5.2's seven feature settings, 8 documents at once and
   its worker the 2560m cap, the stored states recomputed (none expected to change).
6. `verify` - read-only, holding app's availability gate.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase, and no db phase. No phase before `app`
touches the web, the worker or the database. `converter` replaces the container that turns a Word file into a PDF; a conversion asked for in
those few seconds fails as busy and can be retried (ops/INSTALL.md).

## What the owner and members see after the install

**Everybody reloads once.** The client build moves (customer-2026-12-19 -> customer-2026-12-24): a page left open from before the install is
told so at its next request, and works again after a reload.

**Coding does not change** for anybody: no page of a document, word, button, code, status, price or report of it moves, and no document is
read again. One kind of document gains something, and live holds none: the coded document of a signed dictated note. It is called "Dictated
note" on its page and in its report, and every member of the practice can download the note's PDF and Word file there, as printed at signing
(DA-8); each download is recorded. A document of a kind that is never coded (a letter, a schedule and a few others) still opens for its
doctor alone. On the operator's Spending page what Dictation costs stands apart from coding's figures, which stay as they are, and a
dictation that is discarded or deleted still counts there (DA-9). What an operator destroys, a document or all that a practice holds, leaves
that page with what it cost, as the coding of a document always has.

**A doctor who has Dictation meets the new Studio.** They speak as before and confirm the words as before. They may choose the kind of
document, any of the 510, or let it be heard from what they said; either way they see which one it was taken for and may choose another. The
note comes back written and checked against their words. What the check doubts is listed under "Please check" at the top, and marked at its
line where it has one. It stays open until the doctor answers it in that list: they take its correction, press Change it where a line is
only questioned, or press Keep it as it is. Deleting the line settles it too; any other edit of the line does not (D1308). A correction that
puts a line in, or moves one, is offered only until something in the document changes: after that the doubt stays without it, marked "Found
before the last change", and the page offers "Have it corrected": the correcting agent is given what is open, but for what only the doctor
can settle, and one more check follows, two paid sends (D1310). They can type into any line, put a heading in, ask for a change in words, or
have the note written again; and they can always write the document themself, from the words they confirmed (DA-7). While a send that was
lost waits for an operator, the page offers nothing that would send for that dictation, and says so; what they can do themself stays,
signing too. A table or a schedule stands wherever they dictated one. They sign as before, the signed text goes on to coding, and the PDF
and the Word file keep their page. A letter, a schedule and eleven other kinds that are not billed by themselves (DELTAS-r60.md section 6
names them) are never coded, and the page says so before Sign. Those doctors are in the five practices that have Dictation today. The other
five see no Dictation, as now, until their own act.

**Made-up patients only.** That does not change: the page asks for the doctor's word on it at each dictation, and nothing but the owner's two
vendor contracts and the open list in dictation/owed.py lifts it.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new (GET and HEAD, the GI
  agent's own sign-in and sign-out).
- After install, on the owner's funded Anthropic account, billing off: no request of coding moves, so a document costs what it did, and a
  document's ceiling stays 25 US dollars. A dictation costs less than the December path did: in the lead's test nine whole notes cost 0.029
  to 0.158 US dollars of AI each, 0.085 on average, against about 0.50 before (D1305), speech not counted; the ceiling of a dictation stays
  3 US dollars.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  its ACT_MINUTES line: r1's build time, its pip layer built or cached as it says (PIP_LAYER_SECONDS), plus the converter,
  the pre-app reads, app and verify; never the rehearsal's warm rebuild). On live, release 5.2's phases took 12 min 56 s from the image's
  start to verify's end, ten of them app's wait for the old web's connections, which ran to its bound of 600 s (D1299).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 1984 of 1984 passed; summary sha256 27affa469c4c49b0` - the whole runner at the revision: tests/run_tests.sh 019b5b58c1becb61bb450e69b460227b19325c0a /opt/meddoc-pro/.worktrees/cpt-r60-read-20261224, after the repoint's --apply (REPOINT-RECORD-20261224T142103Z.md) and derive/sha_list_r60.py; and the whole mutation batch at the revision, tests/run_mutants.sh in 13 parts at once (--only, every id in exactly one part, the test database's part beside run_tests.sh, the two kept apart by the package's own lock around that database): 302 of 302 breakages caught by their own check, each restored sha256-equal, their 36 unbroken controls passed, every file of the package unchanged by each part (lead/proof/prove.py, sha256 c75388085313688b; /home/claude/cpt-r60-act-20261224/lead/proof/019b5b58c1be/result.json, sha256 8259e68127806c1f; /home/claude/cpt-r60-act-20261224/lead/proof/019b5b58c1be/console.log, sha256 dda0dfa0d2f06117). In the first pass, everything at once, not all of it ended clean: run_tests (repoint_apply exit 1 : subprocess.TimeoutExpired: Command '['bash', '/home/claude/cpt-r60-act-20261224/release/scratch/test-work-20261224T142829Z/repoint_apply/package/tests/run_tests.sh', '4545454545454545454545454545454545454545', '/opt/m); that was run again whole and alone on the same revision and package, and is what is counted here (lead/proof/again.py, sha256 f1f1e07839f3f9c7; the first logs are under /home/claude/cpt-r60-act-20261224/lead/proof/019b5b58c1be/first/). For 019b5b58c1be
- CANDIDATE_TREE: main_diff_r60.sh with the revision 019b5b58c1be against itself: the line after `diff rc` 0 (console /home/claude/cpt-r60-act-20261224/release/act/main-diff-r60-20261224T142201Z.console, sha256 4ea017b495befd5c) - an identity by design: the candidate (act_r60.sh's, release_r60.json's and derive_r60.py's) is since repoint_r60.py's move (REPOINT-RECORD-20261224T142103Z.md) the revision itself, whose tree d4f721e31b989fe1e21ad9d67e36af1c0d4cefcd is the pull request's final head's, cf05f24d7c119b9f772b11862087b49d0007a723; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r60.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the whole suite as CI runs it, on the revision itself: main's own cpt-studio run 51602066407 checked out 019b5b58c1becb61bb450e69b460227b19325c0a (tree d4f721e31b989fe1e21ad9d67e36af1c0d4cefcd), success: the Django suite - Ran 5452, OK (skipped=29); identity - Ran 30, OK; the release 3 list - Ran 438, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1523, OK (skipped=29); verification - Ran 59, OK; ops/test_walk.cjs 126 passed of 140, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r60-act-20261224/lead/ci/cpt-studio-019b5b58c1becb61bb450e69b460227b19325c0a.log, sha256 2653515421192664). CI skips every browser test (BROWSER_GATE). Read before the merge of the second part, limits kept on purpose, none about what a document says (D1310): at the dictation's money limit, or where sending is not allowed, a change asked for in words and "Have it corrected" fail and the page does not name the limit (nothing is sent, no finding is lost, Sign stays held back); a request in words that failed is dropped unsaid when "Have it corrected" is pressed; the card of a move whose line stays where it is says "to move at the beginning" (10 of 10,982 made-up cards); an editor kept open over a newer check made in another window answers that check's finding of the same number; a send whose outcome and its fallback could both not be written says "looked at" for at most ten minutes; in a dictation of more than 400 sentences a paragraph break inside a joined line is not kept; a line the doctor takes out lets two lines meet that the check did not see beside each other. "Have it corrected" and the check of a document the doctor wrote themself were never sent to the real agents
- BROWSER_GATE: run, not carried: here, on the clean head cf05f24d7c11, 2026-12-24T14:00:11Z to 2026-12-24T14:32:56Z: the 13 Chromium modules with Playwright, 24 pieces, each its own process and database, 6 at a time: 91 tests, all OK, none skipped (test_lists 64, test_session_news 5, test_dictation_walk 1, test_dictation_page_browser 12, test_ax_browser 1, test_bulk_layout_browser 1, test_d820_browser 1, test_empty_box_browser 1, test_hold_browser 1, test_redraw_browser 1, test_room_browser 1, test_stall_browser 1, test_place_browser 1; /home/claude/cpt-r52-20261222/logs/r60-browser-cf05f24d7/RESULT.txt, sha256 81bc81f548b81151); ops/test_walk.cjs with Playwright 183 of 183, none skipped, and the page tests 1028 of 1028 in five files (/home/claude/cpt-r52-20261222/logs/r60-browser-cf05f24d7/js-test_walk.log, sha256 3b243c3ce4a8357e; js-app.test.log, sha256 e8329211646a7e32; js-billing.test.log, sha256 c32fe3e161f354ad; js-bulk.test.log, sha256 1c148cfd1d525c27; js-dictation.test.log, sha256 14d20743c6d0982b; js-main_parity.test.log, sha256 036e6268fbcf92ac). 23 of the 24 pieces passed at the first time; test_lists: one of its 64 tests held a count of the documents list to 70 ms and read 76.8 ms while six browser pieces ran beside it, so the speed limit was missed under load and no answer was wrong (alone 1 time, passed). The revision's cpt-studio/ is that head's, file for file (git diff --name-only cf05f24d7c11 019b5b58c1be -- cpt-studio is empty at this fill). As CI runs the walk, without Playwright: 126 passed of 140, 14 skipped (/home/claude/cpt-r60-act-20261224/lead/ci/cpt-studio-019b5b58c1becb61bb450e69b460227b19325c0a.log, sha256 2653515421192664) (dictation.js, dictation.css, app.js and ops.css move, so the browser tests are run on this release's own
  tree: none of release 5.2's is carried for them)
- CI_CITATION: read 2026-12-24T15:48:07Z by full SHA (019b5b58c1becb61bb450e69b460227b19325c0a; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r60-act-20261224/lead/ci/main-reading-20261224T154806Z.txt, sha256 9b75cd52a1bf0a28): CI (push) run 51602066395 (2026-12-24T14:12:31Z to 2026-12-24T14:35:07Z, attempt 1); secrets-scan (push) run 51602066344 (2026-12-24T14:12:31Z to 2026-12-24T14:13:14Z, attempt 1) - each completed/success on that SHA; cpt-studio (push) run 51602066407 (2026-12-24T14:12:31Z to 2026-12-24T15:47:25Z, attempt 1) completed/success on that SHA. The pull request #1609's runs at its final head cf05f24d7c119b9f772b11862087b49d0007a723, read 2026-12-24T15:55:17Z by full SHA and by branch (/home/claude/cpt-r60-act-20261224/lead/ci/pr-reading-20261224T155516Z.txt, sha256 4706e40aec1aa066): CI (pull_request) run 51597693905 (2026-12-24T13:46:01Z to 2026-12-24T14:08:30Z, attempt 1); cpt-studio (pull_request) run 51597693870 (2026-12-24T13:46:01Z to 2026-12-24T15:18:32Z, attempt 1); secrets-scan (pull_request) run 51597693900 (2026-12-24T13:46:01Z to 2026-12-24T13:46:50Z, attempt 1) - each completed/success; the required checks before the merge of 2026-12-24T14:12:28Z, cpt-studio after it (DECISIONS D1266 point 3 and D1280); they ran on GitHub's test merge eefe7884664110c90b05d0e14c07f82575ce81f8, whose tree d4f721e31b989fe1e21ad9d67e36af1c0d4cefcd is the merge commit's
- REHEARSAL_RESULT: PASS - `rehearsal_r60.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r60-act-20261224/rehearsal-1; the lead's run; r1 built as cpt-r60-test:019b5b58c1be from 019b5b58c1becb61bb450e69b460227b19325c0a, r0 as cpt-r60-test:092e31de84f3 from release 5.2) after its selftest (14:22:21Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 14:22:21Z, its verdict at 14:27:59Z: REHEARSAL PASS - every GATE line of both logs a PASS, 70 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 13, forward 22, bulk 8, back 15, again 12 gates passed, 0 failed; the load lines m 16, s 96, b 120 and f 211, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 5.2 served with the same nine, its own (D1273); no model moves; PIP_LAYER_SECONDS 019b5b58c1be: 18 cached; IMAGE_BUILD_TIME 019b5b58c1be: docker build 4.9 s; ACT_MINUTES 2 (72 s, measured on the test copy: image 4.9 s - r1's build -, PIP_LAYER_SECONDS 18 s added (r1's pip layer: 18 cached); the teardown at 14:28:01Z (the images cpt-r60-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 3c778fa478942f16 and harness/logs/rh.log sha256 541838f14514c479
- PAID_CHECKS_RESULT: none is needed on live: no request of coding moves, and Dictation is for made-up patients alone (PAID-CHECKS.md).
- MODEL_ACCESS_RESULT: both models answered the INSTALLED key: claude-opus-5-6 in release 5.2's act, the app's own free token count in a throwaway container of release 5.2's image, COUNTED at 2026-12-23T01:49:39Z (/home/claude/cpt-r52-act-20261222/release/act/model-access-20261223T014936Z.txt, sha256 56e837c720ab72d8); and claude-opus-5-6 and claude-haiku-5-5 on 2026-12-24, when the branch's own agents wrote, checked and heard made-up dictations with that key, bound by its path as the worker has it (43 settled sends, /home/claude/cpt-dict-agents-20261224/paid/LEDGER.jsonl, sha256 185b9bcbeac9c7d6). No key was copied or rotated since: no receipt of a secrets phase is later than that count (the names of the install receipts, read at this fill), and this act runs none. What that does not say is that the account still may at the hour of this act: so a free count naming each of the two is made inside the act, after image and converter and before app, in a container of the revision's image (no document, nothing generated, nothing billed); an unanswered count is made again; refused, or never answered, app does not run. The owner was told of it (OWNER_TOLD). For the revision 019b5b58c1be (what is known at the commit of the live key's account and the two models.
  **The act has its own condition beside it, before app: one free token count naming claude-opus-5-6 and one naming claude-haiku-5-5, each
  made with the installed key and answered** (RUNBOOK-r60.md item 11.3). Live has never asked for claude-haiku-5-5, so the count is the first
  sign that its account may; for claude-opus-5-6 it shows, minutes before the switch, that the installed key still answers and has credit.
  Either refused or not made, app does not run)
- HELD_CHECK_RESULT: held_check_r60.sh 092e31de84f3ada54b238f43632f6f0865da710e 019b5b58c1becb61bb450e69b460227b19325c0a, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-r60-read-20261224, as lead/after_merge.sh reads gives it; held_check_r60.sh 6126e3ebdc50f3c9; its output /home/claude/cpt-r60-act-20261224/release/act/held-check-019b5b58c1be-20261224T142144Z.txt, sha256 5fcefb47ee5127eb, 69 lines, its stderr empty), its last line `possibly held: 6`: first-parent merges #1609 #1608 #1607 #1605 #1604; 164 runtime files (163 under cpt-studio/, the others: .github/workflows/cpt-studio.yml: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 82 files; 64 declarations and reports naming a runtime file of the range - 14 report(s) (not held by kind) and 44 declarations, each with every named revision an ancestor of the running revision, and 5 READ IT lines, each judged by name and NOT HELD (each names of this range cpt-studio/ops/install.py alone): docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done); docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261222-cpt-studio-db-no-swap-one-byte.md (the database's no-swap limit in the form that lasts, done); and one POSSIBLY HELD line, judged by name and NOT HELD: docs/foundation/mutations/20261223-cpt-studio-release-5-2-install.md, release 5.2's own install declaration, its act done on 2026-12-23 (its report stands in this range): the one revision it names that is newer than the running one is b5db60307e3c, main as its item 8 read it, which moves 5 documents and no other file. This range moves of the installer only the words of two routes its log reader knows (check-lines, now check-again; by-hand, new): it overtakes none of them
- MAIN_DIFF (reading 1): main_diff_r60.sh /opt/meddoc-pro/.worktrees/cpt-r60-read-20261224 019b5b58c1becb61bb450e69b460227b19325c0a origin/main --fetch at 2026-12-24T16:17:13Z: fetch rc 0, origin/main 019b5b58c1becb61bb450e69b460227b19325c0a, the line after `diff rc` 0 (console /home/claude/cpt-r60-act-20261224/release/act/main-diff-r60-20261224T161713Z.console, sha256 54da148132ae39e8)
- OWNER_TOLD: 2026-12-24T15:56:27Z (line 123926 of the session's transcript, the last message of its turn, 4618 characters, sha256 d5552e7d3a57f6f97bfd061507a6d96e4abab1cb2a5e47f326d5012c8fe7a5da, its text kept at /home/claude/cpt-r60-act-20261224/lead/told/told-1.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 123926, 2026-12-24T15:56:27Z) in the transcript read through line 124804 at this fill (the reader positive-controlled: from line 1 it reads the owner's 3 messages of the session)

## Baseline (read-only, `2026-12-24T16:17:10Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r60.sh are binding)

baseline_r60.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r60.sh, baseline_diff_r60.sh and
post_check_r60.sh hold the declared baseline file to this block byte for byte). Its chain, release 5.2's baseline_r52.sh at
its pin and the chain under it, and baseline_r60.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max
0 and memory.max 536870912, exit 0), and its db_hostconfig row holds the database's numbers as they have stood since 2026-12-22 (memory
536870912, memory_swap 536870913), which pre_app_r60.sh requires:

    read_at 2026-12-24T16:17:10Z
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
    login_attempts 272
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
    last_audit coding.round_done 2026-12-22T17:06:13Z 169858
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
    r1_table studio_accessrecord 1306
    r1_table studio_accessrecordrepeat 94
    r1_table studio_securityevent 48755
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
    table_rows studio_accessrecord 1306
    table_bytes studio_encounter 311296
    table_bytes studio_providerrun 20054016
    table_bytes studio_codinground 2318336
    table_bytes studio_accessrecord 1630208
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-23T19:18:12Z
    last_maintenance_weekly 2026-12-23T19:06:11Z
    web_db_connections 4
    web_db_connection_ages 1003,972,637,242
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
    r42_security_events dictation.sweep 48671
    r42_security_events dictation.access_set 5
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
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-18T06:58:43.560974347Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r60.sh holds it before app
and post_check_r60.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:019b5b58c1be; converter replaces release
  5.2's converter with the revision's image, its two numbers release 5.2's (1610612736 and 1610612737 bytes).
- app: the migrate applies nothing - no row of the database moves (no table, column, content type, permission, index or
  beat row; the stored states recomputed, none changed; no export made; no dictation, for live holds none); the
  containers web and worker replaced 9151 -> 9150, each given the nine names of "Coding models at install:" beside release 5.2's
  seven feature settings, and nothing moved in either environment but CPT_STUDIO_RELEASE_SHA, the image's own, which names the
  revision (CPT_STUDIO_CONCURRENT_DOCUMENTS 8 and CPT_STUDIO_DOCUMENT_CEILING_USD 25 as before); every limit of either container release
  5.2's - the web 1073741824 and 1073741825, the worker 2684354560 and 2684354561, memory.swap.max 0 in each one's own cgroup;
  quillmd-cpt's upstream to 9150 (STAGE_9150); release 5.2's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads - written after the
  post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r60.py's list, which pre_app_r60.sh,
baseline_diff_r60.sh and post_check_r60.sh all carry - are not compared by number; post_check_r60.sh alone sets aside
r4_table studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r60.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r60.sh judges every sweep since the Baseline reading by its content (its
standing counts one set throughout, every other count 0). Release 4.3's r43_bulk_rate - the bulk upload's rate windows -
falls with no member's use when the daily maintenance removes the windows older than a day, so baseline_compare_r60.py
before app and post_check_r60.sh after it take it as a count that may only fall (a rise DIFFERS). Release 6.0 declares no
row (it adds no migration, imports no reference data and provisions nothing), so every other row of the reading is
unchanged - the studio migrations (32, 0032_codinground_page_facts last), release 4.2's dictation rows (content types 17,
permissions 68, the indexes as read; every table of a dictation 0 rows), release 4.3's other five bulk rows, release 4.4's rows, release
4.5's rows (the count of stored page checks among them), release 4.6's rows (every workspace's Dictation switch row and category, workspace
by workspace - r46_access and r46_workspace; the eyes accounts' password rows), release 4.8's rows (the anesthesia accounts' password rows
and every other account's digest - r48_password_*), the reference sources and their facts (10 and 81,792) -
and the clinical counts - encounters, documents, rounds, runs, answers, decisions, exports, dictations - identical, and the
members and accounts as before (a password changed in the window is a finding).

## After the install: the live check (ordinary use, not a phase)

After post_check_r60.sh ends `post-check exit 0`: `live_check_r60.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 5.2's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk, read
first as the agent and held to that count; the review dialog's hidden page paragraph; release 4.6's plain page words, its
upload name rule and the shell's accept list; release 4.7's quote check words; release 4.8's anesthesia words; and release 5.1's,
the sentence beside a mark that the second reading placed) - every word cut from the revision's own app.js,
never retyped. Release 6.0's: /api/session with the revision's client header (customer-2026-12-24) 200
and release 5.2's (customer-2026-12-19) 409 client_outdated - a page of release 5.2 left open is told to reload. The shell names the
revision's hashed app.js, which moved, with styles.css, billing.js, bulk.js and bulk.css, and the revision's hashed dictation.js and
dictation.css, which moved, are read by their URLs - HEAD, signed out: no page the agent
may open names them - each 200 and immutable, those that did not move by release 5.2's own names (app.js 22c7b83990c3, styles.css 100ec5fa47e4, dictation.js 1abb88cb5a24, dictation.css c5a97239433e, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f - app.js, dictation.js and dictation.css moved, the others release 5.2's own; each the md5 (first 12) of the revision's blob, recomputed at this fill). The live
check opens no document and sends nothing new as the GI agent, which sends no POST but its own sign-in and sign-out: the two routes that are
new, a dictation's `check-again`, which takes the place of `check-lines`, and its `by-hand`, are asked for by no row, because to that agent,
which may never dictate, every route of Dictation is unknown. No row asks for ops.css either, the fourth file that moves: it stands on the
operator's pages alone. It does not see a coding model, one of Dictation's agents, a library or a limit: pre_app_r60.sh and the post-check
read those, in the image, in app's receipt and in the containers themselves. No live walk is planned: no account the lead can sign in with
on live may dictate (release 4.4's act report; D689), and a real doctor's visit is never one to test with (AGENTS.md: production
verification - never a real doctor's visit); what stands for it is the branch's browser tests (BROWSER_GATE), which walk the new page from
the first word to the signature, and the agents' own test (D1305, D1307). The post-check log it takes is the newest
post-check-r60-<stamp>.log in act/ (release 4.6's review, R3: a later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r60-act-20261224/release/live_check_r60.py --tree
<act>/cpt-studio --revision 019b5b58c1becb61bb450e69b460227b19325c0a --mode live --agent-credentials <the GI agent's flat file> --post-check-log
<the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r60.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 5.2 printed them
but for one route renamed (`check-again` for `check-lines`) and one new (`by-hand`); any 5xx of the new web in its first hour but /health/
is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; every account's password hash, membership and workspace; the
studio and dictation migrations; release 4.2's dictation tables, their rows and every workspace's switch row; release
4.3's bulk rows; release 4.4's, release 4.5's, release 4.6's and release 4.8's rows; every reference source and its facts;
the stored codes, statuses, quotes, citations, page checks, reports and exports (no export made, no stored PDF made again at
install); the seven feature settings; the nine coding models; the coding figures; every static file but app.js, dictation.js, dictation.css
and ops.css; the speech key's copy and the coder's copy (unrotated; read only by the application's own loaders: app's two checks of their
form, the worker, and the two free token counts); every variable of the web's and the worker's environment but CPT_STUDIO_RELEASE_SHA, the
image's own - no name added and none taken out; every limit of the web, the worker and the converter; nginx's quillmd vhost and every
co-tenant; the database container, its two numbers and its limit among them; /etc/cpt-studio/; release 5.2's image (kept: the switch-back's
way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; the free token counts of claude-opus-5-6 and
claude-haiku-5-5 with the installed key answered, and PRE-APP PASS, before app (no migration pending; no dictation on live; the image's own
library, agents and two package versions; the database's numbers 536870912 and 536870913 with memory.swap.max 0; release 5.2's pair on 9151
with 8 documents at once and its worker the declared memory before, no job queued or running, release 4.6's and 4.8's rows as their use left
them) and the lead's own read of no dictation right before it; verify ok; post-check exit 0 (no row moved but the set-aside ones; no
dictation counted by app just before the switch; THE NINE CODING MODELS as declared in app's receipt and in both containers, none missing,
none more; the seven feature settings in the receipt and both containers and neither check's effort; the coding
figures 8 and 25; pypdf 7.4.2 and sqlparse 0.6.1 in the web and in the worker themselves; the web's, the worker's and the converter's two
numbers one byte apart, memory.swap.max 0 in each one's cgroup and MemorySwapMax=1 in each one's systemd unit, which a daemon-reload of the
host puts back; every workspace's switch row as before; release 5.2's pair replaced 9151 -> 9150); live check exit 0; the access report
clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 5.2's pair serves throughout; the new converter speaks the converter's protocol -
  release 5.2's worker takes any CPT Studio converter that runs: install.py converter_problem with no revision).
- From app on: `act_r60.sh switch-back` to release 5.2's kept pair, its web on 127.0.0.1:9151 (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`); quillmd-cpt back to STAGE_9151. Before it the
  lead asks the members of the five practices with Dictation to stay off, takes the read of switchback_read_r60.sh and records the decision
  on it. act_r60.sh refuses a decision that does not name the newest read, a read more than 900 s old or cut off halfway, and one that
  holds a dictation in flight which the decision does not name. Nothing of the database is undone - there is no migration. Its limits, the
  ones a person would meet told to the owner before the commit:
  1. release 5.2's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer) - Dictation Studio shows, December's page again, and nothing is
     transcribed or written, until a forward install; Try again and Write it again fail unavailable with nothing sent; it
     codes 8 documents at once and runs its worker under 2560m, as before;
  2. an unknown coding run touched since app refuses it until the owner reconciles on admin.quillmd.com (release 4.2's
     limit, kept); an unknown read of the specialty check or of the quote check does not. Release 5.2 runs the date stage, so
     a batch waiting for its date never refuses it;
  3. NO MODEL MOVES BACK, because none moved. The switch-back gives release 5.2's web and worker the line "Coding models before"
     above, release 5.2's own nine read from its own installer in git - refused before anything starts if they cannot be read -,
     and its receipt records them (`coding_models`): the same nine as the line at install. So it is no way back from
     claude-opus-5-6, which both releases ask for the same sends;
  4. every document queued for coding, or still in its specialty check, stops: the switch-back's close ends its round, and it goes on only
     by a person's Resume, or by Try again where a reading of it had failed. One whose coding reads have begun is finished first - the
     switch-back waits for the worker, up to 60 minutes - and keeps its codes; on a scan its quotes are then not read again, so the ready
     codes that rest on them wait for a person. A document of a bulk upload still waiting for its date of service is not stopped: release
     5.2's worker reads the date and codes it by itself. What a resumed round has paid for is kept: the specialty check's reads, a second
     reading of its quotes, and a first reading, whose second goes to the model that made the first (R49-4). Try again starts a new round,
     which reads the document again, under either release;
  5. A NOTE MADE BY RELEASE 6.0 CANNOT BE READ BY RELEASE 5.2. Its notes have another form, and release 5.2 does not know the two new steps
     (`check_note`, `fix_note`). Of a dictation made here, what happens there depends on where it stands. SIGNED: its PDF and Word files open
     and its coded document stands. IN REVIEW: the page says that the note could not be written and offers Try again or Discard, and Sign is
     refused; while nobody presses either button it is kept for its 30 days, and a forward install opens it again as it was, so its doctor is
     told to leave it alone. STILL BEING RECORDED, OR FINISHED AND WAITING FOR ITS WORDS: once finished it ends as failed with nothing sent,
     the recording is kept, and Try again works after a forward install. WAITING TO BE WRITTEN: it ends as failed with nothing sent, and can
     be written again after a forward install. BEING CHECKED OR CORRECTED: it stays at "Writing the note" ("Writing the document" in release
     6.0), under a forward install too, and only Discard is left: its doctor dictates it again. So none may be in flight at a switch-back,
     and switchback_read_r60.sh says so first; live holds no dictation at install. A signed note whose coding still waits - none can, while
     billing is off - is coded by release 5.2 only if its kind is one of the four general ones whose names both libraries use;
  6. NOTHING STORED OF CODING READS OTHERWISE. No file that writes, asks or reads a request of coding moved, so release 5.2 reads every code,
     quote, reading, box, note of the coder's, page check, report and decision as release 6.0 does, and looks for a paid answer by the same
     words; no anesthesia practice closed. An open page reloads once: release 5.2's web answers a page of release 6.0 with its 409.
     switchback_read_r60.sh lists the runs and rounds of limits 2 and 4, and the dictations of limit 5, by id before the decision.
- The no-swap limit stays through a switch-back: this release's installer makes it, as release 5.2's own does, so release 5.2's web and
  worker are started with the one byte too, and the database keeps its number. The switch-back itself reads no number and no cgroup of the
  database, so a reset of that limit does not hold it up: the limit is restored afterwards.
- An app that did not end exit 0, or whose log has no exit line: its receipt first, then ops/INSTALL.md's Recovery notes for the
  state it names - a new pair that already serves is kept and app run again; rollback-app, by hand through the door, only for
  the layouts named there, the database judged row by row first (RUNBOOK-r60.md item 12).

## Known limits

- **The agents were tested on made-up dictations, and read by one reader.** With real sends the lead had thirteen notes written whole, of
  twelve dictations, and read each by hand: no fact was changed, invented or lost. Of 32 mistakes planted in copies the check found all 32
  and reported nothing false; it also questioned a dose that the doctor themself had said wrong. The kind was heard as intended for 101 of
  104 short dictations; one sentence more for each in the hearing agent's instruction cured two of the other three, and one is still taken
  for its neighbour (D1305, D1307; D1309 (3)). No whole note was written in 41 of the 49 specialties; one in
  each would cost about 4 US dollars. A correction inside a whole run, a change asked for in words (Have it corrected asks for one), and the
  check of a document that the doctor wrote themself were not tried with real sends; no person's voice has been through it. What stands
  against a mistake there is the check, the doctor's own reading, Sign, and that only made-up patients may be dictated.
- **Most of that test was made on an earlier wording of the agents' instructions.** Those of the writing, the checking and the correcting
  agent were repaired in the middle of it (534155ac1, 2026-12-24, 07:27Z). The earlier wording wrote twelve of the thirteen notes and found
  24 of the planted mistakes. The wording installed has written one whole note, whose check was not sent, has checked nine later cases and has
  corrected one document; every one of them was right. The models that write, check and correct, and their efforts, are the same. What the
  checking and the correcting agent are told of the doctor's own changes, and of the place of a line, moved a little after that: words of
  the request alone, and no send since (PAID-CHECKS.md; D1309 (4)).
- **An agent can be wrong, and code does not judge what it wrote** (DA-5). What the check doubts is put to the doctor; what it misses is
  theirs to see. A step that gets no answer says so and leaves the note as it stood.
- **A note of December's path has no reader in this release.** Live holds none. pre_app_r60.sh stops the act if one dictation is there,
  whatever its state. The lead reads the number once more, read-only, in the minute before app, and app is not started unless it is 0
  (lead/window/w.sh app). App's receipt counts them just before the switch, and the post-check does not pass if one was counted there or has
  been begun since. What is left is a dictation begun between the lead's read and the switch. Where its note waits for review, the page says
  that the document could not be written, and its doctor has it written again from the words they confirmed, or writes it themself. Where it
  was signed, the page says "This document is not sent to coding.": the lead has it dictated again, or switches back.
- **Three limits of the note's way, known and left** (D1308, D1310). Where the first line of a part is missing, the check offers it at the
  end of that part, and says so before it is taken. A worker that dies after the writer's paid answer and before the note is stored loses
  that answer: the page says that the document could not be written, and it is written, and paid for, once more only when the doctor asks
  for it. Of several corrections that put a line in, or move one, only the first can be used, and none after any other change of the
  document: the doubts stay open without them, and the doctor gives them to the correcting agent with one press, Have it corrected (a check
  and a correction together cost 4.7 to 8 US cents in the lead's test), or writes the line themself and presses Keep it as it is. What that
  agent was given and left alone, and the check after it does not find again, is listed no more.
- **Five findings of the second branch's reviewers, each kept as a known limit** (D1310). Where the end of a send could not be written down,
  the database having failed twice in a row, the page says for some ten minutes that it "has been looked at since" and offers Try again, and
  for a document Write it yourself. The server refuses both until the worker marks the send, and from then on the page says what is so. With
  a document open in two windows, a line kept open under Change it in one while the other has the document checked again settles, once it is
  saved, the doubt that the new check lists under the same number, if that is about the same line: it is then off the list, put right or
  not, and holds Sign back no more. Where a dictation has reached its 3 US dollars, or sending is not allowed, Have it corrected and a
  change asked for in words are still offered: nothing is sent, the page says that the change could not be made and not why, and the doctor
  settles the doubts by hand; until then Sign is held back. A change asked for in words that could not be made stands in its box again, and
  pressing Have it corrected then, the box left as it is, drops it without a word, as every other act of the doctor's does. And where the
  only line of a part without a heading is to be written anew in its place, the card may say "To move at the beginning", or "at the end",
  though the line stays where it is; its words are right.
- **Dictation is for made-up patients alone**, until the ten items of dictation/owed.py are done and the contracts with the two vendors are
  signed. This release settles none of them.
- **That the limit outlives a real daemon-reload has been seen on the database, not yet on the web, the worker or the converter**. The
  host's daemon-reload of 2026-12-22, 20:42:25Z, left the database's at 0. All four read 0 on 2026-12-24 at 06:36:37Z, some twenty minutes
  after the host had restarted many of its services; whether a daemon-reload was among that could not be read (D1306). post_check_r60.sh
  reads in the systemd unit of each of the other three the line a reload puts back, MemorySwapMax=1. Were the database's lifted all the
  same, every reading of the baseline would say so (SWAP RESET).
- **What already stood in the swap file stays there** until it is used or its container is replaced: 4,079,616 bytes of the database's
  memory, as read at release 5.2's act.
- **A document in line at the switch goes on under this release.** pre_app_r60.sh requires no job queued or running, so this is a
  document sent in the minutes between its reading and the switch, against the stay-off. What it has paid for is kept: no request of coding
  moved.
- **The live key's access to the two models** is read once more before app because the read is free and what it guards is every practice:
  were the account refused claude-opus-5-6 or out of credit, coding would stop everywhere, and a switch-back would not help, because release
  5.2 asks the same model. Refused claude-haiku-5-5, a dictation still gets its note, but the doctor has to choose the kind of it each time.
  No script of the package makes the counts or would say they were not made.
- **Release 5.2's limits on how documents are coded still stand**; they are in its own declaration
  (docs/foundation/mutations/20261223-cpt-studio-release-5-2-install.md). Among them: every paid test was made on made-up documents, one run
  each, and no real doctor's document was tried; the bulk upload's date reads and the document search stay on claude-fable-5-2, because
  nobody has tested them on claude-opus-5-6; a damaged PDF can read otherwise than in release 5.1.
- **The switch-back** is read in both releases' code and rehearsed on a test copy that holds no dictation of this release. It was never made
  on the live host with this pair.

## What is not claimed

- That Dictation may be used for a real patient.
- That the agents hear, write or check every kind of the 510 well: the test above says what was tried.
- That CPT Studio's libraries have no fault: the dependency audit names none it knows of on the day of SUITE_RESULT's run, but the
  one set aside by name (Pillow's ImageMath, CVE-2026-137940: nothing here imports it, and no release fixes it yet).
- That any code is better or worse for this release: how codes are made does not move.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so.
- That the live check exercises a dictation, a coding round or an uploaded PDF, or that any check of this act does.

## Stop conditions

Release 5.2's: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act under this declaration (After a PRE-APP STOP) -
among them a dictation on live, the image's library or one of its four agents other than declared, its pypdf or sqlparse at another version,
and the database's two numbers other than 536870912 and 536870913; a coding model missing, extra or other than the declared line stops the
act at its first preflight when the revision's installer holds it, and is an UNEXPECTED line of the post-check when app's receipt or either
container does; the free token counts of claude-opus-5-6 and claude-haiku-5-5 with the installed key, either one refused, or not made, stops
the act before app; an UNEXPECTED line or any exit but 0 in the
post-check or the live check keeps the QUIET-HOLD and the stay-off until judged (a systemd unit without MemorySwapMax=1 is such a line, and
by itself no reason to switch back); a 5xx of the new web in its first hour but /health/ is STOP AND JUDGE; an objection of the owner's to a
told item stops the act before the next phase up to app (after app, the lead decides the switch-back before the live check); MAIN_DIFF 1
stops before the commit or the merge; a baseline reading that baseline_r60.sh judges SWAP RESET (its exit 5) is restored under its own ruled
act before any number of it is used. A dictation on live is never judged away: pre_app_r60.sh stops on it, app is not started on one, and
one that app counted just before the switch is an UNEXPECTED line of the post-check (Known limits).

## The window

STAY_OFF_FROM Thursday 24 December 2026, 16:15 UTC = Thursday 24 December 2026, 08:15 Pacific (PST), until the owner is told the install finished; WINDOW Thursday 24 December 2026, 16:20 to Thursday 24 December 2026, 18:00 UTC = Thursday 24 December 2026, 08:20 to Thursday 24 December 2026, 10:00 Pacific (PST) (the phases about 2 minutes on the test copy, about 13 on
live by release 5.2's act; the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-23T19:18:12Z and last_maintenance_weekly 2026-12-23T19:06:11Z (baseline_r60.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r60-act-20261224/lead/before-told/baseline-r60-before-told-20261224T155519Z.exit -, its stderr empty, read_at 2026-12-24T15:55:19Z - 1 min 8 s BEFORE the told message (15:56:27Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r60-act-20261224/lead/before-told/baseline-r60-before-told-20261224T155519Z.txt, lines 334 and 335, sha256 512df2148e011d8f, its swap limit held): a daily at the same time of day (19:18:12Z) falls outside the WINDOW (2026-12-24T16:20Z to 18:00Z); the weekly ran Wednesday 23 December 2026 19:06Z and falls next on Wednesday 30 December 2026 19:06Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at 2026-12-24T15:56:27Z (line 123926 of the session's transcript, the last message of its turn, 4618 characters, sha256 d5552e7d3a57f6f97bfd061507a6d96e4abab1cb2a5e47f326d5012c8fe7a5da, its text kept at /home/claude/cpt-r60-act-20261224/lead/told/told-1.md); no changing phase up to app starts after the
window's end.
