# Prospective declaration: CPT Studio release 7.1 (cda5653b3bc9 to d19a2f51d066), the date of service that nobody typed read from the document by two of its agents, a dictated dose or measurement written with the unit it always comes in, a doubt in a dictation always asked of its doctor, and the image's system packages up to date - blue/green over release 7.0 with the site kept online; no migration, no reference data, no coding model moved, of coding no request moved but the two that ask for that date and, in its form alone, one that carries an answered question, no new package, no file of a practice's page moved and the client build as it was, the installer as it was, no provisioning, no nginx change, billing off, Dictation left on in all ten practices

<!-- DRAFT. It becomes docs/foundation/mutations/20261228-cpt-studio-release-7-1-install.md, in the directory the ruled-act gate reads; the
lead commits it, never the package's preparation. Every upper-case name in double braces is a placeholder (PLACEHOLDERS.md says who fills it and
from what read); act_r71.sh refuses the committed declaration while one is left. The lines that end in one value between backquotes, the act
checkout in parentheses, the package paragraph, the stages, the Baseline block, the database container's line below it and the deltas heading
with no row under it are read by the scripts in exactly these forms (no approval line: billing is off; NO access line: release 7.1 runs no
access act). Written from release 7.0's draft and its committed declaration; tests/t_decl_r71.py and tests/t_docs_r71.py hold it to the scripts.
The package was derived at M0 (REPOINT-r71.md names it); repoint_r71.py moves it to the merge commit on main of the last of its three pull
requests, from which the revision's placeholders are filled. -->

Authority: the ruling docs/foundation/rulings/2026-12-27-cpt-studio-date-by-agents.md, DA-1 to DA-9, which carries out for a single upload what
the owner decided for the bulk one (DOS-1; D566 to D568; D1300): the date of service is the agents' to settle, and code keeps only small checks
of what they give. **Its DA-8 allows no install before a try on the live model, on the owner's word.** The word was given ("test it",
2026-12-28T01:58:31Z, D1370), and the try has passed (PAID_CHECKS_RESULT below). The same word began the first run of the whole accuracy test
with Dictation's live agents (its result is D1371), which showed the two things of Dictation that are repaired here (DICTATION_TEST_RESULT
below; DA-23 and DA-24 of docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md): a repair goes into what the agents are told,
and no rule of code names a unit or finds a doubt (D568, D1300). The system packages need no word of their own; the owner was told of them when
release 7.0 was installed. And D458 (no questions: decide, do, record; money, keys and deletion of data stay the owner's): this act pays nothing
to a provider, makes, copies or rotates no key and deletes no data. Standing authority (AGENTS.md: build, prove, ship, record); the ruled act
through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 7.0's installed revision to the revision)

`cda5653b3bc947fe679d36ff99b57f85b4aefd66..d19a2f51d066f36886b15415c6906af759cccfbf`: 54 files changed, 3972 insertions(+), 158 deletions(-) - 42 under cpt-studio/ (42 files changed, 1854 insertions(+), 156 deletions(-)), 8 under docs/ and 4 of CI's own (.github/workflows/cpt-studio-scan.yml, .github/workflows/cpt-studio.yml, scripts/ci/cpt-studio-packages.sh, scripts/ci/verify-cpt-studio.sh: the weekly look for waiting updates of the image's packages among them; nothing of it runs on this server) (git diff --shortstat, read at this fill); 12 files of the application move: 10 of studio/ (api.py, bulk.py, customer.py, exports.py, fable/first_reading.py, jobs.py, operator.py, physician_report.py, record_bundle.py, specialty.py): of a document uploaded singly with no date of service the two agents that check its specialty read the date, and the document's page, its reports and the operator's console say so; 2 of dictation/ (agents/instructions.py, agents/steps.py): 4 insertions in what its agents are told of a dictation and of an addendum and nothing taken out, none in what they are told of a visit, kept under dictation-agents@5 where it was dictation-agents@4; of deploy/ the Dockerfile alone: a newer base (Python 3.12.15 to 3.12.16: python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2), Debian's updates of 2026-12-28, and pip taken out; beside them tests, papers (ops/INSTALL.md, the manual, among them), the tests of ops/ with what they compare with, and Dictation's accuracy test; no migration, no table and no column; no setting, no address and no event of a new name; nothing of the installer; no requirement; no file of CMS's, the sixteen as release 7.0 left them; no static file and no template; the client build stays customer-2026-12-30; of studio/fable/ first_reading.py alone, a new file with the two questions that the live try was made with (DA-8), and nothing of studio/reference/; none of quotecheck.py, pagecheck.py and dates.py of studio/, nor of what stores, seals and opens a file, nor a command; Dictation's kinds, models and the form of a note as they were; first-parent merges, release 7.1's own three: #1660 (d19a2f51d, feat/dictation-units-20261228, two rules more in what Dictation's agents are told: 18 files changed, 455 insertions(+), 49 deletions(-): "Dictation's agents give a number the unit it always comes in, and ask a doubt instead of only naming it"), #1658 (a546b7219, feat/system-packages-20261228, the image's system packages: 9 files changed, 823 insertions(+), 6 deletions(-): "CPT Studio: the image takes Debian updates, and a weekly check says when it falls behind"), #1655 (a956ffa23, feat/date-by-agents-20261227, the date of service read by the agents: 29 files changed, 1159 insertions(+), 103 deletions(-): "CPT Studio: the date of service nobody typed is read by the first two agents"); and #1659 (0394f5d7e, documents alone: 1 file changed, 355 insertions(+): "Record CPT Studio release 7.0's install and its live check"), #1657 (cd879673e, documents alone: 1 file changed, 1180 insertions(+): "Declare CPT Studio release 7.0's install (95501e0784a7 to cda5653b3bc9): every stored file encrypted"); release_r71.json re-derived at the revision by repoint_r71.py - written from DELTAS-r71.md and `git diff --shortstat cda5653b3bc9... <rev>` at the revision (DIFF_STAT), its first-parent
merges since release 7.0 named (DIFF_MERGES: release 7.1's own three, the date of service, feat/date-by-agents-20261227 (#1655), the system
packages, feat/system-packages-20261228 (#1658), and the units and the doubts of a dictation, feat/dictation-units-20261228 (#1660), merged in
this order, one right after the other, as one declared batch; release 7.0's declaration (#1657) and its act report (#1659), documents alone).
Nothing outside cpt-studio/ is built or installed by this act: the weekly look for waiting updates (.github/workflows/cpt-studio-scan.yml,
scripts/ci/cpt-studio-packages.sh) runs at GitHub and reads a list, docs/foundation/live-packages.txt. The act runs that script once on this
server too, right after `image` and ended before the next phase: two short containers of the new image list its packages, a third, of Debian's
own image, asks what waits, and the answer lies in act/. It changes nothing of the site and stops nothing.

Why: 73 of live's 245 documents have no typed date of service (the count of 2026-12-27). Such a document was coded as undated: told the codes of
2027 whatever its day, and given neither the official ICD-10 text nor Medicare's tables, which a date chooses - although the upload form says
"Leave the date blank to use the date of service the document states." Doctors say "metoprolol 50 daily" and "aortic root 3.6": the agent that
writes left such a number bare and named the unit beside the document as not said, so its doctor had to type it, row by row. And where a
dictation called an operation right and every finding left, the conflict was only named beside the document, and its doctor could have signed
without settling it (both found on 2026-12-28 in that accuracy test). And 25 of the image's Debian packages have updates waiting (release 7.0's
act report): an image keeps the packages of the day it was built on, docker keeps that layer from one release to the next, and until now nothing
said that updates wait.

What moves: (1) **The date of service that nobody typed is read by two agents** (studio/fable/first_reading.py, new; studio/specialty.py,
studio/jobs.py): the first two reads of the specialty check, one of the document's text and one of its pages, which a single upload gets anyway,
are asked for its date first and for its specialty after, in the request that each is sent anyway, each answered in a block of its own. Not
asked: a document with a typed date, a file of a bulk upload (its own reads settle its date), a round with ICD-10 off, and a document that the
check does not read; and the check's third read never is. (2) **What settles it**: both reads give the same date, and the bulk upload's guards,
unchanged, let it stand - a real date, at most two years before the day of the upload and one day after it, its words found in what the API
cited or in the text itself, and the second read saying where it stands and that it is this visit's. Then it is the document's date, kept with
the words it was read from, and its round's, before the coder is asked anything: the year's sheet of codes, Medicare's tables, CMS's file of
drug and supply codes and the ICD-10 text go by it, and from there on the document is coded byte for byte like the same one with that date
typed. (3) **What does not settle it**: one read alone, no date, two dates, one that a guard refuses, and one that stands only in a picture.
**So a scan and a photo still have their date entered by hand**: typed at the upload, or corrected on the document's page. Until somebody does,
such a document is coded as undated, at once, as before: nobody is asked for the date and nothing waits for it. (4) **The lists go by the
corrected date** (studio/customer.py): where a member has corrected a document's date, the lists show that one, sort by it and find the document
by it, documents that stand there already among them. (5) The check's audit row says in one word how it went with the date, and never the date.
(6) **A question that a coder asked goes into the next round on one line**, the practice's own answer as it was typed
(docs/foundation/rulings/2026-12-27-cpt-studio-tables-watch.md, TW-3), so that a second line of the question cannot read as the answer. (7) **A
dose or a measurement that is dictated without its unit gets the unit it always comes in** (dictation/agents/instructions.py and
dictation/agents/steps.py, dictation-agents@5): "lisinopril 20" is written as 20 mg, "aortic root 3.6" as 3.6 cm; where more than one is
possible, it is left out and named beside the document, as before. The agent that writes and the one that corrects are told so, and the one that
checks is told that such a unit is right there, and wrong where more than one is possible. (8) **What a dictation leaves in doubt is asked of
its doctor**, also where the one that writes has only named it among the things not said: the one that checks is told to report it all the same,
and then it is a question that has to be answered before the document can be signed. For an addendum the same: where it contradicts what stands
without saying that this is a correction, corrects something that stands nowhere, or leaves open which place is meant. Both stand in every
request of theirs for a dictation and for an addendum. A recorded visit's agents have been told the second, and the first of a dose, since they
were made, and nothing of theirs moves. (9) **The image's system packages are up to date** (deploy/Dockerfile): a newer base, by its digest,
which brings Python 3.12.16 for 3.12.15; Debian's updates of 2026-12-28 on top of it; and pip taken out of the finished image, where nothing
calls it. 25 of the image's Debian packages have a newer version, none is gone and none is new, no library of Python moves, and nothing waits
any more (asked on 2026-12-28 of Debian's security archive and of PyPI). With them tests and documents, among them the manual (ops/INSTALL.md,
"The image's Debian packages and its Python"). The files are named in DELTAS-r71.md.

What does not move: **every other request of coding; and of Dictation every request of a recorded visit and of the agent that hears the kind,
byte for byte.** request_texts_r71.py has release 7.0's image and this one make the requests of a made-up note, before app and after it, nothing
sent, and holds all 240 of the coders to be the same bytes; of the specialty check's 20, twelve are the same, and eight, of a note whose date
nobody typed, ask for it in front of today's words, and nothing else of them moves. Of Dictation nothing moves but those sentences: no model, no
step, no form of an answer, no price and no kind of document. The coding models stay, and the words, the two sheets of changed codes, CMS's
files and its entries of the codes. How a stored file is sealed and opened stays, and so does its key: the web and the worker have the key's
file, read-only, as release 7.0's have it, the converter and the database never. There is no migration, no table, no column, no setting and no
address in it, and no file of a practice's page moves: the client build stays customer-2026-12-30, so an open page goes on. requirements.txt and
every file of deploy/ but the Dockerfile are release 7.0's, and the installer is release 7.0's byte for byte: its seven feature settings, its
documents at once (8), its worker's memory (2560m) and the one byte of memory + swap of every container. And it stays at made-up patients alone.

Revision to install: `d19a2f51d066f36886b15415c6906af759cccfbf`, the merge commit on main of the last of release 7.1's three pull requests (feat/date-by-agents-20261227,
feat/system-packages-20261228 and feat/dictation-units-20261228, merged in this order, one right after the other; the last one's final head
62eadbf5a4817effc458d7d3e78efbf7d3fb0bec: REPOINT-r71.md). Release 7.0's installed revision,
the pair this act replaces: `cda5653b3bc947fe679d36ff99b57f85b4aefd66` (installed 2026-12-28, D1369: image cpt-studio:cda5653b3bc9 =
sha256:bb3273da2bd25a028f0fbd1c83d9494e3895ec31e2cce97e0a399118258df7c9, its web on 127.0.0.1:9151 behind STAGE_9151 since its own app's
blue/green switch, 9150 -> 9151 at 01:42:45Z, app-20261228T015308603399Z.json; read before app by pre_app_r71.sh: the running web's and
worker's revision labels, the web on 127.0.0.1:9151; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration (/opt/meddoc-pro/.worktrees/cpt-r71-act-20261228),
every phase through /home/claude/cpt-r71-act-20261228/release/act_r71.sh, which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh
--declaration docs/foundation/mutations/20261228-cpt-studio-release-7-1-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision d19a2f51d066f36886b15415c6906af759cccfbf --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with the door's ceiling
RULED_ACT_MAX_SECS=9000, fixed in act_r71.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r71.sh compares the first ten at every phase - a difference refuses a changing phase, and any
other, or switch-back, writes it into its log as NOT-AS-DECLARED - post_check_r71.sh its own five, a difference a bound stop): act_r71.sh
d8dd502f9cabffc9, pre_app_r71.sh 5441d1c43b1fad5f, post_check_r71.sh 1c6032a811d7dc51, baseline_r71.sh 9651027d2aa5bd0e,
baseline_compare_r71.py a30af8c253b16842, baseline_diff_r71.sh d0c95f00f1c75321, live_check_r71.py 775ff3ff12fb9601,
access_report_r71.sh 6c941f6aec424fb0, request_texts_r71.py 204a43f0341e1573, seal_check_r71.py 4941c785af1b42d0, and the
reads made around the act, held_check_r71.sh 7850f204cb5ee887, main_diff_r71.sh 55faf90c3bcb2ba1 and switchback_read_r71.sh
bb0aab8e9c34db69; release 7.0's baseline_r70.sh a0e5b6ad92259c59, unchanged, run by baseline_r71.sh only at its full sha256 (and
the chain under it, each at its own pin).

Only that paragraph binds the package: act_r71.sh and post_check_r71.sh read it from its first line to the blank line after it, each script
named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The agent's flat file the live check reads is made
by release 4.4's own script, run by its path and unchanged (RUNBOOK-r71.md item 6): it stands in no binding paragraph of release 7.1 and is
never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The installer's seven literals, release 7.0's: release_r71.json seven_settings. Neither check's effort is given, each the coder's: a container
or an installer that names CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 7.0.)

Coding models before: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
(NO MODEL MOVES: the two lines hold the same nine. The line at install is what the revision's installer writes (install.py CODING_MODELS) into
the web, the worker and every one-shot but the image phase's own checks of the image; the line before is what release 7.0's post-check read in
its web and its worker (2026-12-28, 01:53:44Z), and what a switch-back gives them again. Dictation's four agents are none of the nine: their two
models stand in the code (dictation/agents/steps.py AGENTS: claude-opus-5-6 writes, checks and corrects, claude-haiku-5-5 hears the kind), and
pre_app_r71.sh reads them in the image itself. A name missing, a name more or another model stops the act at its first preflight, where the
revision's installer holds it, and after app is an UNEXPECTED line of the post-check, which reads app's receipt and both containers.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 7.0's, unmoved: release_r71.json coding_figures. pre_app_r71.sh holds them in the running web and worker before app, post_check_r71.sh
in app's receipt and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354561`.
Worker memory at install: `memory=2684354560 memory_swap=2684354561`.
(2560m and, as memory + swap, one byte more, which leaves the worker no swap and stays through a daemon-reload of the host (R52-3).
pre_app_r71.sh holds the running worker to the first line, post_check_r71.sh the one app starts to the second, with the web's, the converter's
and the database's own two numbers, the cgroup's memory.swap.max 0 in each of the four and, in all but the database, MemorySwapMax=1 in the
systemd unit.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off; turning it on is class (d), the owner's, a package of its own. No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept since. No "Dictation access at install:" line - release 7.1 runs no access act; act_r71.sh and
post_check_r71.sh refuse such a line. All ten practices have Dictation switched on: five since release 4.2's act, the other five by acts of
their own on 2026-12-24 (DA-6), so all ten since 17:08:30Z that day. They keep it: every r46_access row of the Baseline reads `on`, and this act
writes none.)

Stored files at the Baseline: 470 (originals 239, converted PDFs 0, reports 231, recording segments 0, recordings 0, signed files 0), every report sealed, and a key for each of the 7 practices and of the 0 recordings with one.
The count of the stored files: `--command seal-stored-files --by Kasra Rayat`.
(Release 7.1's own two, read by seal_check_r71.py at every phase: a declaration whose lines it cannot take stops the act at its first step,
before anything has changed, and only a switch-back does not hang on them. The first is what the Baseline below counts, all of it sealed, in the
words and the order of the command that counts. The second names the person for whom the installer records that count, as release 7.0's act did;
it is made without `--write`, so it writes nothing. No line speaks of the key: this act makes, moves and copies none.)

The stages: STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` and STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` (the revision's HTTPS template rendered for each port by its installer's
own render - byte-identical to release 7.0's, 994705fe8e61... and 5939fd71656a..., deploy/nginx unchanged since release 7.0; quillmd-cpt
holds STAGE_9151 before app, written by release 7.0's own app at its S3, 2026-12-28 01:42:45Z; app's S3 writes STAGE_9150).

## The phases, in order (act_r71.sh; each a ruled act through the door, its receipt or its verdict read before the next)

1. `originals-1` - the application's own check of every stored original and converted PDF, asked of release 7.0's pair (`manage.py
   verify_originals --all`), on baseline_diff_r71.sh's BASELINE PASS at most 900 s old: as many as the Baseline counts, each opened with its
   practice's key, whole and the recorded one. It writes one security event and nothing else. One file that is not whole, and this act does not
   go on.
2. `preflight` - read-only: the host, the co-tenants, the serving pair (release 7.0's on 9151).
3. `image` - the revision's image `cpt-studio:d19a2f51d066`, built as the installer builds it, once originals-1 has passed, on a BASELINE
   PASS at most 900 s old. **Its first build on this host is a cold one**: a newer base, Debian's updates, LibreOffice and the requirements, all
   fetched WITH the network - about a minute in a trial of 2026-12-28, some minutes where the network is slow. The rehearsal builds the revision
   before the day, and docker keeps its layers, so in the act only the requirements' (pip) layer may be built again, from the same pins, pip
   install against PyPI: about 26 s, the rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said which).
   Were docker's layers gone on the day, this phase alone would take those minutes, with release 7.0 serving on: **it stops nothing of the site,
   and the told stay-off does not grow by it.** A download that fails ends this phase alone: nothing of live has changed, and the phase is run
   again once the network answers, after a new preflight and a new BASELINE PASS.
4. `converter` - the revision's converter (no network), replacing release 7.0's, after the image phase's own conversion gate and the converter's
   self-test in the new image. After it the lead's free token counts of claude-opus-5-6 and claude-haiku-5-5 with the installed key
   (MODEL_ACCESS_RESULT's condition; no phase, nothing generated, nothing written).
5. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
6. (pre_app_r71.sh, not a phase - PRE-APP PASS: NO migration pending; what is asked of a made-up note as "What does not move" says, in both
   images; no dictation under way (r61_dictation: none being recorded - a piece of its sound less than ten minutes old -, no step of its agents
   queued or running, no send reserved, sending or without an outcome); in the image itself, asked once with no network, no database and no
   secret, Dictation's library - 51 groups (49 specialties, general documents, schedules), 510 kinds, release 1 - and its four agents on the two
   models above, and pypdf 7.4.2 and sqlparse 0.6.1; the database's limit as it has stood since 2026-12-22; the serving pair release 7.0's, its
   coding figures and its worker's memory the lines before, its web and its worker each with the key of the stored files; no job queued or
   running and no send in flight) then `app` - `--coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md
   --speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live
   --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (nothing to apply), the
   blue/green switch 9151 -> 9150, the new pair given the nine coding models of the line above beside release 7.0's seven feature settings, its
   web and its worker each the key of the stored files, as release 7.0's have it, 8 documents at once and its worker the 2560m cap, the stored
   states recomputed (none expected to change). The last of its refusals, right before the door: act_r71.sh reads once more that no dictation is
   under way, because the pre-app reading may be 900 s old by then; where one is, or where it could not be read, nothing is started.
7. `verify` - read-only, holding app's availability gate. It judges no key of the stored files: app's receipt (`files_key` true) and the
   post-check's own reads of the containers do.

**Then two looks at the stored files, once verify, the post-check and the live check have passed**, because all of them lie sealed and the new
image has to open them. Both read, neither changes a file, and release 7.1 is installed whatever they say:

8. `originals-2` - step 1 once more, by the new pair: the same line.
9. `seal-count` - the installer's `seal-stored-files` without `--write`: every stored file of every kind is opened with the key and held to the
   bytes that its row records; none is plain, and all that the Baseline counts is sealed. It writes nothing but its receipt.

No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase, and no db phase. No phase before `app`
changes the web or the worker, and of the database originals-1 alone adds its one event. `converter` replaces the container that turns a
Word file into a PDF; a conversion asked for in those few seconds fails as busy and can be retried (ops/INSTALL.md).

## What the owner and members see after the install

**A document sent without a date shows the date that was read from it**, on its own page, with its result: "Date of service: Dec 14, 2026, read
from the note (two readings agreed): “Date of service: 12/14/2026”." It stands with the note's own words, and "Correct the date of service" is
beside it, at no charge, as before. While the review runs nothing of it shows. The words are the ones a bulk file's page has had all along.

**Where no date settles, all is as before**: the document is coded as undated at once and its page says nothing new. That is so for a scan and a
photo, for a document that names no date or two, and for one whose date lies more than two years back or later than the day after the upload. A
person who knows the date types it at the upload or corrects it on the page.

**The lists go by the corrected date.** A document whose date somebody corrected stands in the lists under that date from the switch on, also
one that was corrected long ago.

**A dictated document holds the units that go without saying.** A dose or a measurement said without its unit stands with the one it always
comes in: "metoprolol 50 daily" as 50 mg. Where more than one is possible, it is left out and named beside the document, as before.

**What a dictation leaves in doubt is always a question.** Where it says two things that disagree, an operation on the right and every finding
on the left, the page asks its doctor, and Sign waits for the answer. Until now such a thing could stand only among those named as not said. A
recorded visit does not change, and no document that was written before is written or checked again.

**Of the system packages nothing shows.** A Word file is converted by the same LibreOffice, at the version it had.

**An open page goes on.** The client build does not move, and no file of a practice's page does.

**Nothing is coded again.** No code, status or price of a document moves, and no document that was coded before is read again for its date.

**Made-up patients only.** That does not change: the page asks for the doctor's word on it at each dictation and at each visit, and nothing but
the owner's two vendor contracts, the open lists in dictation/owed.py and what release 1b still owes (D400) lifts it.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new to a provider (GET and HEAD, the GI agent's own
  sign-in and sign-out, and release 6.5's address asked for a document that is nobody's; signed out, Retry's address is asked for the same
  nobody's document beside it, and both refuse).
- After install, billing off: a single upload whose date nobody typed costs the site about a cent more ($0.0086 on average in the live try
  of 2026-12-28; reckoned before it, at most 2.5 cents) for the question; where the date settles, the document then costs what one with that
  date typed costs (DA-7): up to 18 cents more by the design's estimate, not measured, no other document costs more, and a dictation and a
  visit cost what they did. The practice's price does not move. A document's ceiling stays 25 US dollars, a dictation's 3 and a visit's 12.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -: r1's second build,
  with docker's layers there, and its pip layer beside it, which the act builds anew (PIP_LAYER_SECONDS), plus originals-1, the converter,
  the pre-app reads, app, verify, originals-2 and seal-count; what the first, cold build took stands in the same line and is not counted).
  On live, release 7.0's phases took 13 min 51 s from the image's start to verify's end, ten of them app's wait for the old web's
  connections, which ran to its bound of 600 s (D1369), and about a minute of them two reads for its sealing, which this act does not have.

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 23 of 23 exited 0; checks: 2977 of 2977 passed; summary sha256 18b3c45f5f3f05d2` - the whole runner at the revision: tests/run_tests.sh d19a2f51d066f36886b15415c6906af759cccfbf /opt/meddoc-pro/.worktrees/cpt-r71-read-20261228, after the repoint's --apply (REPOINT-RECORD-20261228T042249Z.md) and derive/sha_list_r71.py; and beside it the whole mutation batch at the revision, tests/run_mutants.sh, all of it in one pool (16 and 18 processes at once): 712 of 712 breakages caught by their own check, each restored sha256-equal and each judged only after the unbroken script had passed (290 such runs), every file of the package unchanged by it (lead/proof/prove.py, sha256 59f98fef5c744429; /home/claude/cpt-r71-act-20261228/lead/proof/d19a2f51d066/result.json, sha256 b0159a130c1890f7; /home/claude/cpt-r71-act-20261228/lead/proof/d19a2f51d066/console.log, sha256 b571cdadcc5d9ec4). There was a second pass, by itself, on the same revision and package: in the first 1 of the breakages had not ended clean (A-RECEIPTTIME: SURVIVED, its check in the case "whole" stayed green), so those ran again, each after the unbroken script had passed once more, and are counted from there (/home/claude/cpt-r71-act-20261228/lead/proof/d19a2f51d066/again-breakages.log), the others from the first pass (lead/proof/other-case/play.sh, sha256 8c59a009ddd2ee5d; the first pass's own result and each log that was made anew are under /home/claude/cpt-r71-act-20261228/lead/proof/d19a2f51d066/first/). A-RECEIPTTIME was not cut short: its rule is that act_r71.sh takes a receipt of the installer only from the run it has just made. The list aims it at the whole way, which held several runs of the installer's phase manage in release 7.0's act and holds one in this act, so no older receipt stands beside it there. The same test's case after counts five times over the same receipts: two of its checks are red with the fault, and all of them pass with the script as it is. The list's row is put right in the next package. For d19a2f51d066
- CANDIDATE_TREE: main_diff_r71.sh with the revision d19a2f51d066 against itself: the line after `diff rc` 0 (console /home/claude/cpt-r71-act-20261228/release/act/main-diff-r71-20261228T042259Z.console, sha256 ffa3b88254658065) - an identity by design: the candidate (act_r71.sh's, release_r71.json's and derive_r71.py's) is since repoint_r71.py's move (REPOINT-RECORD-20261228T042249Z.md) the revision itself, whose tree f5327c2e575fd7197e6212200621263754bbdad0 is the last pull request's final head's, 62eadbf5a4817effc458d7d3e78efbf7d3fb0bec; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r71.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the whole suite as CI runs it, on the revision itself: main's own cpt-studio run 52221100051 checked out d19a2f51d066f36886b15415c6906af759cccfbf (tree f5327c2e575fd7197e6212200621263754bbdad0), success: the Django suite in 6 parts at the same time, its 6255 tests in 264 modules each in exactly one - Ran 6214, OK (skipped=31); identity - Ran 36, OK; the release 3 list - Ran 536, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1652, OK (skipped=29); verification - Ran 62, OK; ops/test_walk.cjs 126 passed of 140, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r71-act-20261228/lead/ci/cpt-studio-d19a2f51d066f36886b15415c6906af759cccfbf.log, sha256 21a078be49d1c7f3). CI skips every browser test (BROWSER_GATE). The whole list also ran on this server at the candidate (62eadbf5a, whose tree is the revision's own; 2026-12-28, 03:26 to 03:47 UTC): 313 modules, 7,766 tests, 31 skipped, none red; the 162 tests of ops/eval, which that list does not name, ran by themselves at 04:03 UTC, none red.
- BROWSER_GATE: run new for this release, nothing carried from release 7.0: here, on the clean head 62eadbf5a481, 2026-12-28T03:34:22Z to 2026-12-28T04:08:25Z: the 16 Chromium modules with Playwright, 48 pieces, each its own process and database, 6 at a time: 128 tests, all OK, none skipped (test_lists 77, test_session_news 5, test_dictation_walk 1, test_dictation_page_browser 14, test_ax_browser 1, test_bulk_layout_browser 1, test_d820_browser 1, test_empty_box_browser 1, test_hold_browser 1, test_redraw_browser 1, test_room_browser 1, test_stall_browser 1, test_place_browser 1, test_dictation_passkeys_browser 1, test_dictation_addendum_browser 1, test_dictation_visit_walk 20; /home/claude/cpt-r52-20261222/logs/r71-final-engines/RESULT.txt, sha256 5c7553e4e8a337f8); ops/test_walk.cjs with Playwright 183 of 183, none skipped, and the page tests 1395 of 1395 in five files (/home/claude/cpt-r52-20261222/logs/r71-final-engines/js-test_walk.log, sha256 431dc826d6aee188; js-app.test.log, sha256 fc56cd3cf774dbef; js-billing.test.log, sha256 68fe900300577fdd; js-bulk.test.log, sha256 179d7f0de5c1763e; js-dictation.test.log, sha256 4b8237471bce6916; js-main_parity.test.log, sha256 b847fea7fad229b1). 47 of the 48 pieces passed at the first time; test_dictation_visit_walk-02: it waits 45 seconds until both starts that failed have been discarded at the server, and saw one of the two at 03:38Z, while the whole test list ran beside it; the page's files are release 7.0's, whose run passed; by itself on the same commit it has passed twice since, in 22 s each; why the other discard was late is not known and is looked into for the next release (alone 2 times, passed). The same run passed 18 of 18 of ops/test_viewer_speed.cjs, which CI does not run (/home/claude/cpt-r52-20261222/logs/r71-final-engines/js-test_viewer_speed.log, sha256 f2ef3c79847343cd). The revision's cpt-studio/ is that head's, file for file (git diff --name-only 62eadbf5a481 d19a2f51d066 -- cpt-studio is empty at this fill). Of the same tests, in the two other engines of Playwright, on 62eadbf5a481, the microphone one that the test makes: firefox: test_dictation_walk 1 (/home/claude/cpt-date-by-agents-20261227/build/engines-r71-final-engines/firefox-tests.test_dictation_walk.log, sha256 2080f6f75d80fcae), test_dictation_addendum_browser 1 (/home/claude/cpt-date-by-agents-20261227/build/engines-r71-final-engines/firefox-tests.test_dictation_addendum_browser.log, sha256 2a24ada16a34f0f7), test_dictation_visit_walk 20 (/home/claude/cpt-date-by-agents-20261227/build/engines-r71-final-engines/firefox-tests.test_dictation_visit_walk.log, sha256 23ef545f24f24d8b); webkit: test_dictation_walk 1 (/home/claude/cpt-date-by-agents-20261227/build/engines-r71-final-engines/webkit-tests.test_dictation_walk.log, sha256 4f058ac5edaec190), test_dictation_addendum_browser 1 (/home/claude/cpt-date-by-agents-20261227/build/engines-r71-final-engines/webkit-tests.test_dictation_addendum_browser.log, sha256 e6647a8b5f8e525e), test_dictation_page_browser 14 (/home/claude/cpt-date-by-agents-20261227/build/engines-r71-final-engines/webkit-tests.test_dictation_page_browser.log, sha256 03315e8247bcce17), test_dictation_visit_walk 20 (/home/claude/cpt-date-by-agents-20261227/build/engines-r71-final-engines/webkit-tests.test_dictation_visit_walk.log, sha256 29cb68a1b2efacee), all OK, none skipped; none of it on a real phone or tablet. As CI runs the walk, without Playwright: 126 passed of 140, 14 skipped (/home/claude/cpt-r71-act-20261228/lead/ci/cpt-studio-d19a2f51d066f36886b15415c6906af759cccfbf.log, sha256 21a078be49d1c7f3). None of them shows a date that the agents read, "read from the note" beside it: no file of a page moves for it, the page's own tests hold how it stands there (tests/frontend/app.test.cjs), and the server's own that a document uploaded singly is given it (tests/test_first_reading.py). What these modules store is stored sealed, each run under a made-up key of its own, and opened again for the page: none of them names the switch. None shows what a person reads while the key cannot be had: the server's own tests hold that (tests/test_key_away.py). test_dictation_visit_walk walks a visit on the page, with sound that the tests make: a visit is recorded in two takes written down read corrected and signed; a start that does not get through is told aloud and the next is a start of its own; without a connection a visit goes on and all of it arrives once and in order; a visit loaded again waits for the doctor and names what was lost; what is lost at the two ends of a visit is told; a microphone that is gone is told at once and only the same one goes on by itself; a visit started in another tab pauses the first which has lost nothing; a dictation spoken in another tab pauses the visit which has none of its words; a visit that went on from another device takes nothing more from the first; a sign in that ends in mid visit keeps its sound for the same doctor; on a small screen the sign the clock and the button are seen from the first moment; a sign in that would end before the visit is renewed without losing the place; a no in the room deletes the visit also while the server is out of reach; another doctors sign in and a sign out by hand leave nothing of a visit; a visit is finished in the tab of the new sign in once the first has sent all of it; a visit resumed in a second tab is let go of by the first; a visit that comes to no note says why and what the doctor can do; what the doctor reads keeps its place while something is drawn above it; every screen fits however much was said; no screen on which a visit may stand speaks of a dictation. That a visit ends at 60 minutes, and that the page asks after a long silence, no browser module waits for: the page tests hold both (tests/frontend/dictation.test.cjs). test_dictation_page_browser presses "Code again with the addendum" on a coded note's page and follows it to the new review; test_dictation_addendum_browser opens the page of signed documents and the coded document's page with an addendum on them. No browser module presses "Copy text": the page tests hold what the press does (tests/frontend/dictation.test.cjs) and the server's the text it gets (tests/test_dictation_practice.py), which is no stored file and is given while the key cannot be had too (tests/test_key_away.py). None discards a visit or a dictation while a step of it is under way: the server's own tests do that (tests/test_dictation_discard.py). Where a browser module has a document coded or a note written, the agents' answers are made up, so none shows what they do with the two rules that are new. None presses the console's button that removes a person's passkeys either: the server's own tests hold it (tests/test_dictation_passkeys.py, tests/test_admin_console.py) (on the commit that it names: no file of a practice's page moves, but what the server answers does)
- **Read by others before the merge, each told to refute it** (AGENTS.md: the adversarial pass): the date of service by the agents (#1655) by five readers: 27 findings, two of middle weight, the rest small, none of them a wrong date, each repaired, held by a test or among the known limits, and 29 faults planted one at a time each turned a test red; the image's packages and the weekly check (#1658) by two, one on the image and one on the check: nothing serious and eight small points, all repaired (6baa4d57d), and of 81 rules broken once on a copy each was seen red; the units and the doubt that is asked (#1660) by three, on the meaning, the plumbing and the new test documents, and then by two on what was repaired after them: some sixty bare numbers from ten fields without a wrong unit, a second reader told only half of the rule, an addendum's own doubts not covered and one made-up document against its own key, all repaired, and one small point older than this change left for the next release (a doubt settled by typing may be asked once more after a correction in writing); this package by three, on its gates before the act, its live steps and its tools, with a second one on what each had found: the first played the act's own scripts through in a made-up world and found nothing, and of the others' points two hold, both small, one of them moot since the merge and one now told in the runbook (the weekly check's first run is due on the day of the act itself); its papers and the two messages to the owner by two more, again with a second one: nine points, two of them sentences of the first message that were not so for every document, all repaired before the seal. What they showed is
  repaired, or stands under Known limits.
- CI_CITATION: read 2026-12-28T04:25:06Z by full SHA (d19a2f51d066f36886b15415c6906af759cccfbf; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r71-act-20261228/lead/ci/main-reading-20261228T042504Z.txt, sha256 0276f4ed9eb94021): CI (push) run 52221100171 (2026-12-28T04:01:50Z to 2026-12-28T04:24:29Z, attempt 1); cpt-studio (push) run 52221100051 (2026-12-28T04:01:49Z to 2026-12-28T04:19:21Z, attempt 1); secrets-scan (push) run 52221100042 (2026-12-28T04:01:49Z to 2026-12-28T04:02:33Z, attempt 1) - each completed/success on that SHA, the one that deploys. It is the merge commit of the last of 3 pull requests, merged one right after the other as one declared batch (lead/merge/batch, last written 2026-12-28T03:29:18Z): #1655 (a956ffa23784, 2026-12-28T04:01:08Z), then #1658 (a546b7219f3b, 2026-12-28T04:01:26Z), then #1660 (d19a2f51d066, 2026-12-28T04:01:46Z); what still ran on the merge commits before the last was cancelled by the next merge, as declared, and nothing is cited of it. The revision's tree is that of 62eadbf5a481, the join of their heads that this package was built on. The pull requests' own runs at their final heads, each read by full SHA and by branch before the merges: #1655 at fdc69924357b2b1fb767b518a8010a8a3192f901, read 2026-12-28T04:00:39Z (/home/claude/cpt-r71-act-20261228/lead/ci/pr-1655-20261228T040037Z.txt, sha256 665906f1bff5b675): CI (pull_request) run 52207365909 (2026-12-28T02:09:31Z to 2026-12-28T02:36:49Z, attempt 1); secrets-scan (pull_request) run 52207365884 (2026-12-28T02:09:31Z to 2026-12-28T02:10:12Z, attempt 1) - each completed/success; cpt-studio (pull_request) run 52207365818 (2026-12-28T02:09:31Z to 2026-12-28T02:24:05Z, attempt 1) completed/success. #1658 at 6baa4d57d1bd411b005bcde7fc164e75b5ddde28, read 2026-12-28T04:00:42Z (/home/claude/cpt-r71-act-20261228/lead/ci/pr-1658-20261228T040041Z.txt, sha256 fc1b63ef65e34c68): CI (pull_request) run 52216692557 (2026-12-28T03:25:04Z to 2026-12-28T03:57:05Z, attempt 1); secrets-scan (pull_request) run 52216692491 (2026-12-28T03:25:04Z to 2026-12-28T03:25:44Z, attempt 1) - each completed/success; cpt-studio (pull_request) run 52216692507 (2026-12-28T03:25:04Z to 2026-12-28T03:40:02Z, attempt 1) completed/success. #1660 at 62eadbf5a4817effc458d7d3e78efbf7d3fb0bec, read 2026-12-28T04:00:46Z (/home/claude/cpt-r71-act-20261228/lead/ci/pr-1660-20261228T040045Z.txt, sha256 efabf02cbb04e38d): CI (pull_request) run 52217117583 (2026-12-28T03:28:35Z to 2026-12-28T04:00:08Z, attempt 1); secrets-scan (pull_request) run 52217117581 (2026-12-28T03:28:35Z to 2026-12-28T03:29:47Z, attempt 1) - each completed/success; cpt-studio (pull_request) run 52217117559 (2026-12-28T03:28:35Z to 2026-12-28T03:45:47Z, attempt 1) completed/success
- REHEARSAL_RESULT: PASS - `rehearsal_r71.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r71-act-20261228/rehearsal-1; the lead's run; r1 built as cpt-r71-test:d19a2f51d066 from d19a2f51d066f36886b15415c6906af759cccfbf, r0 as cpt-r71-test:cda5653b3bc9 from release 7.0) after its selftest (04:23:05Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 04:23:05Z, its verdict at 04:33:00Z: REHEARSAL PASS - every GATE line of both logs a PASS, 107 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 18, forward 33, bulk 8, dates 6, back 20, datesback 3, again 16, datesagain 3 gates passed, 0 failed; the load lines m 18, s 102, b 128 and f 214, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 7.0 served with the same nine, its own (D1273); no model moves; the key of the stored files read-only in the web and the worker of every pair that served; stored files of every kind made by release 7.0, sealed as they came, each opened by release 7.1 after the switch and by release 7.0 after the switch-back; two notes with no date typed coded to their codes with written answers and nothing sent: the day that both first reads found kept, told to every coder and used again by the next round, a day on which they did not agree told to none, and what a switch-back does of it (DA-9); what a made-up document's agents are asked, read in both images: 240 requests of a made-up note, each the same bytes in both images: 112 told no sheet of a year, 80 the one from 2026-07-01 on (bfa69f56d5e5cbb9) and 48 the one from 2027-01-01 on (787bd52a8c389567); 22 second readings told CMS's entries of the codes that are over on their day, of the five that the first answer lists (J3370, S0080, C9309, J0640, J9395), and the codes begun the day after, each from the newest of the 5 files begun on its day (April-2026, January-2026, January-2027, July-2026, October-2026); and 20 requests of the specialty check: 12 the same bytes, a typed date, a bulk upload and a round without the diagnosis codes; 8 of a note that nobody typed a date for ask for its date of service first (1640 characters before the text, 1435 before the pages), and nothing else of them moved; PIP_LAYER_SECONDS d19a2f51d066: 26 cached; IMAGE_BUILD_TIME d19a2f51d066: docker build 1.3 s, and the second time 0.5 s; ACT_MINUTES 2 (103 s, measured on the test copy: image 0.5 s - r1's second build, the base and Debian's layer found; its first one, not counted: 1.3 s -, PIP_LAYER_SECONDS 26 s added (r1's pip layer: 26 cached, which the act's image phase builds anew: RUNBOOK-r71.md item 3), originals-1 4.9 s, converter 21.0 s, originals-2 4.1 s, seal-count 14.3 s, the pre-app reads 5.8 s, app 25.6 s - migrate, switch, recompute -, verify 0.7 s); the teardown at 04:33:02Z (the images cpt-r71-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 dc3def816f16f465 and harness/logs/rh.log sha256 431d05fcab6224f7
- PAID_CHECKS_RESULT: the live try that DA-8 asks for passed on 2026-12-28 at 02:03Z, by the rule written before it: 40 reads of 20 made-up
  documents by claude-opus-5-6; no date settled that may not; 11 of 11 clear dates on the key's date; 20 of 20 specialties the key's; 40 of 40
  answers in their form; $1.4748 (PAID-CHECKS.md names the records). The two questions are the revision's own, byte for byte
  (studio/fable/first_reading.py, git blob f30007346d66). No other request of coding needs a paid test.
- DICTATION_TEST_RESULT: the first run of the whole accuracy test (ops/eval_dictation) with the live agents, on the same word of the owner's, on
  2026-12-28 by what release 7.0 tells them: 64 made-up documents, 59 dictations from all 49 specialties and five visits; 60 passed whole; 1,521
  of the 1,525 facts in their keys were right, the other four left out, none told wrong, and nothing stood there that nobody had said; $7.07.
  They were judged blind and by hand, by readers who had first found 53 of 53 planted mistakes. Of the four that did not pass, one had a wrong
  key, since mended, one is a visit without two of its small details, and two are schedules whose dates did not stand in their rows (Known
  limits). The speech service heard one acted consultation of 458 seconds beside them ($0.03) and told doctor and patient apart (PAID-CHECKS.md
  names the records)
- UNITS_CHECK_RESULT: the same day, by the revision's own words (`dictation-agents@5`), sixteen documents from fourteen made-up dictations: 15
  passed whole, 369 of 370 facts were right; $1.65. Every bare number got its unit, and two that could be either of two units were left open and
  named; the operation on the side without a finding was asked about in three runs of three, and so was an addendum that contradicts the signed
  note on an allergy. The one that did not pass is a chemotherapy calendar (Known limits)
- MODEL_ACCESS_RESULT: both models answered the INSTALLED key in release 7.0's act: claude-opus-5-6 and claude-haiku-5-5, each by the app's own free token count in a throwaway container of release 7.0's image, both COUNTED by 2026-12-28T01:40:40Z (/home/claude/cpt-r70-act-20261227/release/act/model-access-20261228T014036Z.txt, sha256 e14accd48e2775e6). No key was copied or rotated since: no receipt of a secrets phase is later than those counts (the names of the install receipts, read at this fill), and this act runs none. What that does not say is that the account still may at the hour of this act: so a free count naming each of the two is made inside the act, after image and converter and before app, in a container of the revision's image (no person's document, nothing generated, nothing billed), and no more than those two: what moves in what is asked has been tried with the live model by itself (PAID_CHECKS_RESULT, UNITS_CHECK_RESULT); an unanswered count is made again; refused, or never answered, app does not run. The message to the owner leaves the two counts out on purpose (RUNBOOK-r71.md, item 5). For the revision d19a2f51d066 (what is known at the commit of the live key's account and the two models. **The act has its own
  condition beside it, before app: one free token count naming claude-opus-5-6 and one naming claude-haiku-5-5, each made with the installed
  key and answered** (RUNBOOK-r71.md item 11.3). Release 7.0's act made these two as well, and both were answered (2026-12-28, 01:40:40Z).
  Either one refused or not made, app does not run)
- HELD_CHECK_RESULT: held_check_r71.sh cda5653b3bc947fe679d36ff99b57f85b4aefd66 d19a2f51d066f36886b15415c6906af759cccfbf, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-r71-read-20261228, as lead/after_merge.sh reads gives it; held_check_r71.sh 7850f204cb5ee887; its output /home/claude/cpt-r71-act-20261228/release/act/held-check-d19a2f51d066-20261228T042252Z.txt, sha256 ad4907b0e0cce843, 47 lines, its stderr empty), its last line `possibly held: 0`: first-parent merges #1660 #1658 #1655 #1659 #1657; 25 runtime files (21 under cpt-studio/, the others: .github/workflows/cpt-studio-scan.yml, .github/workflows/cpt-studio.yml, scripts/ci/cpt-studio-packages.sh, scripts/ci/verify-cpt-studio.sh: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 94 files; 42 declarations and reports naming a runtime file of the range - 1 report(s) (not held by kind) and 41 declarations, each with every named revision an ancestor of the running revision, and no READ IT line. The one declaration merged since is release 7.0's own, whose act ran to its end (verify exit 0 at 2026-12-28T01:53:39Z). This range moves nothing of the installer and of deploy/ the Dockerfile alone, so no swap limit, no container's memory and nothing of nginx
- MAIN_DIFF (reading 1): main_diff_r71.sh /opt/meddoc-pro/.worktrees/cpt-r71-read-20261228 d19a2f51d066f36886b15415c6906af759cccfbf origin/main --fetch at 2026-12-28T05:10:16Z: fetch rc 0, origin/main d19a2f51d066f36886b15415c6906af759cccfbf, the line after `diff rc` 0 (console /home/claude/cpt-r71-act-20261228/release/act/main-diff-r71-20261228T051016Z.console, sha256 21209ba9c0a7fd78)
- OWNER_TOLD: 2026-12-28T04:45:40Z (line 49707 of the record of the session 87370c08-bc9b-4fc8-b4cf-da1b0b00c6a9, the last message of its turn, 2896 characters, sha256 1ad0fb3ac57077bbf773bd4c24984efff02b47f373a770f50f2768731c5e122d, its text kept at /home/claude/cpt-r71-act-20261228/lead/told/told-1.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 49707 of the record of the session 87370c08-bc9b-4fc8-b4cf-da1b0b00c6a9, 2026-12-28T04:45:40Z) in the 2 record(s) that lead/window/session names, read at this fill (the reader positive-controlled: it reads the owner's 3 sentences of OWNER_CONTROL in the session that holds them)

## Baseline (read-only, `2026-12-28T05:10:12Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r71.sh are binding)

baseline_r71.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r71.sh, baseline_diff_r71.sh and post_check_r71.sh
hold the declared baseline file to this block byte for byte). Its chain, release 7.0's baseline_r70.sh at its pin and the chain under it, and
baseline_r71.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max 0 and memory.max 536870912, exit 0), and its
db_hostconfig row holds the database's numbers as they have stood since 2026-12-22 (memory 536870912, memory_swap 536870913), which
pre_app_r71.sh requires. The rows that release 7.0 brought (`r70_`) say what is stored, by kind, how much of the reports is sealed - all of
them -, and what each row records of its file; no file is opened for them:

    read_at 2026-12-28T05:10:12Z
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
    login_attempts 285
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
    last_audit coding.round_done 2026-12-22T17:06:13Z 475439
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
    r1_table studio_accessrecord 1342
    r1_table studio_accessrecordrepeat 107
    r1_table studio_securityevent 58921
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 18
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
    table_rows studio_accessrecord 1342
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
    last_maintenance_weekly 2026-12-28T01:55:53Z
    web_db_connections 4
    web_db_connection_ages 1584,1402,1250,1219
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
    r42_security_events dictation.sweep 58820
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
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-27T07:45:47.791724219Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r71.sh holds it before app and post_check_r71.sh
after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- originals-1 and originals-2: one security event each, `maintenance.originals_verified`; no other row and no file.
- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:d19a2f51d066; converter replaces release
  7.0's converter with the revision's image, its two numbers release 7.0's (1610612736 and 1610612737 bytes).
- app: no migration, so no row by the migrate; the stored states recomputed, none changed; no export made. The containers web and worker
  replaced 9151 -> 9150, each given the nine names of "Coding models at install:" beside release 7.0's seven feature settings, and in either
  environment the values of the image alone moved, CPT_STUDIO_RELEASE_SHA, which names the revision, and what the newer base says of its Python
  (PYTHON_VERSION, PYTHON_SHA256), and no name is added or taken out: CPT_STUDIO_FILES_KEK_FILE=/run/cpt-studio/files-kek.env and the one file
  it names, /etc/cpt-studio/files-kek.env, bound there read-only, are in these two containers and in no other, as in release 7.0's pair. Every
  limit of either container is release 7.0's - the web 1073741824 and 1073741825, the worker 2684354560 and 2684354561, memory.swap.max 0 in
  each one's own cgroup; quillmd-cpt's upstream to 9150 (STAGE_9150); release 7.0's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads, the ones of `/signed/`, of the list of addenda
  and of its own document and report among them - all of the automated practice's own, and written after the post-check, so never in its
  comparison.
- seal-count: no row and no stored file; a receipt in /home/claude/cpt-studio-install-20261023 (manage-<stamp>.json).

**Database deltas against the reading app ran on:**

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r71.py's list, which pre_app_r71.sh, baseline_diff_r71.sh and
post_check_r71.sh all carry - are not compared by number. Release 7.1 declares no row (it adds no migration, imports no reference data and
provisions nothing), so none stands in this table. **Of the stored files the install moves none**: seven practices have a key, and all that is
stored lies sealed; what a practice stores in the window comes in sealed, moves the rows that count it, and is ordinary use like any upload.
post_check_r71.sh alone sets aside r4_table studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which
the worker's dictation loop moves by one each 30 s: before app it may only grow, and after app every sweep since the Baseline reading is judged
by its content (thirteen counts, the standing ones one set throughout and every other 0). Release 4.3's r43_bulk_rate may only fall (the daily
maintenance removes the windows older than a day). Every other row of the reading is unchanged: release 6.6's four columns (r66_column), the two
migration counts (33 and 12), the clinical counts - encounters, documents, rounds, runs, answers, decisions, exports, dictations -, the members
and accounts (a password changed in the window is a finding), the reference sources, their windows (r69_source) and their facts, and every
workspace's Dictation switch row and category, workspace by workspace. A dictation begun, spoken into, signed or discarded in the window moves
rows of this kind, as an upload does, and one discarded while a send of it is out leaves the row that stands in for it: it is named and it stops
the act, before app and after it, and is never set aside.

## After the install: the live check (ordinary use, not a phase)

After post_check_r71.sh ends `post-check exit 0`, or has come to its end otherwise and the lead's written judgment names its log
(`--judged`): `live_check_r71.py --mode live` (GET, HEAD for the hashed static files, the GI agent's own sign-in and sign-out, and release
6.5's address asked for a document that is nobody's, with one POST to Retry's address beside it, signed out, to be refused alike): release 1
to 7.0's standing rows - both hosts' /health/ with the revision's digest, the sign-in, its cookies and the AMA line, /api/session's keys,
the console closed to a member, billing's 404s, an ended session refused, the admin host's, Dictation's routes as unknown to the agent and
signed out, the bulk upload's; release 4.6's plain page words, its upload name rule and the shell's accept list; release 4.7's quote check
words; release 4.8's anesthesia words; and release 5.1's, the sentence beside a mark that the second reading placed -, every word cut from
the revision's own app.js, never retyped.

What release 7.1 moves of it: the release's own name in /health/, and nothing else. /api/session with the revision's
client header (customer-2026-12-30, release 7.0's too) 200, so a page of release 7.0 left open goes on, and release
6.5's (customer-2026-12-29) 409 client_outdated. No file of a practice's page moves: the revision's hashed app.js, dictation.js,
dictation.css, ops_session.js, styles.css, billing.js, bulk.js, bulk.css, dictation-worklet.js and signed.js are each 200 and immutable, by
release 7.0's own names (app.js 2ccbcaa4e962, styles.css 7bbf2fa8e540, billing.js 604f4adbf26f, dictation.js b1cf852e6037, dictation-worklet.js 6ed3cd391013, dictation.css 4e5527e03d30, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f, ops.css 80cfdf3b5c82, ops_session.js 2f24ab14da40, signed.js 488ca5deb6d7 - none moved, each release 7.0's own; each the md5 (first 12) of the revision's blob, recomputed at this fill). No address is new. Release 6.6's, `GET /api/dictations/<id>/words`, asked for with an id that
is nobody's, is unknown (404) to the agent and signed out, as Dictation's others are. Release 6.5's, `POST /api/encounters/<id>/addenda`, is
asked for a document that is nobody's, so nothing is coded: a GET is answered 405, signed out and as the agent; a POST signed out is
refused, 403, and the agent's is answered 404. Release 6.5's row of `/api/encounters?list=addenda` stands: as the agent 200 with its rows,
no cursor, the number of all, of which only the number is printed, and how many days it looks back, seven or more; and signed out as every
list is. So do release 6.3's rows of its two addresses - the practice's details, and the text of a signed document at an address that names
none -, release 6.2's of the passkeys' four addresses, and release 6.1's five of `/signed/`: signed out, `/signed/` leads to the sign-in and
back; as the agent, an active member who may not dictate, it is 200 with its heading, and with its documents or the words of an empty list,
of which only the number is printed; the main page links to it exactly where it lists one; it names the revision's dictation.css and
ops_session.js, and signed.js too; and that ops_session.js, by its hashed name, is 200 and immutable.

The live check opens no document but one of its own account's, and one report of it (`--own-files`): both downloaded through the page's own
addresses from their sealed files, and held to the sha256 that their rows record; where that account has none, the row says NOT DONE, and
the act report says so. It sends nothing new to a provider: the GI agent sends no POST but its own sign-in and sign-out and the one to
release 6.5's address, which names a document that is nobody's. It presses no Discard. It does not see a coding model, one of Dictation's
agents, a library or a limit, nor a visit, an addendum, a letterhead, a legal hold, a recording's key, a passkey or the key of the stored
files: pre_app_r71.sh and the post-check read those, in the image, in app's receipt, in the containers and in the database. No live walk is
planned: what this release changes shows first on the page of the first document that somebody sends without a date, and no script sends one
on live, because its coding is a paid send. What stands for it is the rehearsal, which codes two such notes with written answers, the live
try of the two reads (PAID_CHECKS_RESULT), what is asked compared in both releases' images, and the server's own tests. No account the lead
can sign in with on live may dictate (release 4.4's act report; D689), and a real doctor's visit is never one to test with (AGENTS.md:
production verification - never a real doctor's visit). The post-check log it takes is the newest post-check-r71-<stamp>.log in act/
(release 4.6's review, R3: a later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r71-act-20261228/release/live_check_r71.py --tree <act>/cpt-studio --revision
d19a2f51d066f36886b15415c6906af759cccfbf --mode live --agent-credentials <the GI agent's flat file> --post-check-log <the passing log> --out <a new folder in
act/> --own-files <the answer of lead/own_file.sh>`.

## The access log, the hour before against the hour after

access_report_r71.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 7.0 printed them; any 5xx of the new web
in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; every stored file, its bytes and what its row records of it; every account's password
hash, membership and workspace; every migration; every table of Dictation, and its rows but by a doctor's use; every workspace's switch row;
every reference source and its facts; what an agent is asked, of coding but for the two reads that ask for the date and an answered question,
which stands on one line (What moves, (6)), and of Dictation but for the sentences on units and on doubts; the stored codes, statuses, quotes,
citations, page checks, reports and exports (no export made, no stored PDF made again); the seven feature settings; the nine coding models; the
coding figures; every file of a practice's page; the speech key's copy and the coder's copy (unrotated; read only by the application's own
loaders: app's two checks of their form, the worker, and the free token counts before app); every variable of the web's and the worker's
environment but the image's own, with no name added and none taken out; the files either is given; every limit of the web, the worker and the
converter; nginx's quillmd vhost and every co-tenant; the database container, its two numbers and its limit among them; every file of
/etc/cpt-studio/, the key of the stored files with its name, its owner and its mode among them; release 7.0's image (kept: the switch-back's way
back).

## Validation per phase

Each phase's receipt read before the next (receipt.py), and of the three looks at the stored files the verdict; BASELINE PASS before originals-1
and before image (at most 900 s old each); originals-1 the Baseline's originals and converted PDFs, each whole; the free token counts of
claude-opus-5-6 and claude-haiku-5-5 with the installed key answered, and PRE-APP PASS, before app (no migration pending; WHAT IS ASKED as after
app below; no dictation under way; the image's own library, agents and two package versions; the database's numbers 536870912 and 536870913 with
memory.swap.max 0; release 7.0's pair on 9151 with 8 documents at once, its worker the declared memory before, and each of the two with the key
of the stored files, no job queued or running, release 4.6's and 4.8's rows as their use left them, release 6.6's four columns as its app left
them); verify ok; post-check exit 0 (no row moved but the set-aside ones; WHAT IS ASKED, made of a made-up note in the installed image and in
release 7.0's with no network, no provider and nothing written: the same bytes, but for the two reads that ask for a date nobody typed, there
the question in front and nothing else moved, as before app; THE FOUR FIGURES OF A VISIT in the web and in the worker themselves, 12 dollars,
3,600 seconds, 4 worked on at once and 300 pieces in ten minutes, none of them given to a container; THE KEY OF THE STORED FILES in app's
receipt, and in the web and the worker, each with that one file read-only and the setting that names it, in neither the converter nor the
database; THE NINE CODING MODELS as declared in app's receipt and in both containers, none missing, none more; the seven feature settings in the
receipt and both containers and neither check's effort; the coding figures 8 and 25; pypdf 7.4.2 and sqlparse 0.6.1 in the web and in the worker
themselves; the web's, the worker's and the converter's two numbers one byte apart, memory.swap.max 0 in each one's cgroup and MemorySwapMax=1
in each one's systemd unit, which a daemon-reload of the host puts back; every workspace's switch row as before; release 7.0's pair replaced
9151 -> 9150); live check exit 0; then originals-2 and seal-count, each PASS; the access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 7.0's pair serves throughout; the new converter speaks the converter's protocol - release 7.0's worker
  takes any CPT Studio converter that runs: install.py converter_problem with no revision). originals-1's one security event stays.
- From app on: `act_r71.sh switch-back` to release 7.0's kept pair, its web on 127.0.0.1:9151 (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`); quillmd-cpt back to STAGE_9151. Before it the lead
  asks the members to stay off - all ten practices have Dictation -, takes the read of switchback_read_r71.sh and records the decision on it.
  act_r71.sh refuses it where the decision does not name the newest read, and where that read is more than 900 s old or failed halfway. Nothing
  of the database is undone (no migration). Release 7.0's pair is given the key of the stored files, as it has it now. Its limits, the chief
  ones told to the owner before the commit:
  1. release 7.0's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's earlier pair neither
     Dictation mode: no speech engine, no note writer) - Dictation Studio shows, and nothing is transcribed, written, checked or corrected until
     a forward install: whatever asks for it ends as not available, with nothing sent; it codes 8 documents at once and runs its worker under
     2560m, as before;
  2. WHAT REFUSES IT. (a) An unknown coding run touched since app, until the owner reconciles it on admin.quillmd.com; an unknown read of the
     specialty check or of the quote check does not. (b) The key of the stored files, before anything is stopped: where its file no longer
     stands as it was made (a regular file, 10150:10150 0400), or is gone, or opens none of the practices' keys. The containers that would be
     stopped may then hold the last copy of the key, so nobody stops or restarts them by hand either (RUNBOOK-r71.md item 12). A practice under
     a legal hold refuses it no more, nor does a batch waiting for its date, because release 7.0 reads the holds and runs the date stage;
  3. NO MODEL MOVES BACK, because none moved. The switch-back gives release 7.0's web and worker the line "Coding models before" above, release
     7.0's own nine read from its own installer in git - refused before anything starts if they cannot be read -, and its receipt records them
     (`coding_models`). So it is no way back from claude-opus-5-6, which both releases ask for the same sends;
  4. every document queued for coding, or still in its specialty check, stops: the switch-back's close ends its round, and it goes on only by a
     person's Resume, or by Retry where a reading of it had failed. One whose coding reads have begun is finished first - the switch-back waits
     for the worker, up to 60 minutes - and keeps its codes; on a scan its quotes are then not read again, so the ready codes that rest on them
     wait for a person. A document of a bulk upload still waiting for its date of service is not stopped: release 7.0's worker reads the date
     and codes it by itself. What a resumed round has paid for is kept: a second reading of its quotes, a first reading, whose second goes to
     the model that made the first (R49-4), and the specialty check's reads - **but for the two that were asked for the date**, which release
     7.0 asks in its own words: they are paid once more there, about seven cents a document;
  5. **RELEASE 7.0 OPENS WHAT RELEASE 7.1 STORED, AND SEALS WHAT COMES IN**: the same key and the same code for files. Nothing brings a sealed
     file back to plain, and no release before 6.2 can serve this site any more;
  6. WHAT A DATE THAT THE AGENTS READ DOES THERE. The document keeps it, and release 7.0 codes each later round with it, as with a typed one.
     But its page no longer says that the date was read from the note, and once somebody corrects it there, the page and the reports call the
     first one "entered at upload" (DA-9). A document sent there without a date is coded as undated. The lists go by the first date again.
     Nothing else that is stored of coding reads otherwise, and nothing of Dictation: a dictation and a visit made by release 7.1 open under
     release 7.0, a Discard is taken there at any moment, and passkeys, an addendum and the letterhead are the same. A practice's pages are the
     same files, and an open page goes on. A step of Dictation whose send is out is finished by release 7.1's worker before it stops, of a visit
     all the parts of its recording, up to 60 minutes; one still in line is ended by release 7.0's with nothing sent: a dictation or a visit in
     line for its words fails with its recording kept, and what was not done can be asked for again after a forward install. One whose check was
     in line stands in review marked "Not checked against your words", and Sign stays off until its doctor presses "I compared it myself" (a
     visit's page says "the conversation" for "your words"). So the switch-back is made, where it can wait, while nobody is recording.
     switchback_read_r71.sh counts the documents that hold a date the agents read and those in the middle of such a check, refuses nothing for
     them, and lists the runs and rounds of limits 2 and 4, the dictations in line, the rows that stand in for discarded ones and the practices
     with a key, by id before the decision; it counts the passkeys and the signatures that name one.
- **The system packages go back with it**: release 7.0's kept image holds the older ones.
- The no-swap limit stays through a switch-back: this release's installer makes it, as release 7.0's own does, so release 7.0's web and worker
  are started with the one byte too, and the database keeps its number. The switch-back itself reads no number and no cgroup of the database, so
  a reset of that limit does not hold it up: the limit is restored afterwards.
- An app that did not end exit 0, or whose log has no exit line: its receipt first, then ops/INSTALL.md's Recovery notes for the state it names
  - a new pair that already serves is kept and app run again; that second app replaces release 7.1's own pair and moves the web 9150 -> 9151
  (STAGE_9151), so the post-check's ingress line and app's two lines about the pair and the ports are UNEXPECTED for that reason alone and are
  judged by the lead beside the first app's receipt, in words by which the live check then runs, and a switch-back then puts release 7.0 on
  9150; rollback-app, by hand through the door, only for the layouts named there, the database judged row by row first (RUNBOOK-r71.md item 12).

## Known limits

This release's own first.

- **A scan or a photo gets no date from this.** The API cites nothing from a picture, so nothing would hold the words that a read gives for it.
  Its date is entered by hand, at the upload or on its page, or the document is coded as undated, as before.
- **Both reads can make the same mistake**, and then a wrong date settles. The page shows the date with the words it was read from, above the
  codes, and offers the correction at no charge; the printed report does not say that a date was read.
- **How much it was tried**: twenty made-up documents, the right answers written down before, each read twice by helpers on the coders' own
  model without a paid call (2026-12-27), and twice by the live model (2026-12-28): both times no wrong date settled and all eleven clear ones
  did. No real doctor's document was tried.
- **A sheet of late 2026 found damaged ends such a round after the check was paid**, not before; a Retry uses the check's reads again. An
  install, or a way back, in the middle of a check pays that document's two reads once more. Documents coded before stay as they are, and the
  bulk upload reads its dates as before.
- **Which unit a number always comes in is the agents' own judgment.** Nothing beside the document says that the doctor did not say it. The
  second reader holds each number against the dictation, and the doctor reads the document before they sign it. The same holds of a doubt: that
  one is there the second reader has to see. Both were found and tried on made-up dictations alone (DICTATION_TEST_RESULT, UNITS_CHECK_RESULT).
- **A unit that is left open is named, not asked** (DA-23): a dose can be signed without its unit, after its doctor was told of it beside the
  document.
- **A doubt that is settled can be asked once more**: where a doctor settles it by changing the line and then asks in writing for something
  else, because a changed line leaves no sentence among what they decided. Older than this release, and a recorded visit has it too; it stands
  on the list for the release after this one.
- **A schedule can have day numbers where its dates belong**: where the doctor said the first day alone, its later rows may say "Day 15" or "14
  days after" and no date. A chemotherapy calendar of twelve cycles came out so in the whole test and in the small check, each time with its
  doses right. The doctor reads it before they sign it, and the next release mends it.
- **The updates are those of 2026-12-28.** Docker keeps them until a release names a newer day in the Dockerfile. The weekly check, from now on,
  asks Debian and PyPI every Monday about the packages of the image that serves, by the list committed after each act and after a switch-back.
  What it covers the manual says (ops/INSTALL.md, "The image's Debian packages and its Python").
- **The build needs three archives of the network** (docker's, Debian's and PyPI's) wherever docker no longer holds a layer. The rehearsal
  builds the revision before the day; if one of them does not answer in the act, the image phase ends and nothing of live has changed.
- **What release 7.0's declaration tells of the stored files stands** (docs/foundation/mutations/20261228-cpt-studio-release-7-0-install.md,
  Known limits): if the key is lost, all that is sealed is lost, for good; what sealing does not reach; the copy that its act took lies on this
  same server, and this act takes none and removes none (RUNBOOK-r71.md, Close-out); the site's key cannot be changed; what happens while the
  key is away.
- **Everything else that is known stands as release 6.10's declaration tells it**
  (docs/foundation/mutations/20261227-cpt-studio-release-6-10-install.md, Known limits), of the two sheets of changed codes and of CMS's
  entries, units and modifiers, which reach to 2027-03-31; and what that one leaves to the declarations of releases 6.9 and 6.8
  (docs/foundation/mutations/20261227-cpt-studio-release-6-9-install.md and 20261227-cpt-studio-release-6-8-install.md), of Dictation, of a
  recorded visit, of the pages, of passkeys and holds and of the limits of the containers: nothing of it moves here, but for what those three
  say was never tried with real sends of Dictation's agents. DICTATION_TEST_RESULT tells now what was: the live agents, and made-up dictations,
  addenda and visits, and of voices one acted consultation; still no real doctor's dictation and no real visit. What an install meets of it, and
  what bears on coding, comes here again.
- **An install, and any stop of the worker, waits for the visit whose recording is being written down**, up to 60 minutes.
- **Dictation is for made-up patients alone**, until the four items that dictation/owed.py still holds are done, the contracts with the two
  vendors are signed and what release 1b still owes is done (D400); a visit until its own list there, ten items, is done as well. What release
  1b owes is listed in release 7.0's act report (docs/deploy-reports/20261228-cpt-studio-cda5653b-release-7-0-install-and-live-check.md, Known
  limits); of it this release brings the weekly look at the program's libraries, and nothing else.
- **A document in line at the switch goes on under this release.** pre_app_r71.sh requires no job queued or running, so this is a document sent
  in the minutes between its reading and the switch, against the stay-off. What it has paid for is kept, but for the two reads of a check that
  was asked for no date where nobody typed one: they are paid once more. **So does a dictation begun in those minutes**: its form, its steps and
  its states are the same in both releases, and its open page goes on; a step that was under way when the old worker stopped is finished by that
  worker first.
- **The live key's access to the two models** is read once more before app: were the account refused claude-opus-5-6 or out of credit, coding
  would stop everywhere, and a switch-back would not help, because release 7.0 asks the same model. No script of the package makes the counts or
  would say they were not made.
- **Release 6.0's limits on how documents are coded still stand**; they are in its own declaration
  (docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md). Among them: every paid test was made on made-up documents, one run
  each, and no real doctor's document was tried; the bulk upload's date reads and the document search stay on claude-fable-5-2, because nobody
  has tested them on claude-opus-5-6; a damaged PDF can read otherwise than in release 5.1.
- **The switch-back** is read in both releases' code and rehearsed on a test copy. It was never made on the live host with this pair.

## What is not claimed

- That Dictation may be used for a real patient.
- That a date the agents read is right: two of them agreed on it and its words stand in the document, and a person can correct it.
- That a scan's date is read.
- That a unit which the agents wrote is the one the doctor meant, or that every doubt is found: the doctor reads the document before they sign
  it.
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
(RUNBOOK-r71.md, "After a STOP of a look at the stored files"). Where a look says that there is no usable key or that the key opens none of the
practices' keys, nobody stops, restarts or replaces the web or the worker, which may hold the only key, and nobody restarts the server.

The install's own: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act under this declaration (After a PRE-APP
STOP) - among them a migration pending; a request of the made-up note that moved otherwise than "What does not move" says; a dictation under
way, there or at act_r71.sh's own look right before app, a send of one without an outcome, the image's library or one of its four agents
other than declared, its pypdf or sqlparse at another version, and the database's two numbers other than 536870912 and 536870913; a coding
model missing, extra or other than the declared line stops the act at its first preflight when the revision's installer holds it, and is an
UNEXPECTED line of the post-check when app's receipt or either container does; the free token counts of claude-opus-5-6 and claude-haiku-5-5
with the installed key, either one refused, or not made, stops the act before app; an UNEXPECTED line or any exit but 0 in the post-check or
the live check keeps the QUIET-HOLD and the stay-off until judged (a systemd unit without MemorySwapMax=1 is such a line, and by itself no
reason to switch back); a 5xx of the new web in its first hour but /health/ is STOP AND JUDGE; an objection of the owner's to a told item
stops the act before the next phase up to app (after app, the lead decides the switch-back before the live check); MAIN_DIFF 1 stops before
the commit or the merge; a baseline reading that baseline_r71.sh judges SWAP RESET (its exit 5) is restored under its own ruled act before
any number of it is used.

## The window

STAY_OFF_FROM Monday 28 December 2026, 05:10 UTC = Sunday 27 December 2026, 21:10 Pacific (PST), until the owner is told the install finished; WINDOW Monday 28 December 2026, 05:10 to Monday 28 December 2026, 07:10 UTC = Sunday 27 December 2026, 21:10 to Sunday 27 December 2026, 23:10 Pacific (PST) (the phases about 2 minutes on the test copy, about 14 on live by release
7.0's act, to which the checks after them add about two; the site kept online), placed away from MAINTENANCE_TIMES last_maintenance_daily 2026-12-27T19:20:16Z and last_maintenance_weekly 2026-12-28T01:55:53Z (baseline_r71.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r71-act-20261228/lead/before-told/baseline-r71-before-told-20261228T042635Z.exit -, its stderr empty, read_at 2026-12-28T04:26:35Z - 19 min 5 s BEFORE the told message (04:45:40Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r71-act-20261228/lead/before-told/baseline-r71-before-told-20261228T042635Z.txt, lines 341 and 342, sha256 d1e55c398645ca2e, its swap limit held): a daily at the same time of day (19:20:16Z) falls outside the WINDOW (2026-12-28T05:10Z to 07:10Z); the weekly ran Monday 28 December 2026 01:55Z and falls next on Monday 4 January 2027 01:55Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall);
the owner told at 2026-12-28T04:45:40Z (line 49707 of the record of the session 87370c08-bc9b-4fc8-b4cf-da1b0b00c6a9, the last message of its turn, 2896 characters, sha256 1ad0fb3ac57077bbf773bd4c24984efff02b47f373a770f50f2768731c5e122d, its text kept at /home/claude/cpt-r71-act-20261228/lead/told/told-1.md); no changing phase up to app starts after the window's end.
