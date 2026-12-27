# Prospective declaration: CPT Studio release 6.9 (fec561e6b300 to c1210156da43), the procedure codes of 2027 for documents dated in 2027 or with no known date - blue/green over release 6.8 with the site kept online: the code and, before app, CMS's two files of 2027's first quarter (cms-facts); no migration, no request moved for a document dated 2026 or before and none of Dictation, no coding model moved, no new package, no static file moved and the client build as it was, no provisioning, no nginx change, billing off, Dictation left on in all ten practices

<!-- DRAFT. It becomes docs/foundation/mutations/20261227-cpt-studio-release-6-9-install.md, in the directory the ruled-act gate reads;
the lead commits it, never the package's preparation. Every upper-case name in double braces is a placeholder (PLACEHOLDERS.md says who
fills it and from what read); act_r69.sh refuses the committed declaration while one is left. The lines that end in one value between
backquotes, the act checkout in parentheses, the package paragraph, the stages, the Baseline block, the database container's line below it,
the table of deltas before app (cms-facts: six rows) and the deltas heading after it, with no row under it, are read by the scripts in
exactly these forms (no approval line: billing is off; NO access line: release 6.9 runs no access act). Written from release 6.8's draft and
its committed declaration, the cms-facts step from release 4.8's; tests/t_decl_r69.py and tests/t_docs_r69.py hold it to the scripts. The
package was derived at M0 (REPOINT-r69.md names it); repoint_r69.py moves it to the merge commit on main of its one pull request, from which
the revision's placeholders are filled. -->

Authority: the owner's word of 2026-12-01 that public facts may be given to the agents now, and the AMA's own content only with its licence
(D499); of 2026-12-02 that the second reader is given CMS's own facts (D529), which this release carries into the next quarter; and of
2026-12-03 that agents do the work, with facts to read, and no coded rules (D568); the ruling recorded for this release in its own pull
request (docs/foundation/rulings/2026-12-27-cpt-studio-code-year-2027.md), with D1359; and D458 (no questions: decide, do, record; money,
keys and deletion of data stay the owner's). It takes nothing away from anybody. No key is made, copied or rotated by this act. Standing
authority (AGENTS.md: build, prove, ship, record); the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 6.8's installed revision to the revision)

`fec561e6b3008a930caca934b24a58fda269cf81..c1210156da4357cbed07e2d7d1be72101bb00627`: 22 files changed, 2881 insertions(+), 93 deletions(-) - 17 under cpt-studio/ (17 files changed, 1484 insertions(+), 92 deletions(-)), 4 under docs/ and scripts/ci/verify-cpt-studio.sh, the list of tests that CI wants to have seen run (git diff --shortstat, read at this fill); 5 files of the application move, all of studio/: fable/client.py, jobs.py, reference/code_year.py, reference/code_years/cpt-2027.txt, reference/importers.py (the sheet of what changed in the procedure codes for 2027, 55,826 bytes, sha256 787bd52a8c389567, and what puts it, by the document's own date, before what the two agents of coding are told; and the import of CMS's table of units also under a name with a revision's mark); none of Dictation; beside the application, the installer and the tests, the manual (ops/INSTALL.md), ARCHITECTURE.md and the accuracy test's reader of a stored request, which lies in no image (ops/eval/export_round.py); no migration, no table and no column; no setting, no address and no audit event; of the installer CMS_FACTS_FILES, eleven files where nine were (medicare-ncci-q1-2027-practitioner-services-mue-table.zip, january-2027-alpha-numeric-hcpcs-file.zip: 15,664 rows), and the words that count them; no static file and no template, and the client build stays customer-2026-12-30; nothing else under studio/fable/ or studio/reference/, none of specialty.py, quotecheck.py, pagecheck.py and dates.py of studio/ nor the worker's command; what Dictation's four agents are told, of a dictation, an addendum or a visit, word for word as it was, with the kinds, the models and the form of a note; no requirement or deploy file (the Dockerfile among them); first-parent merges, release 6.9's own one: #1647 (c1210156d, feat/code-year-2027-20261227: 20 files changed, 1554 insertions(+), 93 deletions(-): "The procedure codes of 2027: both coders are told the year's sheet, by the date of service (release 6.9)"); and #1646 (69b0563fb, docs alone: 1 file changed, 282 insertions(+): "Record CPT Studio release 6.8's install and its live check"), #1645 (1f7724161, docs alone: 1 file changed, 1045 insertions(+): "Declare CPT Studio release 6.8's install (4eea83461485 to fec561e6b300): small things left from releases 6.6 and 6.7"); release_r69.json re-derived at the revision by repoint_r69.py - written from DELTAS-r69.md and `git diff --shortstat fec561e6b300... <rev>` at the revision (DIFF_STAT), its first-parent
merges since release 6.8 named (DIFF_MERGES: release 6.9's own one, #1647; release 6.8's declaration (#1645) and its act report (#1646),
documents alone). Nothing outside cpt-studio/ is built or installed by this act.

Why: from 2027-01-01 another year of procedure codes is in force, and what is installed knows nothing of it. CMS's own files show 111 new
codes of the main series (Category I) and others that end, maternity care in a new structure, and Medicare's visit add-on G2211 replaced.
The coding models know next to none of it (asked four times on 2026-12-27, without a tool), what the coder and the checker are told says
"current as of 2026", and CMS's tables of units and of modifiers on live end on 2026-12-31. A document dated in 2027 would be coded by the
book of 2026, and nothing would say so.

What moves: (1) **What the coder and the checker are told of a document dated in 2027, and of one whose date is not known**: the year, and a
sheet, one text in our own words of what changed in the procedure codes for 2027. The agents read it; no code decides by it. (2) **CMS's
2027-Q1 practitioner MUE table and its January 2027 Alpha-Numeric HCPCS file**, both 2027-01-01 to 2027-03-31: fetched on 2026-12-27 from
CMS's own public links with no agreement in front of them, pinned by size and sha256 after the nine, which keep their order (install.py
CMS_FACTS_FILES, eleven files now), and imported by this act before app, 15,275 MUE rows and 389 modifiers. A round dated from 2027-01-01 to
2027-03-31 keeps CMS's files of its own quarter, and its checker is told their facts as one of 2026 is told 2026's. (3) **The importer**
accepts a revision mark after the date in the MUE table's name, _R and one or two digits, and nothing else: CMS named this one
MCR_MUE_PractitionerServices_Eff_01-01-2027_R1.csv, and release 6.8's importer refuses it (studio/reference/importers.py). With them tests
and documents, the manual among them (ops/INSTALL.md); the accuracy test's reader of a stored request (ops/eval/export_round.py), which lies
in no image and which no step of the act runs; and, outside cpt-studio/, the list of tests that CI wants to have seen run
(scripts/ci/verify-cpt-studio.sh). The files are named in DELTAS-r69.md.

What does not move: **every request for a document dated 2026 or before, byte for byte**: what the coder and the checker are asked of it,
and what every other agent is asked of any document (what holds it: the branch's own tests of the requests, and in the rehearsal, before app
and after it the requests of a made-up note for days before 2027, made by both releases' images and compared; nothing sent); every coding
model; every migration, table, setting, address, template and page; the client build, customer-2026-12-30, so an open page goes on;
Dictation, whole; the installer but for the two files more and the words that count them, so its seven feature settings, its documents at
once (8), its worker's memory (2560m) and the one byte of memory + swap of every container are as they were; requirements.txt, the
Dockerfile and every file of deploy/; the ICD-10-CM lists and their official text, which reach to 2027-09-30 already; the sealing of stored
files, built and switched off, and the key made for it; and made-up patients alone.

Revision to install: `c1210156da4357cbed07e2d7d1be72101bb00627`, the merge commit on main of release 6.9's one pull request (#1647, feat/code-year-2027-20261227, at
the final head f182ffe00541977421ec854d8d46722b0a0d176e: REPOINT-r69.md). Release 6.8's installed revision,
the pair this act replaces: `fec561e6b3008a930caca934b24a58fda269cf81` (installed 2026-12-27, D1358: image cpt-studio:fec561e6b300 =
sha256:ddbe630975c1c89d1a8268545972021baa9e88fbd37286a92315e07dfe62d857, its web on 127.0.0.1:9150 behind STAGE_9150 since its own app's
blue/green switch, 9151 -> 9150 at 04:14:08Z, app-20261227T042432222039Z.json; read before app by pre_app_r69.sh: the running web's and
worker's revision labels, the web on 127.0.0.1:9150; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration (/opt/meddoc-pro/.worktrees/cpt-r69-act-20261227),
every phase through /home/claude/cpt-r69-act-20261227/release/act_r69.sh, which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh
--declaration docs/foundation/mutations/20261227-cpt-studio-release-6-9-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision c1210156da4357cbed07e2d7d1be72101bb00627 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with the door's ceiling
RULED_ACT_MAX_SECS=9000, fixed in act_r69.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r69.sh compares the first nine at every phase - a difference refuses a changing phase, and a
read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r69.sh its own five, a difference a bound stop):
act_r69.sh 55c11cad04426ce3, pre_app_r69.sh dff14e6e507131c1, post_check_r69.sh ac44af956b8a6f91, baseline_r69.sh
a77ed21ac0e69c17, baseline_compare_r69.py 5b473c1f76c817c4, baseline_diff_r69.sh b48839a1ff577cca, live_check_r69.py
8f9c25f3ed9743c7, access_report_r69.sh bb5619568d12cde3, request_texts_r69.py 24dbcf60f343db12, and the reads made around
the act, held_check_r69.sh a909b9bd1f108111, main_diff_r69.sh 81c6855b8511a684 and switchback_read_r69.sh
629dd6c7f4cc3c4a; release 6.8's baseline_r68.sh a0948bcaeafc0bdc, unchanged, run by baseline_r69.sh only at its full sha256 (and
the chain under it, each at its own pin).

Only that paragraph binds the package: act_r69.sh and post_check_r69.sh read it from its first line to the blank line after it, each script
named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The agent's flat file the live check reads is made
by release 4.4's own script, run by its path and unchanged (RUNBOOK-r69.md item 6): it stands in no binding paragraph of release 6.9 and is
never hashed by this package. The folder of CMS's files that the act names (/home/claude/cpt-r69-act-20261227/release/cms-facts) is held to
the revision's pins by the installer itself before anything is copied, and by cms_facts_dir_r69.py when it is made (RUNBOOK-r69.md item 6a).

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The installer's seven literals, release 6.8's: release_r69.json seven_settings. Neither check's effort is given, each the coder's: a container
or an installer that names CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 6.8.)

Coding models before: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
(NO MODEL MOVES: the two lines hold the same nine. The line at install is what the revision's installer writes (install.py CODING_MODELS) into
the web, the worker and every one-shot but the image phase's own checks of the image; the line before is what release 6.8's post-check read in
its web and its worker (2026-12-27, 04:25:00Z), and what a switch-back gives them again. Dictation's four agents are none of the nine: their two
models stand in the code (dictation/agents/steps.py AGENTS: claude-opus-5-6 writes, checks and corrects, claude-haiku-5-5 hears the kind), and
pre_app_r69.sh reads them in the image itself. A name missing, a name more or another model stops the act at its first preflight, where the
revision's installer holds it, and after app is an UNEXPECTED line of the post-check, which reads app's receipt and both containers.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 6.8's, unmoved: release_r69.json coding_figures. pre_app_r69.sh holds them in the running web and worker before app, post_check_r69.sh
in app's receipt and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354561`.
Worker memory at install: `memory=2684354560 memory_swap=2684354561`.
(2560m and, as memory + swap, one byte more, which leaves the worker no swap and stays through a daemon-reload of the host (R52-3).
pre_app_r69.sh holds the running worker to the first line, post_check_r69.sh the one app starts to the second, with the web's, the converter's
and the database's own two numbers, the cgroup's memory.swap.max 0 in each of the four and, in all but the database, MemorySwapMax=1 in the
systemd unit.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off; turning it on is class (d), the owner's, a package of its own. No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept since. No "Dictation access at install:" line - release 6.9 runs no access act; act_r69.sh and
post_check_r69.sh refuse such a line. All ten practices have Dictation switched on: five since release 4.2's act, the other five by acts of
their own on 2026-12-24 (DA-6), so all ten since 17:08:30Z that day. They keep it: every r46_access row of the Baseline reads `on`, and this act
writes none.)

The stages: STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` and STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` (the revision's HTTPS template rendered for each port by its installer's
own render - byte-identical to release 6.8's, 5939fd71656a... and 994705fe8e61..., deploy/ unchanged since release 6.8; quillmd-cpt holds
STAGE_9150 before app, written by release 6.8's own app at its S3, 2026-12-27 04:14:08Z; app's S3 writes STAGE_9151).

## The phases, in order (act_r69.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 6.8's on 9150).
2. `image` - the revision's image `cpt-studio:c1210156da43`, built as the installer builds it, on baseline_diff_r69.sh's BASELINE PASS at
   most 900 s old. Its requirements are release 6.8's, so its requirements (pip) layer is a cache hit only if release 6.8's act-built layer
   survived, else it is built again from the same pins - pip install against PyPI, WITH the network. About 18 s for that
   layer: the rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said which). A download that fails ends this phase alone:
   nothing of live has changed, and the phase is run again once the network answers, after a new preflight and a new BASELINE PASS.
3. `converter` - the revision's converter (sealed, no network), replacing release 6.8's. After it the lead's free token counts of
   claude-opus-5-6 and claude-haiku-5-5 with the installed key, and beside them the one of a whole made-up request of 2027, with the sheet
   and without it (MODEL_ACCESS_RESULT's condition; no phase, nothing generated, nothing written).
4. `cms-facts` - release 4.8's phase, back for this one act (`--cms-facts-dir /home/claude/cpt-r69-act-20261227/release/cms-facts`): the
   eleven files of the revision's CMS_FACTS_FILES, each held to its pins and its download receipt before anything is copied, then each
   copied into the files volume and imported in the revision's one-shot, one transaction a file: the nine that live holds answered "already
   loaded", the two of 2027's first quarter loaded - the table of deltas before app below, exactly. It writes live rows, and the way back is
   to leave them, so it runs on a new BASELINE PASS at most 900 s old. A run that failed is run again only on a decision, its receipt read
   first: a file of 2027 imported before its stop, or a stop at such a file's import, may have moved a row; a stop anywhere else moved none.
5. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
6. (pre_app_r69.sh, not a phase - PRE-APP PASS: NO migration pending; the rows cms-facts moved exactly as the table before app names them;
   no dictation under way (r61_dictation: none being recorded - a piece of its sound less than ten minutes old -, no step of its agents
   queued or running, no send reserved, sending or without an outcome); in the image itself, asked once with no network, no database and no
   secret, Dictation's library - 51 groups (49 specialties, general documents, schedules), 510 kinds, release 1 - and its four agents on the
   two models above, and pypdf 7.4.2 and sqlparse 0.6.1; the database's limit as it has stood since 2026-12-22; the serving pair release
   6.8's, its coding figures and its worker's memory the lines before, its web and its worker each with the key of the stored files; no job
   queued or running and no send in flight) then `app` - `--coding-mode live
   --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live --speech-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (nothing to apply), the blue/green switch 9150 -> 9151,
   the new pair given the nine coding models of the line above beside release 6.8's seven feature settings, its web and its worker each the key
   of the stored files, as release 6.8's have it, 8 documents at once and its worker the 2560m cap, the stored states recomputed (none expected
   to change). The last of its refusals, right before the door: act_r69.sh reads once more that no dictation is under way, because the pre-app
   reading may be 900 s old by then; where one is, or where it could not be read, nothing is started.
7. `verify` - read-only, holding app's availability gate. It judges no key of the stored files: app's receipt (`files_key` true) and the
   post-check's own reads of the containers do.
No secrets, cert, https-vhost, access act, icd10cm-tables, provisioning or billing-grant phase, and no db phase. No phase before `app`
changes the web or the worker, and of the database `cms-facts` alone adds what the table before app names. `converter` replaces the
container that turns a Word file into a PDF; a conversion asked for in those few seconds fails as busy and can be retried (ops/INSTALL.md).

## What the owner and members see after the install

**On the pages nothing.** What changes is which codes a document dated in 2027 gets: the ones in force in 2027, where the sheet tells what
changed. One sent with no date is told the same, and the agents read its date in the document itself: for a service before 2027 they are
told to use the codes in force on its day. Where the public sources leave open which code fits, the sheet says so, and the code then waits
for an answer: its question asks the office to look in its own code book of 2027 or, for one of Medicare's own G codes, to ask its Medicare
contractor. The page, the review and the report look as they do today, and a document dated 2026 or before is coded as it is today.

**An open page goes on.** The client build does not move, and no file of a page does.

**Nothing is coded again and no dictation changes.** No code, status or price of a document moves at the install, and no
document is read again: one dated in 2027 that was coded before the install keeps its codes. Nothing codes it again by itself,
and Retry does not take it. It is coded by the codes of 2027 once a person of its practice enters its day under "Correct the
date of service", the day already typed too, or answers one of its questions: each starts a new review over the whole document.

**Nobody sees anything of the key of the stored files.** No file is encrypted yet, and no page says so.

**Made-up patients only.** That does not change: the page asks for the doctor's word on it at each dictation and at each visit, and nothing but
the owner's two vendor contracts and the open lists in dictation/owed.py lifts it.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new to a provider (GET and HEAD, the GI agent's own
  sign-in and sign-out, and release 6.5's address asked for a document that is nobody's; signed out, Retry's address is asked for the same
  nobody's document beside it, and both refuse).
- After install, billing off: a document dated 2026 or before costs what it did, and so do a dictation and a visit. One dated in 2027, or
  with no known date, costs more, because the coder and the checker each read the sheet: about 12 US cents each time it is coded alone, less than 1 cent when another such document was coded within the five minutes before (counted by the provider, free of charge, with the live key on 2026-12-27 at 09:54Z: one whole made-up request of 2027 is 27,409 tokens, 23,411 of them the sheet, where 22,066 had been reckoned from its length and the owner had been told about 11 cents; at the prices of claude-opus-5-6 for writing and for reading the provider's five-minute cache that is 11.7 cents and 0.5 for a document coded alone; an answered question, a corrected date and a Retry each code a document again; documents begun at the same moment, up to 8 of a bulk upload, each cost as one coded alone). A document's ceiling stays 25 US
  dollars, a dictation's 3 and a visit's 12.
- ACT_MINUTES: 3 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -: r1's build time, its
  pip layer built or cached as it says (PIP_LAYER_SECONDS), plus the converter, cms-facts, the pre-app reads, app and verify). On live,
  release 6.8's phases took 12 min 50 s from the image's start to verify's end, ten of them app's wait for the old web's connections, which
  ran to its bound of 600 s (D1358); it had no cms-facts, which took 47 s there in release 4.8's act, with nine files (2026-12-21).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 21 of 21 exited 0; checks: 2967 of 2967 passed; the syntax test counted in its second run` - the whole runner at the revision: tests/run_tests.sh c1210156da4357cbed07e2d7d1be72101bb00627 /opt/meddoc-pro/.worktrees/cpt-r69-read-20261227, after the repoint's --apply (REPOINT-RECORD-20261227T095250Z.md) and derive/sha_list_r69.py; and the whole mutation batch at the revision, tests/run_mutants.sh in 3 parts at once (--only, every id in exactly one part, the test database's part beside run_tests.sh, the two kept apart by the package's own lock around that database): 682 of 682 breakages caught by their own check, each restored sha256-equal, their 58 unbroken controls passed, every file of the package unchanged by each part (lead/proof/prove.py, sha256 45a182937c636fe3; /home/claude/cpt-r69-act-20261227/lead/proof/c1210156da43/result.json, sha256 89c0ff47bfa66051; /home/claude/cpt-r69-act-20261227/lead/proof/c1210156da43/console.log, sha256 4b70c4864b5447fd). In the first pass the package's own test of its files' modes was red on the eleven copies of CMS's files: the package's own tool writes them 0400, and that test knows 0600 and 0700 alone (tests/t_syntax_r69.py; the copies stand outside the package's list of sums). With it the 7 breakages were not judged that this test or the emulated repoint judges, which runs the package's tests on a copy (serial 2, part-0 2, part-1 3); none survived. The eleven files were given mode 0600 at 2026-12-27T10:14:33Z, their sizes and sums the same, no file of the list touched; then that test and those 7 breakages ran again on the same revision and package, and are counted there (lead/proof/read_mode.py, sha256 7f5bffa6129abaad; the first pass's own result: /home/claude/cpt-r69-act-20261227/lead/proof/c1210156da43/first-result.json, sha256 81253af454715c97). For c1210156da43
- CANDIDATE_TREE: main_diff_r69.sh with the revision c1210156da43 against itself: the line after `diff rc` 0 (console /home/claude/cpt-r69-act-20261227/release/act/main-diff-r69-20261227T095301Z.console, sha256 7747544096980b07) - an identity by design: the candidate (act_r69.sh's, release_r69.json's and derive_r69.py's) is since repoint_r69.py's move (REPOINT-RECORD-20261227T095250Z.md) the revision itself, whose tree cfcb8b2edd49c0d309819efb30506ce86ca4122c is its own; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r69.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- CMS_LINKS_RESULT: both links fetched again at 2026-12-27T09:24:06Z, 24 minutes before the merge at 2026-12-27T09:48:31Z: each gave the very file that is pinned - medicare-ncci-q1-2027-practitioner-services-mue-table.zip, 409,866 bytes, sha256 dae4b7a1c31c9932; january-2027-alpha-numeric-hcpcs-file.zip, 2,579,021 bytes, sha256 3431c598c98c8a08 - and CMS's pages still offer both (lead/fill/cms_links.py against the pins at f182ffe00541, its last line CMS_LINKS_EQUAL; /home/claude/cpt-r69-act-20261227/lead/fill/cms-links/20261227T092406Z/result.json, sha256 185c1f5c901024e5) (CMS's two files, fetched once more from their own links shortly before the merge: RUNBOOK-r69.md item 0)
- SUITE_RESULT: what ran - the whole suite as CI runs it, on the revision itself: main's own cpt-studio run 52090415355 checked out c1210156da4357cbed07e2d7d1be72101bb00627 (tree cfcb8b2edd49c0d309819efb30506ce86ca4122c), success: the Django suite in 6 parts at the same time, its 6091 tests in 256 modules each in exactly one - Ran 6050, OK (skipped=31); identity - Ran 33, OK; the release 3 list - Ran 462, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1620, OK (skipped=29); verification - Ran 62, OK; ops/test_walk.cjs 126 passed of 140, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r69-act-20261227/lead/ci/cpt-studio-c1210156da4357cbed07e2d7d1be72101bb00627.log, sha256 e56fbf24485b2e3d). CI skips every browser test (BROWSER_GATE).
- BROWSER_GATE: run, not carried: here, on the clean head 5df8d71f4f95, 2026-12-27T08:28:01Z to 2026-12-27T09:00:59Z: the 16 Chromium modules with Playwright, 48 pieces, each its own process and database, 6 at a time: 128 tests, all OK, none skipped (test_lists 77, test_session_news 5, test_dictation_walk 1, test_dictation_page_browser 14, test_ax_browser 1, test_bulk_layout_browser 1, test_d820_browser 1, test_empty_box_browser 1, test_hold_browser 1, test_redraw_browser 1, test_room_browser 1, test_stall_browser 1, test_place_browser 1, test_dictation_passkeys_browser 1, test_dictation_addendum_browser 1, test_dictation_visit_walk 20; /home/claude/cpt-r52-20261222/logs/y1-browser/RESULT.txt, sha256 4914638360fe3c2f); ops/test_walk.cjs with Playwright 183 of 183, none skipped, and the page tests 1395 of 1395 in five files (/home/claude/cpt-r52-20261222/logs/y1-browser/js-test_walk.log, sha256 9f2c88c6ce3a900d; js-app.test.log, sha256 dc605fa467ff5f7f; js-billing.test.log, sha256 036e3759da084dbc; js-bulk.test.log, sha256 99fb18cb525be556; js-dictation.test.log, sha256 656e5fe38a9061c4; js-main_parity.test.log, sha256 2add4dfd5d515a60). All 48 passed at the first time. After its pieces the same run passed 18 of 18 of ops/test_viewer_speed.cjs, which CI does not run (/home/claude/cpt-r52-20261222/logs/y1-browser/js-test_viewer_speed.log, sha256 5bfd0ae69d734f88). Since that head the revision moves under cpt-studio/ ARCHITECTURE.md, ops/INSTALL.md, ops/eval/export_round.py, studio/reference/code_year.py, studio/reference/code_years/cpt-2027.txt, tests/test_request_identity.py: tests, the installer, the test of CMS's files in it and its manual, what the two agents of coding are asked, the accuracy test's reader of a stored request and ARCHITECTURE.md; no page, script, style, template or view, and no file that these tests stand on. Of the same tests, in the two other engines of Playwright, on 5df8d71f4f95, the microphone one that the test makes: firefox: test_dictation_walk 1 (/home/claude/cpt-dict-visit-20261226/logs/engines/y1/firefox-tests.test_dictation_walk.log, sha256 9d9bac2f24e0fdd4), test_dictation_addendum_browser 1 (/home/claude/cpt-dict-visit-20261226/logs/engines/y1/firefox-tests.test_dictation_addendum_browser.log, sha256 ad96d61bb3ade85f), test_dictation_visit_walk 20 (/home/claude/cpt-dict-visit-20261226/logs/engines/y1/firefox-tests.test_dictation_visit_walk.log, sha256 79bb563e29066ee0); webkit: test_dictation_walk 1 (/home/claude/cpt-dict-visit-20261226/logs/engines/y1/webkit-tests.test_dictation_walk.log, sha256 41a96809ca2db733), test_dictation_addendum_browser 1 (/home/claude/cpt-dict-visit-20261226/logs/engines/y1/webkit-tests.test_dictation_addendum_browser.log, sha256 3fcbdf7e225545ab), test_dictation_page_browser 14 (/home/claude/cpt-dict-visit-20261226/logs/engines/y1/webkit-tests.test_dictation_page_browser.log, sha256 82a67739c63a9164), test_dictation_visit_walk 20 (/home/claude/cpt-dict-visit-20261226/logs/engines/y1/webkit-tests.test_dictation_visit_walk.log, sha256 8a63bef1d53e84df), all OK, none skipped; none of it on a real phone or tablet. As CI runs the walk, without Playwright: 126 passed of 140, 14 skipped (/home/claude/cpt-r69-act-20261227/lead/ci/cpt-studio-c1210156da4357cbed07e2d7d1be72101bb00627.log, sha256 e56fbf24485b2e3d). test_dictation_visit_walk walks a visit on the page, with sound that the tests make: a visit is recorded in two takes written down read corrected and signed; a start that does not get through is told aloud and the next is a start of its own; without a connection a visit goes on and all of it arrives once and in order; a visit loaded again waits for the doctor and names what was lost; what is lost at the two ends of a visit is told; a microphone that is gone is told at once and only the same one goes on by itself; a visit started in another tab pauses the first which has lost nothing; a dictation spoken in another tab pauses the visit which has none of its words; a visit that went on from another device takes nothing more from the first; a sign in that ends in mid visit keeps its sound for the same doctor; on a small screen the sign the clock and the button are seen from the first moment; a sign in that would end before the visit is renewed without losing the place; a no in the room deletes the visit also while the server is out of reach; another doctors sign in and a sign out by hand leave nothing of a visit; a visit is finished in the tab of the new sign in once the first has sent all of it; a visit resumed in a second tab is let go of by the first; a visit that comes to no note says why and what the doctor can do; what the doctor reads keeps its place while something is drawn above it; every screen fits however much was said; no screen on which a visit may stand speaks of a dictation. That a visit ends at 60 minutes, and that the page asks after a long silence, no browser module waits for: the page tests hold both (tests/frontend/dictation.test.cjs). test_dictation_page_browser presses "Code again with the addendum" on a coded note's page and follows it to the new review; test_dictation_addendum_browser opens the page of signed documents and the coded document's page with an addendum on them. No browser module presses "Copy text": the page tests hold what the press does (tests/frontend/dictation.test.cjs) and the server's the text it gets (tests/test_dictation_practice.py). None discards a visit or a dictation while a step of it is under way: the server's own tests do that (tests/test_dictation_discard.py). None sends a document of 2027: what the two agents of coding are then asked, the server's own tests hold (tests/test_code_year.py). None presses the console's button that removes a person's passkeys either: the server's own tests hold it (tests/test_dictation_passkeys.py, tests/test_admin_console.py) (made new for this release, on the commit that it names: no static file, template or view moves, so what a
  browser is given is release 6.8's, but the stand-in coder behind most of these tests does move)
- **Read by others before the merge, each told to refute it** (AGENTS.md: the adversarial pass): the change by two readers who each tried to break it, one what is asked of the models and one the money, Medicare's files, the way back and the papers, and after each a second reader who tried the points again and looked for more: 14 points in all, every one low, one of which did not stand and none of which is a fault in what a document is told, coded or charged; nine were put right before the merge, all of them words of the manual, the ruling and the code's own comments, and four stand (the message a person reads with a damaged sheet file, three old comments on the cache's marker, the evaluation's judge that cannot be given the texts of 2027 yet, one sentence of the ruling that is a little too narrow); the sheet itself by three readers of three fields of medicine with sources its makers had not used, and a second reader after each: 21 points, none of them a wrong new code, all but three rare ones mended, after which the sheet was tried again; each point was looked up by the lead before it was believed. What they showed is
  repaired, or stands under Known limits.
- CI_CITATION: read 2026-12-27T10:16:45Z by full SHA (c1210156da4357cbed07e2d7d1be72101bb00627; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r69-act-20261227/lead/ci/main-reading-20261227T101643Z.txt, sha256 d70296355d1c26ce): CI (push) run 52090415288 (2026-12-27T09:48:34Z to 2026-12-27T10:09:33Z, attempt 1); secrets-scan (push) run 52090415316 (2026-12-27T09:48:34Z to 2026-12-27T09:49:19Z, attempt 1) - each completed/success on that SHA; cpt-studio (push) run 52090415355 (2026-12-27T09:48:34Z to 2026-12-27T10:04:47Z, attempt 1) completed/success on that SHA. The pull request #1647's runs at its final head f182ffe00541977421ec854d8d46722b0a0d176e, read 2026-12-27T10:57:55Z by full SHA and by branch (/home/claude/cpt-r69-act-20261227/lead/ci/pr-reading-20261227T105754Z.txt, sha256 bc91f073a8897789): CI (pull_request) run 52087498244 (2026-12-27T09:22:30Z to 2026-12-27T09:47:42Z, attempt 1); cpt-studio (pull_request) run 52087498064 (2026-12-27T09:22:30Z to 2026-12-27T09:37:17Z, attempt 1); secrets-scan (pull_request) run 52087498100 (2026-12-27T09:22:30Z to 2026-12-27T09:23:09Z, attempt 1) - each completed/success before it merged; they ran on GitHub's test merge d988dc5dc7be0d0f55198d31c39309559bf13ff0, whose tree cfcb8b2edd49c0d309819efb30506ce86ca4122c is the merge commit's
- REHEARSAL_RESULT: PASS - `rehearsal_r69.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r69-act-20261227/rehearsal-1; the lead's run; r1 built as cpt-r69-test:c1210156da43 from c1210156da4357cbed07e2d7d1be72101bb00627, r0 as cpt-r69-test:fec561e6b300 from release 6.8) after its selftest (09:53:08Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 09:53:08Z, its verdict at 10:02:08Z: REHEARSAL PASS - every GATE line of both logs a PASS, 84 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 15, forward 29, bulk 8, back 18, again 14 gates passed, 0 failed; the load lines m 15, s 96, b 121 and f 214, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 6.8 served with the same nine, its own (D1273); no model moves; the key of the stored files made on the copy by release 6.8's own installer, and read-only in the web and the worker of every pair that served; cms-facts imported the two files of 2027's first quarter over the ten sources live holds, the other nine answered already loaded, in 64.8 s, and the switch-back left both; what a made-up document's agents are asked, read in both images: the same bytes for a day before 2027; PIP_LAYER_SECONDS c1210156da43: 18 cached; IMAGE_BUILD_TIME c1210156da43: docker build 5.0 s; ACT_MINUTES 3 (138 s, measured on the test copy: image 5.0 s - r1's build -, PIP_LAYER_SECONDS 18 s added (r1's pip layer: 18 cached); the teardown at 10:02:10Z (the images cpt-r69-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 3352e344a5177295 and harness/logs/rh.log sha256 3b25ff533a8db652
- PAID_CHECKS_RESULT: no paid send was made: 80 made-up documents were coded by stand-ins, agents outside the app that were given the app's own request texts, and judged against keys that two agents had agreed on blind (2026-12-27, 07:24Z to 09:12Z); with the sheet 787bd52a8c38, which is this revision's, 26 dated 2027 and 14 of July to December 2026 that were entered without a date: no line stood ready with a wrong code, a wrong unit or a wrong modifier, one product whose code the sheet does not name was held and asked about, and two documents drew one question too many; before that 50 with its first whole form: every code and every unit right in 50, right in everything in 47; asked as release 6.8 asks, none of six was right, and in four of them an ended code stood ready with no word to the office; the keys rest on the same public sources as the sheet
- MODEL_ACCESS_RESULT: both models answered the INSTALLED key in release 6.8's act: claude-opus-5-6 and claude-haiku-5-5, each by the app's own free token count in a throwaway container of release 6.8's image, both COUNTED by 2026-12-27T04:13:00Z (/home/claude/cpt-r68-act-20261227/release/act/model-access-20261227T041256Z.txt, sha256 5182ede7c24e94fa). No key was copied or rotated since: no receipt of a secrets phase is later than those counts (the names of the install receipts, read at this fill), and this act runs none. What that does not say is that the account still may at the hour of this act: so a free count naming each of the two is made inside the act, after image and converter and before app, in a container of the revision's image, and beside the two one of a whole made-up request of 2027 as the revision's own code writes it (no person's document, nothing generated, nothing billed); an unanswered count is made again; refused, or never answered, app does not run. The owner was told of it (OWNER_TOLD). For the revision c1210156da43 (what is known at the commit of the live key's account and the two models. **The act has its own
  condition beside it, before app: one free token count naming claude-opus-5-6 and one naming claude-haiku-5-5, each made with the installed key
  and answered** (RUNBOOK-r69.md item 11.3), **and one, made and answered alike, of a whole made-up request of 2027 as the revision's own
  code writes it, the sheet in it**. That third one shows before the switch that the provider takes a request of this form. Release 6.8's
  act made the first two and was answered (2026-12-27, 04:13:00Z). Any of the three refused or not made, app does not run)
- HELD_CHECK_RESULT: held_check_r69.sh fec561e6b3008a930caca934b24a58fda269cf81 c1210156da4357cbed07e2d7d1be72101bb00627, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-r69-read-20261227, as lead/after_merge.sh reads gives it; held_check_r69.sh a909b9bd1f108111; its output /home/claude/cpt-r69-act-20261227/release/act/held-check-c1210156da43-20261227T095254Z.txt, sha256 3cffd8767beb9e75, 66 lines, its stderr empty), its last line `possibly held: 5`: first-parent merges #1647 #1646 #1645; 8 runtime files (7 under cpt-studio/, the others: scripts/ci/verify-cpt-studio.sh: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 91 files; 61 declarations and reports naming a runtime file of the range - 1 report(s) (not held by kind) and 55 declarations, each with every named revision an ancestor of the running revision, and 5 READ IT lines, each judged by name and NOT HELD: docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done); docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md (a database swap-limit restore, done); docs/foundation/mutations/20261222-cpt-studio-db-no-swap-one-byte.md (the database's no-swap limit in the form that lasts, done). Of this range they name cpt-studio/ops/install.py alone. The one declaration merged since is release 6.8's own, whose act ran to its end (verify exit 0 at 2026-12-27T04:24:57Z). This range moves no file of deploy/, and of the installer the two pins of CMS's files of 2027 and the words that count the files, 29 lines, and none of those lines names a swap limit, a container's memory or nginx: it overtakes none of the 5
- MAIN_DIFF (reading 1): main_diff_r69.sh /opt/meddoc-pro/.worktrees/cpt-r69-read-20261227 c1210156da4357cbed07e2d7d1be72101bb00627 origin/main --fetch at 2026-12-27T11:02:18Z: fetch rc 0, origin/main c1210156da4357cbed07e2d7d1be72101bb00627, the line after `diff rc` 0 (console /home/claude/cpt-r69-act-20261227/release/act/main-diff-r69-20261227T110218Z.console, sha256 d9149c8ce5e5efad)
- OWNER_TOLD: 2026-12-27T10:06:18Z (line 167553 of the session's transcript, the last message of its turn, 3969 characters, sha256 681e8a988617b3be961fa54940a19d62ce8052caba53507125a653d2a751d04d, its text kept at /home/claude/cpt-r69-act-20261227/lead/told/told-1.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 167553, 2026-12-27T10:06:18Z) in the transcript read through line 170053 at this fill (the reader positive-controlled: from line 1 it reads the owner's 3 messages of the session)

## Baseline (read-only, `2026-12-27T11:02:15Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r69.sh are binding)

baseline_r69.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r69.sh, baseline_diff_r69.sh and post_check_r69.sh
hold the declared baseline file to this block byte for byte). Its chain, release 6.8's baseline_r68.sh at its pin and the chain under it, and
baseline_r69.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max 0 and memory.max 536870912, exit 0), and its
db_hostconfig row holds the database's numbers as they have stood since 2026-12-22 (memory 536870912, memory_swap 536870913), which
pre_app_r69.sh requires:

    read_at 2026-12-27T11:02:15Z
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
    login_attempts 281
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
    last_audit coding.round_done 2026-12-22T17:06:13Z 410162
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
    r1_table studio_accessrecord 1328
    r1_table studio_accessrecordrepeat 103
    r1_table studio_securityevent 56747
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 15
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
    table_rows studio_accessrecord 1328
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
    web_db_connection_ages 868,807,685,654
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
    r42_security_events dictation.sweep 56652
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
    r69_source cms-hcpcs-modifiers-april2026 2026-04-01/2026-06-30/c4c2d3d22507a498
    r69_source cms-hcpcs-modifiers-january2026 2026-01-01/2026-03-31/8f4a26de1eca8920
    r69_source cms-hcpcs-modifiers-july2026 2026-07-01/2026-09-30/5591fed257e4d230
    r69_source cms-hcpcs-modifiers-october2026 2026-10-01/2026-12-31/08c2202fa92c1d1f
    r69_source cms-mue-practitioner-2026q1 2026-01-01/2026-03-31/e8d68e1fd9838db1
    r69_source cms-mue-practitioner-2026q2 2026-04-01/2026-06-30/76a94f1fe345ade2
    r69_source cms-mue-practitioner-2026q3 2026-07-01/2026-09-30/8b288fb8ba11c81c
    r69_source cms-mue-practitioner-2026q4 2026-10-01/2026-12-31/4574336755ba4e49
    r69_source cms-pfs-rvu26d 2026-10-01/2026-12-31/521ff0f4ecbf13b5
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-27T07:45:47.791724219Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r69.sh holds it before app and post_check_r69.sh
after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:c1210156da43; converter replaces release
  6.8's converter with the revision's image, its two numbers release 6.8's (1610612736 and 1610612737 bytes).
- cms-facts: the rows of the table before app below and no other - two reference sources, CMS's MUE table of 2027-Q1 and the modifiers of its
  HCPCS file of January 2027, and their rows of code facts; the files volume gains two files, reference/<sha256>.zip (dae4b7a1c31c... and
  3431c598c98c...); its receipt in /home/claude/cpt-studio-install-20261023 (cms-facts-<stamp>.json: the eleven files in the pinned order, nine
  "already loaded" and two "loaded", CMS_FACTS checker); no audit event and no security event.
- app: no migration, so no row by the migrate; the stored states recomputed, none changed; no export made. The containers web and worker
  replaced 9150 -> 9151, each given the nine names of "Coding models at install:" beside release 6.8's seven feature settings, and in either
  environment one value moved, CPT_STUDIO_RELEASE_SHA, the image's own, which names the revision, and no name is added or taken out:
  CPT_STUDIO_FILES_KEK_FILE=/run/cpt-studio/files-kek.env and the one file it names, /etc/cpt-studio/files-kek.env, bound there read-only,
  are in these two containers and in no other, as in release 6.8's pair. Every limit of either container is release 6.8's - the web
  1073741824 and 1073741825, the worker 2684354560 and 2684354561, memory.swap.max 0 in each one's own cgroup; quillmd-cpt's upstream to
  9151 (STAGE_9151); release 6.8's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads, the ones of `/signed/` and of the list of
  addenda among them - all of the automated practice's own, and written after the post-check, so never in its comparison.

**Database deltas before app (cms-facts), against the baseline:**

    reference_sources 10 12
    reference_facts 81792 97456
    reference_source cms-mue-practitioner-2027q1 cms-mue-practitioner 2027-Q1 15275 <missing> 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-hcpcs-modifiers-january2027 cms-hcpcs-modifiers January-2027 389 <missing> 4d9481543fdc85850afd0a70ad8ab258
    r69_source cms-mue-practitioner-2027q1 <missing> 2027-01-01/2027-03-31/dae4b7a1c31c9932
    r69_source cms-hcpcs-modifiers-january2027 <missing> 2027-01-01/2027-03-31/3431c598c98c8a08

The rows cms-facts moves are these and no other: the two counts, each from the Baseline block's own value, up by two sources and by their
rows; each source's row, its key, kind, release and row count as the importer reads them from the file, and the md5 of its licence note; and
each one's window, with the first 16 characters of its file's sha256. The numbers are the files' own (release_r69.json cms_facts), and the
rehearsal's cms-facts step wrote the same. The nine sources that live holds of these files, the two of 2026-Q4 among them, stay as the
Baseline has them. act_r69.sh reads this table against the Baseline block at every phase, decl_precheck_r69.sh before the commit, and
pre_app_r69.sh before app (its BEFORE_APP_DELTAS file, item 10's awk): each declared row in both directions, any other row a difference.

**Database deltas against the reading app ran on:**

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r69.py's list, which pre_app_r69.sh, baseline_diff_r69.sh and
post_check_r69.sh all carry - are not compared by number. Release 6.9 declares no row here (it adds no migration and provisions nothing, and
what cms-facts imports moved before the reading app ran on), so none stands in this second table. post_check_r69.sh alone sets aside
r4_table studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which the worker's dictation loop
moves by one each 30 s: before app it may only grow, and after app every sweep since the Baseline reading is judged by its content (thirteen
counts, the standing ones one set throughout and every other 0). Release 4.3's r43_bulk_rate may only fall (the daily maintenance removes
the windows older than a day). Every other row of the reading is unchanged: release 6.6's four columns (r66_column), the two migration
counts (33 and 12), the clinical counts - encounters, documents, rounds, runs, answers, decisions, exports, dictations -, the members and
accounts (a password changed in the window is a finding), the reference sources, their windows (r69_source) and their facts as cms-facts
left them, and every workspace's Dictation switch row and category, workspace by workspace. A dictation begun, spoken into, signed or
discarded in the window moves rows of this kind, as an upload does, and one discarded while a send of it is out leaves the row that stands
in for it: it is named and it stops the act, before app and after it, and is never set aside.

## After the install: the live check (ordinary use, not a phase)

After post_check_r69.sh ends `post-check exit 0`: `live_check_r69.py --mode live` (GET, HEAD for the hashed static files, the GI agent's own
sign-in and sign-out, and release 6.5's address asked for a document that is nobody's, with one POST to Retry's address beside it, signed out,
to be refused alike): release 1 to 6.8's standing rows - both hosts' /health/ with the revision's digest, the sign-in, its cookies and the AMA
line, /api/session's keys, the console closed to a member, billing's 404s, an ended session refused, the admin host's, Dictation's routes as
unknown to the agent and signed out, the bulk upload's; release 4.6's plain page words, its upload name rule and the shell's accept list;
release 4.7's quote check words; release 4.8's anesthesia words; and release 5.1's, the sentence beside a mark that the second reading placed -,
every word cut from the revision's own app.js, never retyped.

What release 6.9 moves of it: the release's own name in /health/, and nothing else. /api/session with the revision's
client header (customer-2026-12-30, release 6.8's too) 200, so a page of release 6.8 left open goes on, and release
6.5's (customer-2026-12-29) 409 client_outdated. No static file moves: the revision's hashed app.js, dictation.js,
dictation.css, ops_session.js, styles.css, billing.js, bulk.js, bulk.css, dictation-worklet.js and signed.js are
each 200 and immutable, by release 6.8's own names (app.js 2ccbcaa4e962, styles.css 7bbf2fa8e540, billing.js 604f4adbf26f, dictation.js b1cf852e6037, dictation-worklet.js 6ed3cd391013, dictation.css 4e5527e03d30, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f, ops.css cdc57bb4ba2c, ops_session.js 2f24ab14da40, signed.js 488ca5deb6d7 - none moved, each release 6.8's own; each the md5 (first 12) of the revision's blob, recomputed at this fill). No address is new. Release 6.6's, `GET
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
agents, a library or a limit, nor a visit, an addendum, a letterhead, a legal hold, a recording's key, a passkey or the key of the stored
files, nor what the agents are asked of a document dated in 2027: pre_app_r69.sh and the post-check read those, in the image, in app's
receipt, in the containers and in the database. No live walk is planned: what this release changes shows in the codes of a document of 2027
alone, and on live nothing is coded without a paid round in a practice; what stands for it is the trial on made-up documents
(PAID_CHECKS_RESULT), what is asked compared in both releases' images, and the server's own tests. No account the lead can sign in with on
live may dictate (release 4.4's act report; D689), and a real doctor's visit is never one to test with (AGENTS.md: production verification -
never a real doctor's visit). The post-check log it takes is the newest post-check-r69-<stamp>.log in act/ (release 4.6's review, R3: a
later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r69-act-20261227/release/live_check_r69.py --tree <act>/cpt-studio --revision
c1210156da4357cbed07e2d7d1be72101bb00627 --mode live --agent-credentials <the GI agent's flat file> --post-check-log <the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r69.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 6.8 printed them; any 5xx of the new web
in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; every account's password hash, membership and workspace; every migration; every table of
Dictation, and its rows but by a doctor's use; every workspace's switch row; every reference source and its facts but the two that cms-facts
imports; what an agent is asked of a document dated 2026 or before; the stored codes, statuses, quotes, citations, page checks, reports and
exports (no export made, no stored PDF made again at install); the seven feature settings; the nine coding models; the coding figures; every
static file; the speech key's copy and the coder's copy (unrotated; read only by the application's own loaders: app's two checks of their
form, the worker, and the free token counts before app); every variable of the web's and the worker's environment but
CPT_STUDIO_RELEASE_SHA, the image's own, with no name added and none taken out; the files either is given; every limit of the web, the
worker and the converter; nginx's quillmd vhost and every co-tenant; the database container, its two numbers and its limit among them; every
file of /etc/cpt-studio/, the key of the stored files with its name, its owner and its mode among them; release 6.8's image (kept: the
switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image and again before cms-facts (at most 900 s old each);
cms-facts' receipt the eleven files, nine already loaded and two loaded (or already loaded after a failed first run, or on a continuation);
the free token counts of claude-opus-5-6 and claude-haiku-5-5 with the installed key answered, the one of a request of 2027 beside them, and
PRE-APP PASS, before app (no migration pending; the rows cms-facts moved exactly as declared; WHAT IS ASKED compared in both images, as
after app below; no dictation under way; the image's own library, agents and two package versions; the database's numbers 536870912 and
536870913 with memory.swap.max 0; release 6.8's pair on 9150 with 8 documents at once, its worker the declared memory before, and each of
the two with the key of the stored files, no job queued or running, release 4.6's and 4.8's rows as their use left them, release 6.6's four
columns as its app left them); verify ok; post-check exit 0 (no row moved but the set-aside ones; THE TWO SOURCES OF 2027 with their
windows, 2027-01-01 to 2027-03-31, and the two of 2026-Q4 as before; WHAT IS ASKED, made in the installed image with no network, no provider
and nothing written: of a made-up note, for days before 2027 the same bytes as release 6.8's image makes, for days of 2027 and with no date
the same but for the system text, which begins with the sheet, one and the same for the coder and the checker; THE FOUR FIGURES OF A VISIT
in the web and in the worker themselves, 12 dollars, 3,600 seconds, 4 worked on at once and 300 pieces in ten minutes, none of them given to
a container; THE KEY OF THE STORED FILES in app's receipt, and in the web and the worker, each with that one file read-only and the setting
that names it, in neither the converter nor the database; THE NINE CODING MODELS as declared in app's receipt and in both containers, none
missing, none more; the seven feature settings in the receipt and both containers and neither check's effort; the coding figures 8 and 25;
pypdf 7.4.2 and sqlparse 0.6.1 in the web and in the worker themselves; the web's, the worker's and the converter's two numbers one byte
apart, memory.swap.max 0 in each one's cgroup and MemorySwapMax=1 in each one's systemd unit, which a daemon-reload of the host puts back;
every workspace's switch row as before; release 6.8's pair replaced 9150 -> 9151); live check exit 0; the access report clean.

## Rollback per phase, and its limits

- Before cms-facts: nothing to undo (release 6.8's pair serves throughout; the new converter speaks the converter's protocol - release 6.8's
  worker takes any CPT Studio converter that runs: install.py converter_problem with no revision).
- After cms-facts, before app: the two sources and their rows stay, and nothing else has changed. Release 6.8 reads them for a round dated
  2027-01-01 to 2027-03-31 alone, whose checker is then told their units and modifiers beside the instructions of 2026; a document dated 2026 is
  told nothing of them. A new declaration's Baseline then holds them, its table before app empty (a continuation).
- From app on: `act_r69.sh switch-back` to release 6.8's kept pair, its web on 127.0.0.1:9150 (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`); quillmd-cpt back to STAGE_9150. Before it the lead
  asks the members to stay off - all ten practices have Dictation -, takes the read of switchback_read_r69.sh and records the decision on it.
  act_r69.sh refuses it where the decision does not name the newest read, where that read is more than 900 s old or failed halfway, and where it
  found a practice's file key (limit 2). Nothing of the database is undone (no migration; the two sources of 2027 stay: limit 6). Release
  6.8's pair is given the key of the stored files, as it has it now. Its limits, the ones a person would meet told to the owner before the
  commit:
  1. release 6.8's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's earlier pair neither
     Dictation mode: no speech engine, no note writer) - Dictation Studio shows, and nothing is transcribed, written, checked or corrected until
     a forward install: whatever asks for it ends as not available, with nothing sent; it codes 8 documents at once and runs its worker under
     2560m, as before;
  2. WHAT REFUSES IT. (a) An unknown coding run touched since app, until the owner reconciles it on admin.quillmd.com; an unknown read of the
     specialty check or of the quote check does not. (b) A key of the stored files whose file no longer stands as it was made (a regular file,
     10150:10150 0400), because release 6.8's pair is given it, and in act_r69.sh a practice with a file key, of which there is none while the
     sealing is off. A practice under a legal hold refuses it no more, because release 6.8 reads the holds; nor does a batch waiting for its
     date, because release 6.8 runs the date stage;
  3. NO MODEL MOVES BACK, because none moved. The switch-back gives release 6.8's web and worker the line "Coding models before" above, release
     6.8's own nine read from its own installer in git - refused before anything starts if they cannot be read -, and its receipt records them
     (`coding_models`). So it is no way back from claude-opus-5-6, which both releases ask for the same sends;
  4. every document queued for coding, or still in its specialty check, stops: the switch-back's close ends its round, and it goes on only
     by a person's Resume, or by Retry where a reading of it had failed. One whose coding reads have begun is finished first - the
     switch-back waits for the worker, up to 60 minutes - and keeps its codes; on a scan its quotes are then not read again, so the ready
     codes that rest on them wait for a person. A document of a bulk upload still waiting for its date of service is not stopped: release
     6.8's worker reads the date and codes it by itself. What a resumed round has paid for is kept, except as limit 6 says: the specialty
     check's reads, a second reading of its quotes, and a first reading, whose second goes to the model that made the first (R49-4);
  5. NOTHING OF DICTATION READS OTHERWISE. No file of it moves: a dictation and a visit made by release 6.9 open under release 6.8, a Discard
     is taken there at any moment, passkeys are asked for there, and an addendum, the letterhead, the browsers and a note coded again with
     its addendum are the same there. A step whose send is out is finished by release 6.9's worker before it stops, of a visit all the parts
     of its recording, up to 60 minutes; one still in line is ended by release 6.8's with nothing sent: a dictation or a visit in line for
     its words fails with its recording kept, and what was not done can be asked for again after a forward install. One whose check was in
     line stands in review marked "Not checked against your words", and Sign stays off until its doctor presses "I compared it myself" (a
     visit's page says "the conversation" for "your words"). So the switch-back is made, where it can wait, while nobody is recording;
  6. A DOCUMENT OF 2027 IS CODED THERE BY THE CODES OF 2026 AGAIN. Release 6.8 has no sheet, and what it tells the agents says 2026. The two
     sources stay in the database, so the checker of a round made there for a date up to 2027-03-31 is told their units and modifiers all
     the same. NOTHING MARKS WHAT IT CODES SO, of 2027 or with no date known: after the forward install those rounds are looked for, by the
     stored request of their first reading, whose `system` is one text there and two here, and their practice has them coded anew by
     entering the day once more under "Correct the date of service"; Retry does not take them. Only where that same day already stands as a
     correction is it refused: then another day goes first and the right one after it. A ROUND WHOSE FIRST READING WAS TOLD THE SHEET, AND
     THAT IS NOT FINISHED, DOES NOT GO ON THERE: release 6.8 does not know that reading's words, so a Resume ends it as "Coding did not
     finish. Try again." with nothing sent, its second reading paid for or not, and Retry codes the document anew by the codes of 2026, both
     readings paid for again. NOTHING ELSE STORED OF CODING READS OTHERWISE: every code, quote, reading, box, note of the coder's, page
     check, report and decision is release 6.8's to read as it is here, whatever the document's year; no anesthesia practice closed. Its
     pages are the same files, and an open page goes on: one client build. switchback_read_r69.sh lists the runs and rounds of limits 2 and
     4, the documents dated in 2027, the rounds whose first reading was told the sheet and that can still go on, the dictations of limit 5
     and the rows that stand in for discarded ones, by id before the decision; it counts the documents with no date, the passkeys and the
     signatures that name one.
- The no-swap limit stays through a switch-back: this release's installer makes it, as release 6.8's own does, so release 6.8's web and worker
  are started with the one byte too, and the database keeps its number. The switch-back itself reads no number and no cgroup of the database, so
  a reset of that limit does not hold it up: the limit is restored afterwards.
- An app that did not end exit 0, or whose log has no exit line: its receipt first, then ops/INSTALL.md's Recovery notes for the state it names
  - a new pair that already serves is kept and app run again; that second app replaces release 6.9's own pair and moves the web 9151 -> 9150
  (STAGE_9150), so the post-check's ingress line and app's two lines about the pair and the ports are UNEXPECTED for that reason alone and are
  judged by hand beside the first app's receipt, the live check's rows are read by hand, one for one, and a switch-back then puts release 6.8 on
  9151; rollback-app, by hand through the door, only for the layouts named there, the database judged row by row first (RUNBOOK-r69.md item 12).

## Known limits

This release's own first.

- **What the agents know of 2027 is a sheet of changes, not the AMA's book.** It is written in our own words from public sources - CMS's rules
  and files of 2027, the notices of medical societies and of payers - as they stood in the last days of 2026, and other readers held it to them.
  A change that it leaves out, or that comes during the year, is not known to the coder, who codes as in 2026 there; and an agent can overlook
  or misread a line, as it can anything. Of the supplies, braces and products that changed during 2026 it names only some, and says so: for
  a code of these kinds that the coder is not sure of the office is asked. New codes of Category III and of HCPCS are due on April 1, July 1
  and October 1, 2027: they reach the coder only with a release that is made for them (ops/INSTALL.md).
- **The codes that began in the second half of 2026 are told for no document dated in that time.** What is asked of a document dated 2026 does
  not move, so a code that began from July to December 2026 may be unknown to the coder, as it is today. Until a small release of its own brings
  them, a person double-checks such codes on documents dated July to December 2026; the owner has been told of this gap. A document of that time
  that is sent with no date is told the sheet of 2027, which names many of them.
- **No code decides by the sheet.** No procedure code is refused, replaced or held because it ended with 2026. What stands between a wrong code
  and a claim is the checker, the notes beside a code and the person who reviews it, as for 2026. Were the sheet's file in the image not the
  pinned one, every document of 2027 or without a date would end with "Coding did not finish. Try again.", and Retry would not help until it is
  put right; the pre-app read compares the file first.
- **The date of service decides which year's words are given**, as it is known when a round of the document begins: the date typed at the
  upload, the one that the agents read in a bulk upload, the one of a dictated note, or the one that a person corrected. **Where none is known
  the sheet is given too**, and the agents read the date in the document itself: so a document of 2026 sent with no date is asked otherwise than
  before, and its codes may come out otherwise; 14 made-up ones of July to December 2026 were tried so, by agents outside the app, and all 14
  were coded right. A date typed or read wrongly gives the wrong year's words. A stay that begins in 2026 and ends in 2027 has one date: typed
  as a day of 2026, nothing of 2027 is told, also for what was done in January, until the date is corrected. So a document that holds services
  of both years is entered with its 2027 date (the ruling, CY-8): the agents are then told the sheet, and to code each service by the codes of
  its own day. Sent with no date it is told the sheet too, but none of CMS's units and modifiers.
- **CMS's units and modifiers of 2027 reach to 2027-03-31.** A document dated later is told none of them until CMS's files of the next quarter
  are pinned and imported (an anesthesia one of a Medicare claim is still told CMS's base units, which reach to 2027-12-31); one with no date is
  told none at all, as before. The sheet goes on. **CMS puts a revised file in a file's place, at times after the quarter has begun**, and the
  application takes no second file for the same dates. What is imported is each file as it was fetched on 2026-12-27, held to CMS's own links
  once more shortly before the merge (CMS_LINKS_RESULT); a correction that CMS makes later comes only with a release that is made for it.
- **A document of 2027 asks for more at its first reading.** Eight of them begun at once, the most that are coded at one time, ask for about
  240,000 input tokens in their first minute, reckoned. The provider's page on its limits, read on 2026-12-27, gives 2,000,000 a minute for
  claude-opus-5-6 in the tier that this account's own reading of 2026-12-18 matches; it also names a limit on a sharp rise of use and does not
  say how large that is. The coder's or the checker's reading, refused for either, ends its round with "The coding service is busy. Try again in
  a few minutes.": nothing is charged for it, it is not sent again by itself, and a person's Retry codes the document anew from the first
  reading on.
- **What was tried of documents of 2027 stands in PAID_CHECKS_RESULT**: made-up documents, coded by agents outside the app that were given the
  request alone. Their answer keys rest on the same public sources as the sheet, so what only the AMA's book says would be missing in both. No
  document of a real doctor was tried, and a paid send only where that line names one.
- **Everything else that is known stands as release 6.8's declaration tells it**
  (docs/foundation/mutations/20261227-cpt-studio-release-6-8-install.md, Known limits), of Dictation, of a recorded visit, of the pages, of
  passkeys and holds and of the limits of the containers: nothing of it moves here, and none of it is cured. What an install meets of it, and
  what bears on coding, comes here again.
- **An install, and any stop of the worker, waits for the visit whose recording is being written down**, up to 60 minutes.
- **The key of the stored files is held, not used.** What stands for the sealing is the tests. Until the owner has taken their safe copy the key
  is on this server alone. **`verify` judges no key of the stored files.** A pair without it passes there; app's receipt and the post-check are
  what judges it.
- **No copy of the database is made before or by this act, and none is made on a schedule.** Should there ever be a backup, it knows only the
  holds of its own day, so after a restore they are set again before anything serves (ops/INSTALL.md, "Restoring the database").
- **Dictation is for made-up patients alone**, until the five items of dictation/owed.py are done and the contracts with the two vendors are
  signed; a visit until its own list there, ten items now, is done as well.
- **A document in line at the switch goes on under this release.** pre_app_r69.sh requires no job queued or running, so this is a document sent
  in the minutes between its reading and the switch, against the stay-off. What it has paid for is kept: one whose first reading release 6.8
  made is coded to its end in release 6.8's words, whatever its date, and one that nobody had begun to read is coded in this release's. **So
  does a dictation begun in those minutes**: its form, its steps and its states are the same in both releases, and its open page goes on; a step
  that was under way when the old worker stopped is finished by that worker first.
- **The live key's access to the two models** is read once more before app: were the account refused claude-opus-5-6 or out of credit, coding
  would stop everywhere, and a switch-back would not help, because release 6.8 asks the same model. **Whether the provider takes a request of
  2027** is shown there too, by the count of a whole one; what a model answers to it is not. No script of the package makes the counts or would
  say they were not made.
- **Release 6.0's limits on how documents are coded still stand**; they are in its own declaration
  (docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md). Among them: every paid test was made on made-up documents, one run
  each, and no real doctor's document was tried; the bulk upload's date reads and the document search stay on claude-fable-5-2, because nobody
  has tested them on claude-opus-5-6; a damaged PDF can read otherwise than in release 5.1.
- **The switch-back** is read in both releases' code and rehearsed on a test copy. It was never made on the live host with this pair.

## What is not claimed

- That Dictation may be used for a real patient.
- That a stored file is encrypted: none is, and this act encrypts none.
- That a Discard calls back what was already sent.
- That the agents hear, write or check every kind of the 510 well, or that a visit's note holds all that matters of the talk (Known limits).
- That CPT Studio's libraries have no fault: the dependency audit names none it knows of on the day of SUITE_RESULT's run, but the one set aside
  by name (Pillow's ImageMath, CVE-2026-137940: nothing here imports it, and no release fixes it yet).
- That every change of 2027 stands on the sheet, or that a document of 2027 is coded right because its coder read it (Known limits).
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so.
- That the live check exercises a dictation, a Discard, a coding round or an uploaded PDF, or that any check of this act does.

## Stop conditions

Release 6.8's, and cms-facts' own beside them: an answer of it other than nine files already loaded and two loaded is read and decided
before anything else, and once its rows are written a new declaration's Baseline holds them (its table before app empty). Any PRE-APP STOP
but a WAIT, a read that failed or a SWAP RESET ends the act under this declaration (After a PRE-APP STOP) - among them a row that cms-facts
moved otherwise than declared; a migration pending; a dictation under way, there or at act_r69.sh's own look right before app, a send of one
without an outcome, the image's library or one of its four agents other than declared, its pypdf or sqlparse at another version, and the
database's two numbers other than 536870912 and 536870913; a coding model missing, extra or other than the declared line stops the act at
its first preflight when the revision's installer holds it, and is an UNEXPECTED line of the post-check when app's receipt or either
container does; the free token counts of claude-opus-5-6 and claude-haiku-5-5 with the installed key, either one refused, or not made, stops
the act before app, and so does the one of a request of 2027; an UNEXPECTED line or any exit but 0 in the post-check or the live check keeps
the QUIET-HOLD and the stay-off until judged (a systemd unit without MemorySwapMax=1 is such a line, and by itself no reason to switch
back); a 5xx of the new web in its first hour but /health/ is STOP AND JUDGE; an objection of the owner's to a told item stops the act
before the next phase up to app (after app, the lead decides the switch-back before the live check); MAIN_DIFF 1 stops before the commit or
the merge; a baseline reading that baseline_r69.sh judges SWAP RESET (its exit 5) is restored under its own ruled act before any number of
it is used.

## The window

STAY_OFF_FROM Sunday 27 December 2026, 11:00 UTC = Sunday 27 December 2026, 03:00 Pacific (PST), until the owner is told the install finished; WINDOW Sunday 27 December 2026, 11:00 to Sunday 27 December 2026, 13:00 UTC = Sunday 27 December 2026, 03:00 to Sunday 27 December 2026, 05:00 Pacific (PST) (the phases about 3 minutes on the test copy, about 13 on live by release
6.8's act and one more for cms-facts; the site kept online), placed away from MAINTENANCE_TIMES last_maintenance_daily 2026-12-26T19:19:58Z and last_maintenance_weekly 2026-12-23T19:06:11Z (baseline_r69.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r69-act-20261227/lead/before-told/baseline-r69-before-told-20261227T095818Z.exit -, its stderr empty, read_at 2026-12-27T09:58:18Z - 8 min 0 s BEFORE the told message (10:06:18Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r69-act-20261227/lead/before-told/baseline-r69-before-told-20261227T095818Z.txt, lines 334 and 335, sha256 fdb904927840ac15, its swap limit held): a daily at the same time of day (19:19:58Z) falls outside the WINDOW (2026-12-27T11:00Z to 13:00Z); the weekly ran Wednesday 23 December 2026 19:06Z and falls next on Wednesday 30 December 2026 19:06Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at
2026-12-27T10:06:18Z (line 167553 of the session's transcript, the last message of its turn, 3969 characters, sha256 681e8a988617b3be961fa54940a19d62ce8052caba53507125a653d2a751d04d, its text kept at /home/claude/cpt-r69-act-20261227/lead/told/told-1.md); no changing phase up to app starts after the window's end.
