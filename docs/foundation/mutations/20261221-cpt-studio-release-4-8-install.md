# Prospective declaration: CPT Studio release 4.8 (09dee0ef3f3b to 2bd81d4e443f), the anesthesia category and the model words - blue/green over release 4.7 with the site kept online: no migration, no new package, the cms-facts phase importing the ninth pinned CMS facts file (CMS's anesthesia base units) before app, ONE provisioning after verify (the anesthesia practice), no nginx change, billing off, Dictation as release 4.7 left it

<!-- DRAFT. It becomes docs/foundation/mutations/20261221-cpt-studio-release-4-8-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). The lead commits it - never the package's preparation. Every upper-case name in
double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read); act_r48.sh refuses the committed
declaration while one is left. The binding lines below - the revision, the pair this act replaces, the act checkout in
parentheses, the package as run, the feature, coding-figure, worker-memory, billing and payment lines (no approval line:
billing is off), the three Dictation lines (and NO access line: release 4.8 runs no access act), the stages, the Baseline
block, the database container's line below it, the table of deltas before app (cms-facts: the ninth source's three rows)
and the table of deltas against the reading app ran on (the anesthesia provisioning's seventeen rows) - are read by
act_r48.sh, pre_app_r48.sh, baseline_diff_r48.sh, post_check_r48.sh and live_check_r48.py in exactly these forms. Written
from release 4.7's committed declaration (docs/foundation/mutations/20261220-cpt-studio-release-4-7-install.md), release
4.6's (its provisioning: 20261219-cpt-studio-release-4-6-install.md) and release 4.1's (its cms-facts table:
20261205-cpt-studio-release-4-1-install.md); the draft's own consistency is held by tests/t_decl_r48.py and
tests/t_docs_r48.py. The package was derived at the provisional candidate M0 = 5ac78f956a8b (the anesthesia branch with
main 09dee0ef merged in and three follow-ups, D1183); repoint_r48.py moves it to the anesthesia PR's merge commit on main
- made after the model-words PR merged and main was merged into the anesthesia branch again (the lead's D1186) - from
which the revision's two placeholders are filled (PLACEHOLDERS.md). -->

Authority: the owner's D960 (anesthesia: "and also what about the anstesia? ... just make sure everythign works well on
good accuracy at the relaese time"), the anesthesia rulings recorded before any code
(docs/foundation/rulings/2026-12-17-cpt-studio-anesthesia.md: R1 the second named exception, R2 an anesthesia practice
stands alone, R3 the settlements, and their clarifications), the owner's D1148 (the model words: "ok i jsut dont want
customer or ppl knmwo whatagent we are use"), the lead's D1168, D1171, D1178 and D1183 (the model-words item built,
refuted, repaired, its suite), D1152, D1173-D1176 and D1180 (anesthesia S6-S8: its surfaces, its paid pairs, its one
refutation and its one repair), D1183 (main 09dee0ef merged into both branches), D1186 (the owner's standing permission;
release 4.8 = both items in ONE act, one stay-off window), D1179-D1185 (release 4.7 installed and live) and D458 (no
questions: decide, do, record; money, keys and deletion of data stay the owner's). Standing authority (AGENTS.md: build,
prove, ship, record); the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 4.7's installed revision to the revision)

`09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5..2bd81d4e443fe11c94ce268a8e86b14b10db56f1`: 95 files changed, 31362 insertions(+), 552 deletions(-) - 91 under cpt-studio/ (91 files changed, 29864 insertions(+), 552 deletions(-)) and 4 under docs/ (git diff --shortstat with the credential classes excluded, none of the range's 95 paths a credential-class name, read by name with --no-renames; the exclusion positive-controlled: one exclusion more, of **/*.md, reads 87 files - read at this fill); first-parent merges #1591 (2bd81d4e4, feat/cpt-anesthesia-20261217, the anesthesia category with the model words merged in: 89 files changed, 28931 insertions(+), 495 deletions(-), 87 under cpt-studio/ and the anesthesia rulings with their RULINGS.md rows), #1590 (78d6f6b09, feat/cpt-model-words-r1-20261220, the model words: 17 files changed, 1203 insertions(+), 59 deletions(-), all under cpt-studio/), #1589 (d847cda10, docs/cpt-r47-act-report-20261220: 1 file changed, 374 insertions(+)) and #1588 (26a016b00, docs/cpt-r47-declaration-20261220: 1 file changed, 856 insertions(+)) - #1589 and #1588 outside cpt-studio/, the door and the co-tenant check; release_r48.json re-derived at the revision by repoint_r48.py --final (REPOINT-RECORD-20261221T071019Z.md, 13 checks ok; release_r48.json sha256 3054cbe4bc424818; DELTAS-r48.md's candidate block rewritten from evidence/ there): no migration pending (studio 0032_codinground_page_facts, dictation 0007_choose_mode; no path under either migrations folder moved); requirements.txt, requirements.in and requirements-dev.* unchanged; the Dockerfile and deploy/ byte for byte release 4.7's; the door and the co-tenant check unchanged; the installer moving by the anesthesia category alone (+168/-37: SPECIALTY_NAMES, CMS_FACTS_FILES - the eight unchanged, the ninth 2022-anesthesia-base-units-cpt-code.zip, 17156 bytes, sha256 3fbb43ab... - and ruling R1's switch-back close, CLOSE_STAGES, UNRUNNABLE_STAGES, StageKinds, stage_kinds_of and close_undone_stages, with its words anesthesia_said, kept_serving, not_put_back, undo_switch_back, parse_args and phase_cms_facts); its seven feature settings, 8 documents at once, 25 US dollars and the worker's 2560m cap release 4.7's; no route, job kind, run purpose, audit kind, state, template, hold reason, suffix or media type added, no model or table; the worker's stage kinds code, date unchanged; the client build customer-2026-12-18 -> customer-2026-12-19; app.js and dictation.js the static files moved (STATIC_HASHES); the model words' ten files in the revision (release_r48.json model_words) - written from DELTAS-r48.md and `git diff --shortstat 09dee0ef3f3b... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 4.7 named (DIFF_MERGES: release 4.7's act report, #1589 - outside
cpt-studio/, the door and the co-tenant check -, the model-words PR and the anesthesia PR: ONE declaration for both);
the deploy diff none (deploy/ and the Dockerfile unchanged since release 4.7); NO migration (studio stays at
0032_codinground_page_facts, dictation at 0007_choose_mode: release_r48.json migrations.pending []); requirements.txt,
requirements.in and requirements-dev.* unchanged; the installer release 4.7's but for the anesthesia category - its name
(SPECIALTY_NAMES), its ninth CMS facts file (CMS_FACTS_FILES: the eight unchanged, the ninth CMS's anesthesia base units)
and ruling R1's switch-back close with the words that name what it did - its feature settings (seven), its documents at
once (8) and its worker's memory cap (2560m) release 4.7's; the client build moved (`customer-2026-12-18` ->
`customer-2026-12-19`: a page of release 4.7 left open is told to reload); app.js and dictation.js moved, styles.css,
bulk.js, bulk.css and dictation.css not; no route, job kind, run purpose, audit kind, state, template or hold reason added;
the worker's stage kinds unchanged (`code, date`); the coder's requests changed for an anesthesia round alone (ruling R1:
marked `anesthesia@1`, sent the anesthesia reader and checker texts and, on a Medicare claim, CMS's base units for its
listed codes) - every other round's requests release 4.7's (the six live categories' request pins unmoved: D1183); the
model words: every field the coding review or the note writer writes passes the vendor-name filter (modifiers, a non-ICD
diagnosis 'code' and its official-list note, pointers, decision codes, the bulk upload's date quotes, the writer's words
on Dictation's cards), and the practice export's audit trail leaves out the vendor and model ids CPT Studio recorded
(the speech model's 'engine', the earlier participants' 'provider', 'located_by', 'stage') and filters every send's
usage block (display and export only: no request moved, D1171, D1183).

Revision to install: `2bd81d4e443fe11c94ce268a8e86b14b10db56f1`, the merge commit on main of the anesthesia branch (feat/cpt-anesthesia-20261217,
at the final head a9e443e81c040c98c2b50e89f0b0c80ddb83144e, after main - the model-words PR merged - was merged into it again: the anesthesia
category and the model words - its tree the final head's on the install paths: REPOINT-r48.md). Release 4.7's installed
revision, the pair this act replaces: `09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5` (installed 2026-12-20, D1179-D1185:
image cpt-studio:09dee0ef3f3b =
sha256:fb8d3a07e2676e16c6f255256f9b65fda621e650729d9ffeb6182ad90340c3c2, its web on 127.0.0.1:9150 behind STAGE_9150
since its own app's blue/green switch, 9151 -> 9150 at 15:15:45Z, D1184; read before app by pre_app_r48.sh: the running
web's and worker's revision labels, the web on 127.0.0.1:9150; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r48-act-20261221), every phase through /home/claude/cpt-r48-act-20261220/release/act_r48.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261221-cpt-studio-release-4-8-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision 2bd81d4e443fe11c94ce268a8e86b14b10db56f1 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r48.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r48.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r48.sh its
own four, a difference a bound stop): act_r48.sh 5a00b2d6d2e28969, pre_app_r48.sh 152ef03e99eb171a, post_check_r48.sh
83e268c807044c1e, baseline_r48.sh 61acadb35773a7d1, baseline_compare_r48.py a47dc157c5d2aa88,
baseline_diff_r48.sh 144ce28dea92db52, live_check_r48.py 68201ab36606af08, access_report_r48.sh 173b5a6f57a8d6b6,
and the reads made around the act, held_check_r48.sh 68a2d49078073d4d, main_diff_r48.sh 2e2c1f9562bafb6b and
switchback_read_r48.sh 32efdb82238a7bba; release 4.7's baseline_r47.sh b32709a6140a9f1e, unchanged, run by
baseline_r48.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r48.sh and post_check_r48.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The
agent's flat file the live check reads is made by release 4.4's own script, run by its path and unchanged (RUNBOOK-r48.md
item 6): it stands in no binding paragraph of release 4.8 and is never hashed by this package. The cms-facts folder the
act names (CMS_FACTS_DIR, /home/claude/cpt-r48-act-20261220/release/cms-facts) is held to the revision's pins by the
installer itself before anything is copied (install.py cms_facts_files) and by cms_facts_dir_r48.py when it is made
(RUNBOOK-r48.md item 6a).

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The revision's installer's seven literals - release 4.7's, unchanged: release_r48.json seven_settings; AUTO_ANSWER off,
so no D-F-45 line; neither check's effort given, each the coder's. FEATURE_SPECIALTIES all takes the anesthesia category
in, as it takes every category added later; an anesthesia workspace's answer step is off whatever AUTO_ANSWER says,
R3-CLIN-2. The anesthesia mode follows CPT_STUDIO_ICD10 and CPT_STUDIO_FEATURE_SPECIALTIES (checker and all, the
installer's constants: studio.jobs marks an anesthesia workspace's round anesthesia@1 only with an ICD-10 mode on);
nothing else switches it, and nothing switches the model words.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 4.7's, unmoved: release 4.7's act gave its pair the installer's own INSTALLED_FIGURES, 8 documents at once, and
the settings' 25 US dollars a document (D1184), and the revision's installer gives every container it starts the same -
the web, the worker, each one-shot, and a switch-back's earlier pair alike. Read from release_r48.json coding_figures -
each revision's own coding_figures run on its own settings - and held: pre_app_r48.sh to the running web's and worker's
environment before app, post_check_r48.sh to app's receipt's coding.figures and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354560`.
Worker memory at install: `memory=2684354560 memory_swap=2684354560`.
(Release 4.7's, unmoved: release 4.6's repair round 2 raised the worker container's memory cap to 2560m with its swap
equal (the lead's D1097), release 4.7's act started its worker so (D1184), and the revision's installer keeps
WORKER_LIMITS ('2560m', 256, '1g') - derive_release_r48.py refuses any move of it, at M0 and at the repoint's --final.
Held: pre_app_r48.sh the running worker to the line before app, post_check_r48.sh the worker app starts to the line at
install, decl_precheck_r48.sh both lines to release_r48.json.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by releases 4.3 to 4.7, unchanged here: app's line names both modes live again, so the
restarted pair keeps Dictation as it is. No "Dictation access at install:" line - release 4.2's act switched the five
practices on, D768, and release 4.8 runs no access act; act_r48.sh and post_check_r48.sh refuse such a line. The
workspaces with no Dictation switch row - every workspace whose r46_access row reads none in the Baseline (four at
release 4.7's act: a bariatrics-weight-loss, an orthopedic-surgery, a gastroenterology and the eyes practice's
workspace) and now the anesthesia practice's, made by this act - stay off: the owner's to ask for, unchanged here.)

The stages: STAGE_9151
`994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` and STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 4.7's, 5939fd71656a... and 994705fe8e61..., deploy/ unchanged since
release 4.7; quillmd-cpt holds STAGE_9150 before app, written by release 4.7's own app at its S3, 2026-12-20 15:15:45Z,
D1184; app's S3 writes STAGE_9151).

## The phases, in order (act_r48.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 4.7's on 9150).
2. `image` - the revision's image `cpt-studio:2bd81d4e443f`, built as the installer builds it, on baseline_diff_r48.sh's
   BASELINE PASS at most 900 s old. Its requirements are release 4.7's, so its requirements (pip) layer is a cache hit
   only if release 4.7's act-built layer survived (COPY's key is the file's bytes and mode), else it is built again from
   the same pins - pip install against PyPI, WITH the network. About 16 (cached) s for that layer: the
   rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said which).
3. `converter` - the revision's converter (sealed, no network), replacing release 4.7's.
4. `cms-facts` - release 4.1's phase, back for the ninth pinned CMS facts file (`--cms-facts-dir
   /home/claude/cpt-r48-act-20261220/release/cms-facts`): the nine files of the revision's CMS_FACTS_FILES, each held to
   its pins and its download receipt before anything is copied, then each copied into the files volume and imported in
   the revision's one-shot, one transaction a file - the eight release 4.1 imported answered "already loaded" (nothing
   changed), the ninth, CMS's anesthesia base units, loaded: the table of deltas before app below, exactly. It writes live
   rows with no rollback, so it runs on a BASELINE PASS at most 900 s old (but a second run after a failure that may have
   moved a row: act_r48.sh reads every failed cms-facts receipt under this declaration, release 4.1's rule - the ninth
   file, the one source the Baseline does not hold, imported before its stop, or a stop at its import, may have moved a
   row; a stop anywhere else moved none, each file before it answered "already loaded", so the second run needs a
   BASELINE PASS at most 900 s old again: release 4.8's package review, F1).
5. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
6. (pre_app_r48.sh, not a phase - PRE-APP PASS: NO migration pending; the rows cms-facts moved exactly as the table before
   app names them; nothing of the anesthesia category before app; the serving pair's coding figures and its worker's
   memory cap the lines before) then `app` - `--coding-mode live --authorization-ref
   docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live --speech-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (applies nothing), the blue/green
   switch 9150 -> 9151, the new pair given the installer's seven feature settings (release 4.7's), 8 documents at once and
   its worker the 2560m cap, the stored states recomputed (none expected to change).
7. `verify` - read-only, holding app's availability gate.
8. `provision-anesthesia` (`BY=<the person who runs it>`: two words or more, each capitalised) - the anesthesia
   category's practice (the owner's D960; ruling R2: a practice of its own): the installer's provision phase with
   `--specialty anesthesia --owner-username owner-anesthesia --agent-username review-agent-anesthesia --by <BY>`, after
   app and the newest verify newer than it ended exit 0, never after a switch-back, under the declaration app ran under,
   once, only while /health/ answers ok with the revision's release digest, and - any run, the first or a second - only
   while neither anesthesia account exists: act_r48.sh reads one read-only count of their studio_user rows in the
   database container first (0 goes on; 1 or 2 is refused with exit 8, the receipts and the database read and decided by
   hand; a count that cannot be read with 9), because the revision's provision command keeps an account that exists and
   writes an account.provisioned row recording nothing (release 4.6's package's repair R4). The owner's first password is
   root-only (/etc/cpt-studio/initial-credentials-anesthesia.json, the installer's own file), to be changed at the first
   sign-in within 72 hours; the agent's is this user's 0600 file (/home/claude/.cpt-studio/agent-credentials-anesthesia.json);
   neither is ever opened by the act or the package.
No secrets, cert, https-vhost, access act, icd10cm-tables, passages, license-note or billing-grant phase; no
provisioning but the anesthesia category's.

## What the owner and members see after the install

In CPT Studio:
- a new practice, Anesthesia (the owner's D960), its owner owner-anesthesia (a person: the first password root-only on
  the host, to be changed at the first sign-in within 72 hours - the owner reads it in his own SSH terminal, never in the
  lead's chat) and its review agent review-agent-anesthesia; an anesthesia record uploaded there is coded from the
  anesthesia record (ruling R1): each line's anesthesia details - who gave it, the kind of line, its time segments and
  minutes (never time units: R3 (a), (b)), physical status, the anesthetic, the procedure it was chosen from - shown with
  the line, the second check's details where they differ, and CMS's base units on a Medicare claim (R3 (d)); the first
  round always asks who performed, directed or supervised, how many cases at once and whether every condition of medical
  direction was met (R3 (e)), so an anesthesia document takes two coding rounds; holds never change a line;
- an anesthesia practice stands alone (R2): the console offers no other specialty to it and offers anesthesia to no
  other practice;
- every practice: CPT Studio filters AI vendor and model names out of what it writes (the model words, D1148; their
  recorded limits stand: What is not claimed) - every field the coding review or the note writer writes passes the
  vendor-name filter, and the practice export's audit trail leaves out the vendor and model ids CPT Studio recorded and
  filters every send's usage block; a diagnosis line's hint follows its status (D1171);
- every open page told to reload once (the client build moves: release 4.7's page meets the 409 and reloads into release
  4.8's page).
The six live categories' coding is unchanged (their request pins unmoved). Dictation Studio is unchanged but its cards'
words.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new (GET and HEAD, the GI
  agent's own sign-in and sign-out).
- After install, on the owner's funded Anthropic account (D1062-D1069), billing off: an anesthesia document takes two
  coding rounds (R3 (e)); its checker is told CMS's base units on a Medicare claim; no other send is added, and each
  anesthesia request carries the anesthesia texts in place of the DX pair (about 40% longer) - an anesthesia document
  cost about $1.86 to $2.57 on the paid test copies (a pair's average a document: D1059, D1131, D1200). The model words
  send nothing. The paid evidence, each claim held to its ledger by kind, is PAID-CHECKS.md's (anesthesia's pairs A to
  G at its earlier heads and the re-test of G and E at the merged head; the model words: none, D1168:
  PAID_CHECKS_RESULT).
- ACT_MINUTES: 3 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  its ACT_MINUTES line: r1's build time, its pip layer built or cached as it says (PIP_LAYER_SECONDS), plus the converter,
  cms-facts, the pre-app reads, app and verify; never the rehearsal's warm rebuild; the provisioning is not rehearsed
  and not in it: Known limits).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 1836 of 1836 passed; summary sha256 5528b343f8f63882` - the whole runner at the revision, nothing beside it: tests/run_tests.sh 2bd81d4e443fe11c94ce268a8e86b14b10db56f1 /opt/meddoc-pro/.worktrees/cpt-anesthesia-20261217, after the repoint's --apply (REPOINT-RECORD-20261221T071019Z.md, 13 checks ok) and derive/sha_list_r48.py (PACKAGE-NOTES.md's 72 files) - its summary /home/claude/cpt-r48-act-20261220/release/scratch/test-work-20261221T071027Z/summary.txt (sha256 5528b343f8f63882fc3cce86623ade1dcdf46d8e2b56c46da404610e1ed53ecb), dated 2026-12-21T07:26:43Z, and its console /home/claude/cpt-r48-act-20261220/lead-1b027919/run_tests-2bd81d4e.log (sha256 6ce07bf4eecc26f4) ending in that line: every test exit 0 and every check passed, the repoint tests' throwaway repository among them (repoint 22 of 22, repoint_apply 17 of 17; sim_act 358, post_check 187, rehearsal 334, docs 71, lists 41); then the mutation batch on the revision, alone (tests/run_mutants.sh 2bd81d4e443fe11c94ce268a8e86b14b10db56f1 /opt/meddoc-pro/.worktrees/cpt-anesthesia-20261217, its folder stamped 20261221T072713Z; the R-* mutants' throwaway repositories among it): controls 24 of 24 passed, mutants 157 of 158 killed by their own check, each restored sha256-equal, every file of the package unchanged by the run (/home/claude/cpt-r48-act-20261220/release/scratch/mutants-20261221T072713Z/summary.txt, sha256 8c8dc4f48668c733; its console /home/claude/cpt-r48-act-20261220/lead-1b027919/run_mutants-2bd81d4e.log, sha256 4483528212e6ff04); the 158th, D-PAIDFILL, NOT APPLIED by the batch (its anchor is the re-test G cell's placeholder, which D1225 filled IN PLACE, so it occurs 0 times: an unapplied mutant proves nothing) and re-aimed by hand at the filled cell (/home/claude/cpt-r48-act-20261220/lead-1b027919/mut_paidfill.py, sha256 77b127c83b640db2: the batch's own method, the same test on a copy): the control 71 of 71, exit 0; "mutation applied: True"; t_docs_r48.py exit 1 with one red check, its own (PAID-CHECKS.md's re-test - G and E on the new copy - fillable IN PLACE); "restored: True" (sha256 77a720f0503b4be8, the package's); KILLED by its own check (its output in the lead's transcript, line 3200, 2026-12-21T08:41:53.432Z; D1230 point 2) - so 158 of 158
- CANDIDATE_TREE: main_diff_r48.sh /opt/meddoc-pro/.worktrees/cpt-anesthesia-20261217 2bd81d4e443fe11c94ce268a8e86b14b10db56f1 2bd81d4e443fe11c94ce268a8e86b14b10db56f1 at 2026-12-21T08:42:05Z: the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r48-act-20261220/release/act/main-diff-r48-20261221T084205Z.console, sha256 938615b8104e8c54; main_diff_r48.sh 2e2c1f9562bafb6b, its sha256 list row; D1230 point 3) - an identity by design: the candidate - act_r48.sh's CANDIDATE, release_r48.json's candidate and derive_r48.py's HEAD - is since repoint_r48.py's move (REPOINT-RECORD-20261221T071019Z.md) the revision itself, whose tree afa60f277726360bfd9b5287ed1c378e89e490c2 is the final head a9e443e81's (git rev-parse at this fill); a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r48.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the final full suite at 5f15d30f83405a6130ce364095875c81d6d1b05a (the anesthesia branch with the model-words head 32f4baa7 merged in, 9855c3c9, and its one test module, D1220-D1221), tree b1175ce9350e27eaa67495a06e58b8a3c3d6f5c2, whose cpt-studio/ outside tests is the revision's byte for byte (git diff --name-only 5f15d30f8340 2bd81d4e443f -- cpt-studio ':!cpt-studio/tests' empty at this fill); the revision differs from it only in F3's ten test files (D1224: the parity oracle re-aimed at main 78d6f6b0, cpt-studio/tests alone - tests/fixtures/main-78d6f6b0/ six files and support/main_78d6f6b0.py renamed by git mv from their main-09dee0ef names, frontend/main_parity.test.cjs, test_cux_client_contract.py and test_live_category_parity.py edited), each re-run by F3's targeted runs (test_live_category_parity and test_cux_client_contract 27 OK, main_parity.test.cjs 4 of 4, app.test.cjs 328 of 328, its three mutants killed and restored sha256-equal: D1224), and in release 4.7's two documents: slot 1, the anesthesia worktree's suite, its changes 0 at its start and its end (with ignored files 0), 2026-12-21T02:21:24Z to 07:06:04Z (/home/claude/cpt-anesthesia-20261216/build/suite-final2/logs/suite.summary, sha256 0baca949a8aef213): 1 Django - 274 of 274 modules exit 0, 8 workers, fresh databases (django.summary, sha256 d5a4ad63cbe477aa); 2 tests.test_web_process alone - Ran 36, OK (webprocess.summary, sha256 225b64ba0c1260db); 3 ops serially as the CI script runs it - Ran 1508, OK (skipped=2); 4 verification - Ran 58, OK; 5 node - app.test.cjs 328 of 328, billing.test.cjs 105 of 105, dictation.test.cjs 258 of 258, bulk.test.cjs 428 of 428, test_walk.cjs with Playwright 180 of 180 and as CI runs it 124 passed of 138 (14 skipped), each exit 0; 6 the twelve browser modules one at a time with Playwright, 03:14:59Z to 07:00:03Z - 12 of 12 OK (BROWSER_GATE); 7 the CI script's own checks, 07:00:04Z to 07:06:03Z - 20 PASS, 0 FAIL (ci-checks.summary, sha256 3ed3dda62ce97c4c: manage.py check, makemigrations --check, identity Ran 30 OK, release-3 Ran 418 OK, release-4 Ran 40 OK, require_ran over 289 logs, the 13 ops modules, verification ran and generate, the walk as CI and with Playwright); pip_audit not run locally (no network) - CI runs it; census clean (no test_cptstudio_anf* database or session left; D1228 point 1); beside it the two earlier final suites (launched D1185, read D1208-D1209): the anesthesia branch at 5ac78f956a8b (slot 2, 2026-12-20T15:51:36Z to 21:05:26Z: Django 272 of 272, web_process 36 OK, ops 1508 OK, verification 57 OK, node - app.test.cjs 326, billing 105, dictation 258 and bulk 428, test_walk.cjs 179 of 179 with Playwright and 123 of 137 as CI - each exit 0, browser 12 of 12, CI checks 20 PASS; /home/claude/cpt-anesthesia-20261216/build/suite-final/logs/suite.summary, sha256 9fae4d6f951f8a7c) and the model words at 45f7723a928d (slot 1, 2026-12-20T15:46:33Z to 20:56:46Z: Django 267 of 267, web_process 36 OK, ops 1505 OK, verification 57 OK, node - app.test.cjs 325, billing 105, dictation 258 and bulk 428, test_walk.cjs 179 of 179 with Playwright and 123 of 137 as CI - each exit 0, CI checks 20 PASS, browser 11 of 12 - test_room_browser failed once on a 15 s waitForSelector under load, re-run alone: Ran 1 test in 520.639 s, OK, D1208-D1209; /home/claude/cpt-model-words-20261220/suite-final/logs/suite.summary, sha256 8ff6158772d90583, rerun-room.log sha256 1cdeaa1997c25274); and CI on the PRs' heads - #1590 at 32f4baa7 3 of 3 (D1221) and #1591 at its final head a9e443e8 3 of 3 (CI 50721779982, secrets-scan 50721779979, cpt-studio 50721780033: D1226, D1228) - and on the merge commit (CI_CITATION)
- BROWSER_GATE: from the final full suite at 5f15d30f8340 (SUITE_RESULT; ops/test_walk.cjs and the twelve browser modules the revision's byte for byte - git diff empty at this fill), the run that made each: ops/test_walk.cjs with Playwright (a short TMPDIR), ended 03:14:23Z, exit 0, `# tests 180 # pass 180 # fail 0 # cancelled 0 # skipped 0 # todo 0` (node-test_walk-playwright.log, sha256 43012723c047e125; as CI runs it, without Playwright, 124 passed of 138 with 14 skipped - CI's runners skip every browser test: node-test_walk-ci.log, sha256 02fba1c396142374); the Chromium modules one at a time with Playwright in the suite's browser phase (browser.summary, sha256 8a30c02eb7d215f3), twelve OK, each exit 0, 03:14:59Z to 07:00:03Z: tests.test_lists (Ran 64), test_session_news (5), test_dictation_walk (3), test_dictation_page_browser (33, 8239.438 s), test_ax_browser, test_bulk_layout_browser, test_d820_browser, test_empty_box_browser, test_hold_browser, test_redraw_browser, test_room_browser (535.890 s: the module that flaked once in the model-words suite, D1208) and test_stall_browser (1 each) - none crashed by a transient, so none was re-run alone for one; every OK line one this run made
- CI_CITATION: read 2026-12-21T11:38:38Z by full SHA (2bd81d4e443fe11c94ce268a8e86b14b10db56f1; gh run view, headSha checked) and by branch main (gh run list --branch main), both views the same three runs, each completed/success on that SHA, nothing in flight on main - the lead's read (/home/claude/cpt-r48-act-20261220/lead/ci-2bd81d4e.txt, sha256 58c8e3441585836c): CI (push) run 50748648220 (2026-12-21T07:08:20Z to 07:30:43Z); cpt-studio (push) run 50748648267 (2026-12-21T07:08:20Z to 11:36:45Z); secrets-scan (push) run 50748648018 (2026-12-21T07:08:20Z to 07:09:02Z); cpt-studio's attempt 1 (2026-12-21T07:08:20Z to 08:56:10Z) failed ONE test of 6,439 - tests.test_bulk_flow.AgreedTests.test_reads_a_and_b_agreeing_settle_the_document_and_start_round_1: its substring check that the year 2026 is absent from an upload's audit rows met a random round UUID ending d6202668, a flake older than release 4.8 (tests/test_bulk_flow.py unchanged since bdb0102e, 2026-12-11; the same test passed at a9e443e8 and in the final suite) - re-run on the same SHA, attempt 2 (2026-12-21T09:52:44Z to 11:36:45Z) success (D1232); PR #1591's runs at its final head a9e443e8 - CI 50721779982, secrets-scan 50721779979 and cpt-studio 50721780033 - all completed/success before it merged (D1226 point 3; both views again at 07:07:25Z, D1228 point 2); merged by bash scripts/merge-pr.sh 1591 at 07:08:14Z (D1228)
- REHEARSAL_RESULT: PASS - `rehearsal_r48.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r48-act-20261220/rehearsal-1; the lead's run; r1 built as cpt-r48-test:2bd81d4e443f from 2bd81d4e443fe11c94ce268a8e86b14b10db56f1, r0 as cpt-r48-test:09dee0ef3f3b from release 4.7) after its selftest (08:42:28Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called) and item 6a's cms-facts folder: from 08:42:33Z, its verdict at 08:49:04Z: REHEARSAL PASS - every GATE line of both logs a PASS, 71 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 13, forward 23 (the cms-facts gate among them), bulk 8, back 15 and again 12 gates passed, 0 failed (no provision step: D1204 (2), the Known limits); the load lines m 15, s 94, b 115 and f 213, every sample 200; forward's cms-facts step on the nine pinned files: 9 of 9 imported or already loaded, REF_ROWS cms-anesthesia-base-units-2022 276 (S4 loaded the same file as 276 rows, D1119: the cross-check) and its licence note md5 40a09bcd128dd18569a0a01e4fc4cffe; PIP_LAYER_SECONDS 2bd81d4e443f: 16 cached; IMAGE_BUILD_TIME 2bd81d4e443f: docker build 4.9 s; ACT_MINUTES 3 (128 s: image 4.9 s, the pip layer's 16 s added, converter 20.8 s, cms-facts 59.6 s, the pre-app reads 4.6 s, app 22.0 s, verify 0.5 s); the teardown from 08:49:31Z (containers and network cpt-r48-rh-* removed; the images cpt-r48-test:* kept, item 8's DRY_IMAGE among them); /home/claude/cpt-r48-act-20261220/rehearsal-1/RESULT.md (sha256 a6c96e5f94a8fa39, written by the lead from its two logs: all 08:42:33Z-08:49:22Z, exit 0), logs/rehearsal.log sha256 36f78c81feb960de and harness/logs/rh.log sha256 f7902f8a3073abd9, each equal at this fill and every figure of RESULT.md held to them
- PAID_CHECKS_RESULT: Anesthesia's pairs, each read by hand: A PASS at b3625ffa ($3.723248, D1059); B PASS at 23da08ee9bd8 (D1113); D PASS at 041cedacb ($4.255216, D1131); C PASS at 77317aa56e ($2.038560, D1174); E and F PASS at 77317aa56e (D1176); G FAIL at 77317aa56e on c13h's labor-epidural time (D1176; C to G $16.824448 in all), repaired by S8 (D1180). The re-test on a new copy pinned at the merged head 5ac78f956a8b PASSES (D1200): G EXACT on both documents (the labor time 465 minutes), E PASS by the pre-registered reading (D1173 (2a) accepting 99100 on c19t); $10.288632 of its $14 cap, the copy taken down. The model words: no paid test (D1168: no coder request moves). The carry to the revision: tests/test_request_identity.py (b334ba6e) and tests/test_specialty_requests.py (aae6e23a) are byte-identical from 5ac78f95 to the final head a9e443e8, every file the coding requests are built from is unchanged against 5ac78f95 (D1221; the merge verifier's requests lens, D1223), and the only commits after the merge change cpt-studio/tests alone or docs alone (D1222, D1224), so the re-test carries to the revision. (anesthesia's paid pairs - A, B and D at its earlier heads, C, E, F and G at
  77317aa56e, the re-test of G and E at 5ac78f95, the merged head; the model words: no paid test, D1168; PAID-CHECKS.md
  holds each claim to its ledger by kind)
- HELD_CHECK_RESULT: held_check_r48.sh 09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5 2bd81d4e443fe11c94ce268a8e86b14b10db56f1, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-anesthesia-20261217; held_check_r48.sh 68a2d49078073d4d, its sha256 list row; its output /home/claude/cpt-r48-act-20261220/release/act/held-check-20261221T095412Z.txt, sha256 eea37ed24ae4a2a9, 61 lines, its stderr empty), its last line `possibly held: 4`: first-parent merges #1591 #1590 #1589 #1588; 31 runtime files (31 under cpt-studio/: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 77 files; 56 declarations and reports naming a runtime file of the range - 14 reports (not held by kind; 0 of them naming a revision that is not an ancestor, a later document's own) and 38 declarations each with every named revision an ancestor of the running revision (release 4.7's own install declaration 4 of 4: an executed act), and 4 READ IT line(s), each judged by name and NOT HELD, for releases 4.3's to 4.7's reasons, which still hold: docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done); docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (a database swap-limit restore); docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md (a database swap-limit restore); docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md (a database swap-limit restore) - this range's installer change touches none of them (git diff 09dee0ef 2bd81d4e -- cpt-studio/ops/install.py, +168/-37: no line naming QUILLMD_VHOST, db_cgroup or swap); no POSSIBLY HELD line
- MAIN_DIFF (reading 1): main_diff_r48.sh /opt/meddoc-pro/.worktrees/cpt-anesthesia-20261217 2bd81d4e443fe11c94ce268a8e86b14b10db56f1 origin/main --fetch at 2026-12-21T11:39:01Z (fetch rc 0; origin/main 2bd81d4e443fe11c94ce268a8e86b14b10db56f1 - main is the revision itself), the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r48-act-20261220/release/act/main-diff-r48-20261221T113901Z.console, sha256 cabd2292c026c4c6)
- OWNER_TOLD: 2026-12-21T08:51:52Z - one told message, one message and the last of its turn (its record's stop_reason end_turn, no assistant record after it before the next user record: read at this fill; RUNBOOK-r48.md item 5), in session 1b027919-0173-4160-89b9-92b71cc42777's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/1b027919-0173-4160-89b9-92b71cc42777.jsonl: the first told message, line 3569, at 2026-12-21T08:51:52.378Z: 2410 characters (2410 bytes as UTF-8), sha256 50703f279fe47a1e5a9f9db25bfd8286c677d731a106538647bbff9fad0467d3; its text kept at /home/claude/cpt-lead-20261221/pending/told-r48/told-1.md (0600), the sent text plus one final newline (2411 bytes, sha256 68d14feb6f5f7ed2199376fc4b4a1fb7eabb9f8416330a8b9404eccd2bf81c0d) - the told message(s) carrying RUNBOOK-r48.md item 5's items between them, each by its words: what installs ("A new practice: Anesthesia", "owner-anesthesia", "review-agent-anesthesia", "72 hours", "stands alone", "filters AI vendor and model names"); when ("When:", "the site stays online"); the stay-off ("until I tell you the install has finished"); one reload ("asked once to reload"); the money, billing off ("nothing new is paid at install", "billing stays off", "$1.86 to $2.57", "The live check sends no AI request"); synthetic-only and no live walk ("synthetic only", "no live walk"); the switch-back and its limits ("switch back to release 4.7", "Dictation Studio shows but sends nothing", "closes for good", "plain rows", "The model words revert"); what he alone can give ("first sign-in", "No key", "no money", "no deletion"); its WINDOW and stay-off read below (about 3 minutes, the rehearsal's ACT_MINUTES)
- OWNER_REPLY: none - no message from the owner after the told message (line 3569, 2026-12-21T08:51:52Z) in the transcript read through line 4889 at this fill (the reader positive-controlled: from line 1 it reads the owner's 2 messages of the session)

## Baseline (read-only, `2026-12-21T11:38:58Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r48.sh are binding)

baseline_r48.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r48.sh, baseline_diff_r48.sh and
post_check_r48.sh hold the declared baseline file to this block byte for byte). Its chain, release 4.7's baseline_r47.sh
(release 4.6's baseline_r46.sh at its pin, and the chain under it), and baseline_r48.sh itself judged the swap limit in
this reading (db_cgroup memory.swap.max 0 and memory.max 536870912, exit 0: release 4.5's act report). Its own rows,
release 4.8's, are the two anesthesia accounts' (r48_password_set and r48_password_change, each 'absent' before the act)
and every other account's password digest (r48_password_others):

    read_at 2026-12-21T11:38:58Z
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
    audit_events 3211
    reports 209
    jobs 844
    jobs_active 0
    users 21
    memberships 19
    workspaces 9
    login_attempts 262
    reference_sources 9
    reference_facts 81516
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
    last_audit member.password_changed 2026-12-20T16:50:00Z 67738
    account amir human t owner t
    account ara human t reviewer t
    account brose human t reviewer t
    account demo-reviewer human t reviewer t
    account kasra human t owner t
    account ops-agent agent t  
    account owner human t owner t
    account owner-bariatrics human t owner t
    account owner-eyes human t owner t
    account owner-neuro human t owner t
    account owner-ortho human t owner t
    account owner-vein human t owner t
    account penayati human t reviewer t
    account platform-operator human t  
    account ramtin human t owner t
    account review-agent agent t reviewer t
    account review-agent-bariatrics agent t reviewer t
    account review-agent-eyes agent t reviewer t
    account review-agent-neuro agent t reviewer t
    account review-agent-ortho agent t reviewer t
    account review-agent-vein agent t reviewer t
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
    categories 6
    category bariatrics-weight-loss fable-coding@1 present
    category gastroenterology gi-profiles@3 present
    category neurosurgery fable-coding@1 present
    category ophthalmology-eyes fable-coding@1 present
    category orthopedic-surgery fable-coding@1 present
    category vascular-surgery-vein fable-coding@1 present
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
    member owner-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) owner t
    member owner-eyes ophthalmology-eyes Ophthalmology_(eyes) owner t
    member owner-neuro neurosurgery Neurosurgery owner t
    member owner-ortho orthopedic-surgery Orthopedic_Surgery owner t
    member owner-vein vascular-surgery-vein Vascular_surgery_(vein) owner t
    member penayati gastroenterology Gastroenterology_Associates_of_Beverly_Hills reviewer t
    member ramtin gastroenterology Gastroenterology owner t
    member review-agent gastroenterology Gastroenterology reviewer t
    member review-agent-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) reviewer t
    member review-agent-eyes ophthalmology-eyes Ophthalmology_(eyes) reviewer t
    member review-agent-neuro neurosurgery Neurosurgery reviewer t
    member review-agent-ortho orthopedic-surgery Orthopedic_Surgery reviewer t
    member review-agent-vein vascular-surgery-vein Vascular_surgery_(vein) reviewer t
    password_hashes_digest 006fc64f452d840b0d0ebfadd4b587c7586c4e174c8993b7fc9e68c4d87d151e
    operator_grant ops-agent ended
    operator_grant platform-operator standing
    audit_event account.provisioned 13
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
    r1_table studio_accessrecord 1230
    r1_table studio_accessrecordrepeat 78
    r1_table studio_securityevent 39585
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 26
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
    table_rows studio_accessrecord 1230
    table_bytes studio_encounter 303104
    table_bytes studio_providerrun 19070976
    table_bytes studio_codinground 2301952
    table_bytes studio_accessrecord 1572864
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-20T19:16:15Z
    last_maintenance_weekly 2026-12-16T19:06:08Z
    web_db_connections 4
    web_db_connection_ages 3191,3130,2400,2247
    table_rows studio_codinganswer 29
    table_rows studio_user 21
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
    r41_password_others 157489f470eaeb7399d1fd38ef8cbe986e341f68e80d659ea3e5cfd94956352b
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
    r42_access bariatrics-weight-loss on
    r42_access bariatrics-weight-loss none
    r42_access gastroenterology on
    r42_access gastroenterology none
    r42_access neurosurgery on
    r42_access ophthalmology-eyes none
    r42_access orthopedic-surgery on
    r42_access orthopedic-surgery none
    r42_access vascular-surgery-vein on
    r42_security_events dictation.sweep 39509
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
    r46_access ff9fa40e-fcc2-40b2-87d0-ee74f24089c5 none
    r46_workspace 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde bariatrics-weight-loss
    r46_workspace 187a392d-29a7-4852-850d-16b61a2eba13 bariatrics-weight-loss
    r46_workspace 22d897fa-f6b7-4ebf-80ec-d33ba181b236 orthopedic-surgery
    r46_workspace 49680997-2a2e-450b-8140-5109105f95bc orthopedic-surgery
    r46_workspace a2ce9b87-5a80-46fa-89f7-8eb30b18e527 gastroenterology
    r46_workspace a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d vascular-surgery-vein
    r46_workspace ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8 gastroenterology
    r46_workspace c19e918c-e640-4a8d-b11a-c27723bc861d neurosurgery
    r46_workspace ff9fa40e-fcc2-40b2-87d0-ee74f24089c5 ophthalmology-eyes
    r46_password_others cb4ae1e07c8976799a873c67c399ac84695ecf1bf52cebfd29483a211b17fb6a
    r46_password_set owner-eyes usable
    r46_password_set review-agent-eyes usable
    r46_password_change owner-eyes f
    r46_password_change review-agent-eyes f
    r48_password_others 006fc64f452d840b0d0ebfadd4b587c7586c4e174c8993b7fc9e68c4d87d151e
    r48_password_set owner-anesthesia absent
    r48_password_set review-agent-anesthesia absent
    r48_password_change owner-anesthesia absent
    r48_password_change review-agent-anesthesia absent
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-18T06:58:43.560974347Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r48.sh holds it before app
and post_check_r48.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:2bd81d4e443f;
  converter replaces release 4.7's converter with the revision's image.
- cms-facts: the rows of the table before app below and no other - one reference source, CMS's anesthesia base units, and
  its rows of code facts; the files volume gains reference/<its sha256>.zip; its receipt in
  /home/claude/cpt-studio-install-20261023 (cms-facts-<stamp>.json: the nine files in their order, each "loaded" or
  "already loaded", CMS_FACTS checker); no audit or security event.
- app: the migrate applies nothing - no row of the database moves (no table, column, content type, permission, index or
  beat row; the stored states recomputed, none changed; no export made); the containers web and worker replaced
  9150 -> 9151, each given release 4.7's seven settings and nothing new in either environment
  (CPT_STUDIO_CONCURRENT_DOCUMENTS 8 and CPT_STUDIO_DOCUMENT_CEILING_USD 25 as before); the worker started with the same
  memory cap and swap (2560m) and every other limit of either container release 4.7's; quillmd-cpt's upstream to 9151
  (STAGE_9151); release 4.7's image kept.
- verify: read-only.
- provision-anesthesia: the database rows of the table against the reading app ran on below and no other; no security
  event; files written: /etc/cpt-studio/initial-credentials-anesthesia.json (the owner's, root-only, by the installer's
  root helper) and /home/claude/.cpt-studio/agent-credentials-anesthesia.json (the agent's, 0600, this user's) - named by
  path and mode only, never opened - its receipt in /home/claude/cpt-studio-install-20261023 (provision-<stamp>.json: its
  accounts created, its two files by path, require_password_change true, reset_passwords false) beside the installer's
  own log of the one-shot (its passwords redacted by the installer), and the act's log,
  act/act-r48-provision-anesthesia.log.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads - written after the
  post-check, so never in its comparison.

**Database deltas before app (cms-facts), against the baseline:**

    reference_sources 9 10
    reference_facts 81516 81792
    reference_source cms-anesthesia-base-units-2022 cms-anesthesia-base-units 2022 276 <missing> 40a09bcd128dd18569a0a01e4fc4cffe

The rows cms-facts moves are these and no other: the ninth source (CMS's anesthesia base units, its key, kind and release
the revision's pins), its row count and its licence note's md5 as the importer writes them - measured on the rehearsal's
cms-facts step against the same nine files (PLACEHOLDERS.md: ROWS_BASE_UNITS, NOTE_MD5_BASE_UNITS) - and the two counts
by one source and by its rows, each count's before the Baseline block's own value. The eight sources release 4.1 imported
stay as the Baseline holds them (each answered "already loaded"). act_r48.sh reads this table against the Baseline block
at every phase, decl_precheck_r48.sh before the commit, and pre_app_r48.sh before app (its BEFORE_APP_DELTAS file, item
10's awk, baseline_compare_r48.py's third argument: each declared row in both directions, any other row a difference).

**Database deltas against the reading app ran on:**

    categories 6 7
    workspaces 9 10
    users 21 23
    table_rows studio_user 21 23
    memberships 19 21
    audit_event account.provisioned 13 15
    category anesthesia fable-coding@1 <missing> present
    workspace anesthesia Anesthesia <missing> present
    member owner-anesthesia anesthesia Anesthesia owner <missing> t
    member review-agent-anesthesia anesthesia Anesthesia reviewer <missing> t
    account owner-anesthesia human t owner <missing> t
    account review-agent-anesthesia agent t reviewer <missing> t
    r42_access anesthesia <missing> none
    r48_password_set owner-anesthesia absent usable
    r48_password_set review-agent-anesthesia absent usable
    r48_password_change owner-anesthesia absent t
    r48_password_change review-agent-anesthesia absent f

These rows are the anesthesia category's provisioning and no other: one category, one workspace, two accounts, two
memberships, one account.provisioned audit event an account (studio/management/commands/provision.py writes audit rows
alone - no security event), the new workspace's switch row by category 'none' (no access act switches it on), and the two
accounts' password rows - the owner's usable and to be changed at the first sign-in, the agent's usable and not flagged
(B4 step 6). Each count's before is the Baseline block's own value and its after that value plus what provision makes (1
category, 1 workspace, 2 users, 2 memberships, 2 events); act_r48.sh reads this table against the Baseline block at every
phase and refuses any other, decl_precheck_r48.sh before the commit, and post_check_r48.sh after the act (its expected
deltas file is this table, item 10's awk). Release 4.8's own code declares no row: it adds no migration.

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r48.py's list, which pre_app_r48.sh,
baseline_diff_r48.sh and post_check_r48.sh all carry - are not compared by number; besides them, post_check_r48.sh alone
sets aside the three digests the anesthesia accounts' random password hashes move by an amount nobody can declare -
password_hashes_digest (every account), release 4.1's r41_password_others (every account but its four) and release 4.6's
r46_password_others (every account but the two eyes accounts) - and judges them by r48_password_others (every account but
the two anesthesia accounts: compared exactly, the eyes accounts among them, so a member's password changed in the window
is a finding) and the two accounts' rows above; and a NEW workspace's switch row and category by its id (release 4.6's
r46_access and r46_workspace rows the reading app ran on holds no row of: the anesthesia workspace's id is made at the
act, so nobody can declare it), held workspace by workspace to the reading app ran on - exactly one workspace more, the
anesthesia category's, its switch row none; every other workspace's two rows compared exactly as well. Two more are
post_check_r48.sh's alone: r4_table studio_billingaccount (judged there: 0 with billing off) and dictation.sweep's count,
which the worker's dictation loop moves by one each 30 s tick, so before app baseline_compare_r48.py takes it as a count
that may only grow (a fall DIFFERS) and after app post_check_r48.sh judges every sweep since the Baseline reading by its
content (its standing counts one set throughout, every other count 0). Release 4.3's r43_bulk_rate - the bulk upload's
rate windows - falls with no member's use when the daily maintenance removes the windows older than a day, so
baseline_compare_r48.py before app and post_check_r48.sh after it take it as a count that may only fall (a rise DIFFERS).
Every other row of the reading is unchanged - the studio migrations (32, 0032_codinground_page_facts last), release
4.2's dictation rows (content types 17, permissions 68, the indexes as read), release 4.3's other five bulk rows, release
4.4's rows, release 4.5's rows, release 4.6's rows (every workspace's Dictation switch row and category, workspace by
workspace; the eyes accounts' password rows) - and the clinical counts - encounters, documents, rounds, runs, answers,
decisions, exports, dictations - identical, and the members and accounts but the anesthesia practice's two, each as the
table above moves them.

## After the install: the live check (ordinary use, not a phase)

After post_check_r48.sh ends `post-check exit 0`: `live_check_r48.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 4.7's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk, read
first as the agent and held to that count - release 4.7's package review, STOP47-1; the review dialog's hidden page
paragraph; release 4.6's plain page words, its upload name rule and the shell's accept list; release 4.7's quote check
words) and release 4.8's: /api/session with the revision's client header (customer-2026-12-19) 200 and release 4.7's
(customer-2026-12-18) 409 client_outdated - a page of release 4.7 left open is told to reload; the shell naming the
revision's hashed app.js (moved) with styles.css, billing.js, bulk.js and bulk.css, and the revision's hashed dictation.js
(moved) and dictation.css read by their URLs - HEAD, signed out: no page the agent may open names them
(app.js e30ab05107cb, styles.css f1352056d7d6, dictation.js 2b4f351fcbc5, dictation.css 44daf502d3e1, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f - release_r48.json static_hashes at the revision, each the md5 (first 12, as the pages name them) of the revision's blob, recomputed by git cat-file at this fill: app.js and dictation.js moved (release 4.7's 0179d4098342 and af0f84bfcdc1), the other four release 4.7's) - each 200 and immutable; the served app.js carrying the anesthesia surfaces' words -
MINUTES_NOT_GIVEN ("Minutes not given") and the base units line's opening ("CMS base units (Medicare): ") - each cut from
the revision's own app.js, never retyped. The live check opens no document and sends nothing new as the GI agent: no
route was added, and the GI agent sends no POST but its own sign-in and sign-out. The anesthesia practice, its accounts
and its rows are the post-check's (the database rows above and the provision receipt): no account the lead can sign in
with belongs to it, its agent's file is never opened by this package, and nothing is uploaded or coded on live. No live
walk is planned: an anesthesia line's details appear only on a coded anesthesia record, so no document a check could
upload proves them without a paid coding round in a practice - its paid end-to-end runs are anesthesia's paid pairs on
their test copies (PAID_CHECKS_RESULT), never a real doctor's visit (AGENTS.md: production verification). The post-check
log it takes is the newest post-check-r48-<stamp>.log in act/ (release 4.6's review, R3: a later-stamped one refuses it
before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r48-act-20261220/release/live_check_r48.py --tree
<act>/cpt-studio --revision 2bd81d4e443fe11c94ce268a8e86b14b10db56f1 --mode live --agent-credentials <the GI agent's flat file> --post-check-log
<the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r48.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 4.7 printed them
(no route added); any 5xx of the new web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones and the two tables' rows; every account's password hash, membership
and workspace but the anesthesia practice's two new accounts; the studio and dictation migrations; release 4.2's
dictation tables, their rows and every workspace's switch row; release 4.3's bulk rows; release 4.4's, release 4.5's and
release 4.6's rows; the eight reference sources release 4.1 imported; the stored reports (no export made, no stored PDF
made again at install); the speech key's copy and the coder's copy (unread, unrotated); every variable of the web's and
the worker's environment; every limit of the web and the worker; nginx's quillmd vhost and every co-tenant; the database
container; /etc/cpt-studio/ but the anesthesia owner's new root-only file; release 4.7's image (kept: the switch-back's
way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image and again before cms-facts (at most
900 s old each); cms-facts' receipt the nine files, eight already loaded and the ninth loaded, or already loaded after a
failed first run or on a continuation; PRE-APP PASS before app (no
migration pending, the rows cms-facts moved exactly as declared, nothing of the anesthesia category, release 4.7's pair on
9150 with 8 documents at once and its worker the declared 2560m cap, release 4.6's rows as their use left them); verify
ok; provision ok (its two accounts created, require_password_change, no reset); post-check exit 0 (the provisioning's
seventeen rows and no other row moved but the set-aside ones, the seven feature settings in the receipt and both
containers, the coding figures 8 and 25, the worker's memory cap and swap the declared ones, every workspace's switch row
as before and ONE workspace more - the anesthesia category's, its switch row none -, release 4.7's pair replaced 9150 ->
9151, the phases' receipts in order, the anesthesia agent's file by path alone); live check exit 0; the access report
clean.

## Rollback per phase, and its limits

- Before cms-facts: nothing to undo (release 4.7's pair serves throughout).
- After cms-facts, before app: the ninth source and its rows stay in the store - release 4.7 reads no anesthesia base
  units (its CMS facts read the MUE and HCPCS kinds alone) - and nothing else changed; a new declaration's Baseline then
  holds the source, its table before app empty (a continuation).
- From app on: `act_r48.sh switch-back` to release 4.7's pair (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`), after switchback_read_r48.sh
  and a recorded decision; quillmd-cpt back to STAGE_9150. Nothing of the database is undone by a migration (there is
  none). Its limits, told to the owner before the commit:
  1. release 4.7's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer) - Dictation Studio shows, nothing is
     transcribed or written, until a forward install; it codes 8 documents at once and runs its worker under 2560m, as
     before;
  2. an unknown coding run touched since app refuses it until the owner reconciles on admin.quillmd.com (release 4.2's
     limit, kept); release 4.7 runs the date stage, so a batch waiting for its date never refuses it;
  3. THE ANESTHESIA PRACTICE IS CLOSED FOR GOOD (ruling R1; the candidate installer's switch-back close, install.py
     CLOSE_STAGES): release 4.7's image codes no anesthesia round (its studio.jobs has no ANESTHESIA_PAIRS), so before
     release 4.7's web serves the close fails every resumable anesthesia round - queued, running or cancelled, its
     document's latest - and names it (anesthesia_failed_ids): no Resume ever pairs its paid anesthesia reader with
     release 4.7's checker; and it closes every open anesthesia practice (Workspace.closed_at, as dispose --close sets
     it; anesthesia_closed_ids): no upload, no coding and no specialty change there, its documents readable, its
     accounts still signing in. A forward install does NOT reopen it: a new anesthesia practice is provisioned to code
     new documents (install.py anesthesia_said) - under a new declaration, with a new workspace name and new accounts
     (owner-anesthesia and review-agent-anesthesia stay bound to the closed practice: one login serves one workspace),
     --reset-passwords replacing the anesthesia credentials files. The read's resumable count is at most: a round whose
     stage ends while the worker is parked ends as its stage ends it, and one whose send is unsettled at the close ends
     unknown or failed by that send, not named in anesthesia_failed_ids - the told result is the switch-back receipt's
     anesthesia_failed_ids and anesthesia_closed_ids. A switch-back that stops after its close (a hazard read after it,
     a put-back or the switch failing) is undone with release 4.8 still serving and the anesthesia practice closed for
     good, its resumable rounds failed (install.py undo_switch_back, anesthesia_said); act_r48.sh then refuses
     provision-anesthesia under this declaration - switch-back again on a new decision, or a new declaration provisions
     a new practice;
  4. an anesthesia round already done stays as stored; release 4.7's page shows its lines as plain rows (its code_json
     reads a key whitelist: no minutes, no anesthesia details, no base units), and release 4.7's web still lets a person
     approve a held anesthesia line without CPT Studio's reason or the minutes (L3-A2, D1174: the operator's instruction
     - no anesthesia decision on the earlier web); release 4.7's console refuses any specialty change in the closed
     anesthesia practice (specialty.change: CLOSED_PRACTICE - the close runs before release 4.7's web serves; release
     4.8 still reads such an entry as not added: S1's refutation, SM-1);
  5. CMS's anesthesia base units stay in the store, read by no release 4.7 code;
  6. the model words revert on release 4.7's surfaces: release 4.7's practice export names the coding AI again (the
     usage blocks, the earlier participants' names) and the speech model's id, and its pages show the coding review's
     words unfiltered (display and export only; nothing stored changes);
  7. a page of release 4.8 left open meets release 4.7's 409 and reloads into release 4.7's page (the client build moves
     back).
  switchback_read_r48.sh lists items 3 to 5 by id before the decision (the rounds, the practices and their members, the
  base units source).
- An app that did not end exit 0: rollback-app by hand through the door, the database judged row by row first.
- After provision-anesthesia: the practice and its two accounts stay (no row is deleted - class (d)); a switch-back
  closes the practice as item 3 says.

## Known limits

- The anesthesia category's own (D1174, D1176, D1180): L3-A2 (the earlier web's approvals of held anesthesia lines after
  a switch-back), L3-A3 (an undone same-revision app re-run whose parked-image read fails closes anesthesia practices for
  good: R1's fail-closed reading), L1-CLIN-2 (two codes under one anesthetic: both reads must agree), L1-CLIN-3 (a second
  check's single disputed anesthesia field is stored on no row), L4-3 (an absent correct_anesthesia read leniently:
  D1125's accepted deviation); the answers matched to questions by their whole recorded text (D1180: exact-string
  equality, never a reading of words); no time units and no payer rule (R3 (b), (f)); base units on a Medicare claim
  alone (R3 (d)); the first round always asks (R3 (e)): two rounds a document.
- The model words' own (D1171): the recorded LOW findings of its refutation not repaired, each in its record.
- A switch-back that stops after its close (a hazard read after it, a put-back or the switch failing) is undone with
  release 4.8 still serving and the anesthesia practice closed for good, its resumable rounds failed (install.py
  undo_switch_back, anesthesia_said); act_r48.sh then refuses provision-anesthesia under this declaration - switch-back
  again on a new decision, or a new declaration provisions a new practice (release 4.8's package review, B-SB-UNDONE).
- The provisioning step and ruling R1's switch-back close are held by the anesthesia branch's tests
  (cpt-studio/tests/test_provision.py AnesthesiaProvisionTests, cpt-studio/tests/test_anesthesia_switch_back.py), not
  rehearsed (D1204 (2)): phase_provision is release 4.7's byte for byte, its manage command moves by one SPECIALTIES
  entry, and release 4.6's act ran the same arm live (D1143); ACT_MINUTES holds no provisioning term.
- The accounts' names are this package's (the revision's ops/INSTALL.md names the specialty and no account): owner-
  anesthesia and review-agent-anesthesia, the pattern of releases 4.1 and 4.6.
- The paid figures are the anesthesia copies' (made-up anesthesia records); no real doctor's document was paid-checked;
  a certified anesthesia coder has not checked the keys (open since D960: a blind Fable coder checked them, D1173).
- Release 4.7's own limits stand (its act report's Known limits); the eyes owner's first sign-in window (by 2026-12-22
  20:39:59Z, D1186) is release 4.6's, not this act's.

## What is not claimed

- That anesthesia coding is right on a real anesthesia record: its paid evidence is the anesthesia copies' made-up
  records (PAID-CHECKS.md); the first real one is a member's.
- That no customer can ever read a vendor's name: the vendor-name filter's and the model words' known limits stand.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so, or the paid tests until PAID_CHECKS_RESULT
  says so.
- That the live check exercises an anesthesia round: it reads the anesthesia surfaces' words in the served app.js alone;
  the anesthesia practice's existence is the post-check's.

## Stop conditions

Release 4.7's, in release 4.8's phases: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act
under this declaration (After a PRE-APP STOP) - after cms-facts wrote its rows, a new declaration's Baseline holds them
(its table before app empty); an UNEXPECTED line or any exit but 0 in the post-check or the live check keeps the
QUIET-HOLD and the stay-off until judged; a provisioning refused or failed is decided by hand before anything else (its
receipt and the database read first); a 5xx of the new web in its first hour but /health/ is STOP AND JUDGE; an
objection of the owner's to a told item stops the act before the next phase up to app (after app, the lead decides the
switch-back before the live check); MAIN_DIFF 1 stops before the commit or the merge; a baseline reading that
baseline_r48.sh judges SWAP RESET (its exit 5) is restored under its own ruled act before any number of it is used.

## The window

STAY_OFF_FROM Monday 21 December 2026, 10:30 UTC = Monday 21 December 2026, 02:30 Pacific (PST) (the told message's own words: "from Monday 21 December 2026, 10:30 UTC (02:30 Pacific), until I tell you the install has finished"; until the owner is told the install finished; item 8's reading no sooner); WINDOW Monday 21 December 2026, 12:00–14:00 UTC = Monday 21 December 2026, 04:00–06:00 Pacific (PST) (the told message's own words: "Monday 21 December 2026, 12:00-14:00 UTC (Monday 21 December, 04:00-06:00 Pacific)") (about 3 minutes, the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-20T19:16:15Z and last_maintenance_weekly 2026-12-16T19:06:08Z (baseline_r48.sh's read-only reading, exit 0 - read first: the lead's own command output, transcript line 3512: "baseline exit 0 at 08:50:12 -> /home/claude/cpt-r48-act-20261220/lead/before-told/baseline-r48-before-told-20261221T085009Z.txt" -, its stderr empty, read_at 2026-12-21T08:50:10Z - 1 min 42 s BEFORE the told message (08:51:52Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r48-act-20261220/lead/before-told/baseline-r48-before-told-20261221T085009Z.txt, lines 322 and 323, sha256 649e76d314f3be4b, its swap limit held): a daily at the same time of day (19:16:15Z) falls outside the WINDOW (2026-12-21T12:00Z to 14:00Z); the weekly ran Wednesday 16 December 2026 19:06Z and falls next on Wednesday 23 December 2026 19:06Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at 2026-12-21T08:51:52Z - one told message, one message and the last of its turn (its record's stop_reason end_turn, no assistant record after it before the next user record: read at this fill; RUNBOOK-r48.md item 5), in session 1b027919-0173-4160-89b9-92b71cc42777's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/1b027919-0173-4160-89b9-92b71cc42777.jsonl: the first told message, line 3569, at 2026-12-21T08:51:52.378Z: 2410 characters (2410 bytes as UTF-8), sha256 50703f279fe47a1e5a9f9db25bfd8286c677d731a106538647bbff9fad0467d3; its text kept at /home/claude/cpt-lead-20261221/pending/told-r48/told-1.md (0600), the sent text plus one final newline (2411 bytes, sha256 68d14feb6f5f7ed2199376fc4b4a1fb7eabb9f8416330a8b9404eccd2bf81c0d) - the told message(s) carrying RUNBOOK-r48.md item 5's items between them, each by its words: what installs ("A new practice: Anesthesia", "owner-anesthesia", "review-agent-anesthesia", "72 hours", "stands alone", "filters AI vendor and model names"); when ("When:", "the site stays online"); the stay-off ("until I tell you the install has finished"); one reload ("asked once to reload"); the money, billing off ("nothing new is paid at install", "billing stays off", "$1.86 to $2.57", "The live check sends no AI request"); synthetic-only and no live walk ("synthetic only", "no live walk"); the switch-back and its limits ("switch back to release 4.7", "Dictation Studio shows but sends nothing", "closes for good", "plain rows", "The model words revert"); what he alone can give ("first sign-in", "No key", "no money", "no deletion"); its WINDOW and stay-off read below (about 3 minutes, the rehearsal's ACT_MINUTES); no changing phase up to app starts after the
window's end.
