# Prospective declaration: CPT Studio release 4.2 (340f7c4cadce to 44653d9de10b), Dictation Studio installed switched on - its speech and note sends live under the owner's go, synthetic patients only, each of the five practices switched on by its own ruled act - blue/green over release 4.1 with the site kept online: the dictation app's six migrations, the speech key copied by the secrets phase, the HTTPS vhost's Dictation location, billing off

<!-- DRAFT. It becomes docs/foundation/mutations/20261207-cpt-studio-release-4-2-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's). Every upper-case name in double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read);
act_r42.sh refuses the committed declaration while one is left. The binding lines below - the revision, the pair this
act replaces, the act checkout in parentheses, the package as run, the feature, billing and payment lines (no approval
line: billing is off), the three Dictation lines and the five practices' access lines, the stages, the Baseline block,
the database container's line below it and the deltas table - are read by act_r42.sh, key_check_r42.sh,
pre_app_r42.sh, baseline_diff_r42.sh, post_check_r42.sh, live_check_r42.py and walk_check_r42.sh in exactly these forms:
tests/t_docs_r42.py holds this draft to them and to release_r42.json.
This draft is written for "Dictation at install: `live`", release 4.2's one configuration (the lead's D682, on the
owner's D676): the revision's installer - #1565's merge 44653d9de10b, the package's candidate, its installer #1563's
(1fa49bb3) byte for byte - holds DICTATION = 'on', copies the speech
key in the secrets phase (speech_secrets, after the coder's file), reports the key's source in preflight and refuses an
app line without both Dictation modes; act_r42.sh reads each of these with ast at every phase and refuses an 'off'
declaration at every phase, its first preflight included (REBASE-LIVE.md). -->

Authority: the owner's D676 ("finish it asap and bring it into live as well", recorded by the lead) and his recorded go
for Dictation's live sends, docs/foundation/rulings/2026-12-06-dictation-studio-live.md (D676, D562 and D545 verbatim,
tracked at the revision: the speech send to ElevenLabs and the note writer to Anthropic, synthetic patients only, at
most $3 of speech and note sends a dictation (a signed note's coding stays under DOCUMENT_CEILING_USD: Cost and time),
each practice off until its own act, no vendor copy deleted, the ElevenLabs BAA with Zero Retention and a separate
Anthropic HIPAA organization before any real patient); the lead's D682 (release 4.2 installs Dictation switched on in
one act: an installer change first, not an off install and a second act) and D683 (that change refuted: 11 confirmed,
none high, repaired as 6d7669607), D684 (its re-check: the guide's and --help's app lines fixed as aefe2b6da and
b52ed04b2) and D685 (#1563 merged as 1fa49bb3, release 4.2's revision until D700); the lead's D700 (Dictation's note
stage writes an EMPTY note answer again once, by itself: the house rule's one exception, the lead's decision under the
standing authority, never an owner ruling, told to the owner to object to; its refutation D703 to D712), D702 (at the
D700 revision only r42-pair-5 and r42-pair-7 run), D713 (minor findings to a follow-up list), D716 (the package
re-pointed to #1564's merge, b004bcad, release 4.2's revision until D734), D720 (at b004bcad r42-pair-5 stopped on
V12C's note answered EMPTY twice: class-rule), D723 (the owner's: fix it before go-live), D734 (the write again sent in
the text form - the lab, D724 to D733, found that under the json_schema format the writer sometimes ends its answer as
the minimal valid JSON; its refutation D738, no blocking finding) and D739 (the programme cap raised to $45 under the
owner's D736 go, "add budget if you need"); the owner's D562 (Dictation Studio for every specialty, paid end-to-end
tests approved), D440-D447 (Dictation Studio, a second studio at /dictation/ inside CPT Studio, new code), D568 (agents
first), D450 (the $25 for the dictation tests, raised to $35 by D688: the owner's AI-voice campaign - Dictation tested
in every aspect with AI voices, tables, accuracy and live readiness; he does not dictate), D689 (the post-install live
dictation dropped: the campaign on the test copy is the full walk, live verification structural), D690 and D692 (the
campaign's six scripts written and reviewed; the scorer fixed before its pairs), D453 ("Data use" off and a narrowed key
recommended, not a gate for synthetic dictations), D655 and D656 (the speech key placed and the first paid pair), D672
(release 4.1 installed 2026-12-05: the running pair this act replaces) and D458 (no questions: decide, do, record).
Standing authority (AGENTS.md: build, prove, ship, record); the ruled act through the door,
`scripts/run-ruled-mutation.sh`.

## Delta shipped (release 4.1's installed revision to the revision)

`340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6..44653d9de10b4509b3cfdd25dfc1c0e489ebec35`: 233 files changed, 78288 insertions(+), 142 deletions(-); first-parent merges #1565 (44653d9de, feat/dict-empty-text-retry-20261207, "Dictation: send the automatic write-again of an EMPTY note answer in the text form (D734)"), #1564 (b004bcad4, feat/dict-empty-note-retry-20261206, "Dictation: write an EMPTY note answer again once, by the stage itself (D700)"), #1563 (1fa49bb3b, feat/cpt-r42-dictation-on-20261206, "Release 4.2: install Dictation switched on and copy its speech key (D682, D683)"), #1559 (2bf18d8d7, feat/dict-v2-integration-20261202, "Dictation Studio: dictate, Fable writes the note, the doctor signs - every specialty (release 4.2; merge after 4.1 is installed)"), #1560 (f54819b4c, docs/cpt-r41-declaration-20261205, "Declare release 4.1's install and the db swap restore (documents only)") and #1561 (7f77e1487, fix/rebuild-filelock-20261205, "Bump the rebuild's filelock pin 4.2.1 -> 4.3.3 (unblocks main's required check)") - six, newest first; #1560 three files under docs/ alone and #1561 one file under rebuild/ alone.
- **Dictation Studio** (#1559): the `dictation` app - a dictation recorded in the browser in segments, transcribed by
  the speech vendor, written into a note by Fable from a released template, checked, signed once (a PDF and a DOCX),
  and handed to coding as a document of the practice - behind one gate that answers every request it does not admit
  exactly as an unknown URL (dictation/access.py), with the global switch the installer's DICTATION constant and each
  practice's switch an append-only row written only by the installer's dictation-access act.
- **The installer** (#1563, D682 to D684; merged as 1fa49bb3, D685): Dictation installed switched on (DICTATION = 'on', which opens nothing by
  itself: a practice dictates only once its own dictation-access act has switched it on, and only while SYNTHETIC_ONLY
  holds or dictation.owed is empty); the secrets phase copies the speech key in a run of its own after the coder's file
  (speech_secrets: /etc/cpt-studio-provider-sources/speech-elevenlabs.env to /etc/cpt-studio/speech-elevenlabs-credentials.env,
  10150:10150 0400, ELEVENLABS_API_KEY alone; a refused speech source fails the phase after the coder's copy, never
  before it); preflight reports the speech key's source (speech_source_state) and never fails on it; app refuses a line
  that names no --speech-mode or no --note-mode; ops/INSTALL.md documents the speech key and, with --help, names both Dictation modes in every app line
  it gives (D684); the owner's go for live sends
  tracked as docs/foundation/rulings/2026-12-06-dictation-studio-live.md.
- **D700's write again** (#1564, the lead's D700 and its refutation's rounds D703 to D712; merged as b004bcad, D718):
  Dictation's note stage (dictation/note/stage.py, step 10) writes an EMPTY note answer again once, by itself - a succeeded
  write_note answer whose review would hold no sentence and no set-aside entry, for a confirmed transcript with words, in
  a note type the answer fits - through ONE write_note job, exactly the doctor's Write it again, under every guard of a
  send, only inside DICTATION_CEILING_USD (both sends count), never a second time, audited as dictation.note_empty_retry
  (one row of ops/verification/dictation-contract.json, one console label); any other empty answer is stored with
  empty_note as before. ARCHITECTURE.md's Truth rule 2 and README name the house rule's one exception; DS-D-12 is amended
  in the rulings by a recorded entry (the lead's decision, never an owner ruling). No migration, no model, no route, no
  request change (request.py and views_note.py: docstrings only), the installer #1563's byte for byte.
- **D734's text form** (#1565, the lead's D734 and its refutation D738, no blocking finding; merged as 44653d9de10b):
  D700's automatic write again of an EMPTY note answer is sent in the TEXT FORM - the same request without
  output_config.format (its effort kept), the same answer schema written into the system text instead
  (dictation/note/request.py text_form); its answer read from its one text block, one surrounding code fence stripped at
  most (text_form_answer), by the same strict reader and checks and held to the template too (its section and fact keys,
  the request's other templates) - anything else the unreadable answer it always was; its own EMPTY answer stored, never
  sent again; the ceiling at its queueing that of its own text-form request, counted as step 7 counts any (its
  dictation.note_counting row first; no count or a hold standing: nothing queued, the empty answer stored as before
  D700); dictation.note_empty_retry names the form ("form": "text": one row's data in
  ops/verification/dictation-contract.json). Why: under the json_schema format the writer sometimes ends its turn right
  after thinking and the format closes the answer as the minimal valid JSON, an EMPTY note (the lab, D727 to D734:
  without the format 16 of 16 sends wrote the full note, and in the shipped form - the answer schema written into the system text - 7 of 7 were read by the strict reader; the other 9, sent with no shape at all, wrote it in a shape the reader refuses). The FIRST send - its request, its count and its reading - is
  byte-identical (request.py: additions only; the request built by both revisions' own code). ARCHITECTURE.md's Truth
  rule 2, the stage's and the request's docstrings and a dated line below DS-D-12's amendment say so. No migration, no
  model, no route, no installer change.
- **Database**: six migrations of the `dictation` app (0001_access to 0006_link), seventeen new tables, their indexes,
  Django's content types and permissions for the seventeen models. No studio migration (studio's chain stays at
  0031_codinground_specialty_check); no studio table changes.
- **The vhost**: cpt-studio/deploy/nginx/cpt-quillmd-https.conf +11 lines (Dictation's segment uploads; the only file of
  cpt-studio/deploy/ changed), so app's replacement plan refuses quillmd-cpt holding release 4.1's stage: cert and
  https-vhost run before app.
- **Unchanged**: the coding path - studio/jobs.py, studio/fable, studio/specialty.py, studio/reference, studio's models
  and migrations, requirements.txt and the Dockerfile (`git diff --quiet 340f7c4c 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 -- <those paths>`: 0);
  the customer client (studio/client_contract.py VERSION customer-2026-12-03 at both: no open page is asked to reload);
  the six feature settings; billing (off); the coder's credentials copy (/etc/cpt-studio/anthropic-credentials.env, kept
  as it stands).
- **Bulk upload is not in this release**, and nothing of billing changes.

Revision to install: `44653d9de10b4509b3cfdd25dfc1c0e489ebec35`, #1565's merge commit on main (D734's change, over
#1564's merge b004bcad - D700's, D716 -, over #1563's merge 1fa49bb3 - the installer change, on #1559's merge 2bf18d8d,
D685 -; its tree the PR head e96b76578's). Release 4.1's installed revision, the pair this act replaces:
`340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6` (installed 2026-12-05, D672: image cpt-studio:340f7c4cadce =
sha256:6117328d0e2343667c63f3b1879b55e213bab7d9b1bf391f42f69102a729c34e, its web on 127.0.0.1:9151 behind release 4.1's
stage; read before app by pre_app_r42.sh: the running web's and worker's revision labels, the web on 127.0.0.1:9151;
anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r42-act-20261207), every phase through /home/claude/cpt-r42-20261205/release/act_r42.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261207-cpt-studio-release-4-2-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r42.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r42.sh compares the first nine at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r42.sh its
own six and walk_check_r42.sh its three, a difference a bound stop): act_r42.sh e9f8daaae3c6fbd6, pre_app_r42.sh
5746003364b4c414, post_check_r42.sh 2d1d018b5be32feb, baseline_r42.sh f700ab1f7d226793,
baseline_compare_r42.py fe81607d5aa2b9b1, baseline_diff_r42.sh 1059c338f44c0bac, key_check_r42.sh f3899bee171e2843,
live_check_r42.py 7a866a2d080f0410, access_report_r42.sh 28d97b714c832296, walk_check_r42.sh 5941cb1d5b940d3b,
flat_credentials_r42.py 727a7a3bb67d940f, and the reads made around the act, held_check_r42.sh ae006d05e4210b3f
(run before this declaration's commit: its digest names the version that ran), main_diff_r42.sh b5df5e8986df99c6,
switchback_read_r42.sh e2ecffe15cbff596 and paid_checks_r42.py 0dc39c711e6b53e8; release 4.1's
baseline_r41.sh 65b3b8f257405edd, unchanged, run by baseline_r42.sh only at its full sha256 (and the chain under it, each
at its own pin).

Only that paragraph binds the package: act_r42.sh, post_check_r42.sh and walk_check_r42.sh read it from its first line to
the blank line after it, each script named there with one digest; a digest quoted anywhere else in this declaration
binds nothing.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on`.
D-F-45 confirmation: not needed: AUTO_ANSWER off, as release 4.1 installed it. All six are release 4.1's, unchanged.

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.

Billing stays off: release 4.2 changes nothing of billing's state and writes no billing row; act_r42.sh refuses
billing-grant and any `--billing` but off, and any payment argument.

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
Dictation access at install: `gastroenterology ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8`.
Dictation access at install: `neurosurgery c19e918c-e640-4a8d-b11a-c27723bc861d`.
Dictation access at install: `orthopedic-surgery 49680997-2a2e-450b-8140-5109105f95bc`.
Dictation access at install: `vascular-surgery-vein a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d`.
Dictation access at install: `bariatrics-weight-loss 187a392d-29a7-4852-850d-16b61a2eba13`.

Dictation is installed switched on: the revision's DICTATION constant is 'on' (CPT_STUDIO_DICTATION=on in every
container the installer starts - the web, the worker and each one-shot - and, on a switch-back, in release 4.1's pair too,
whose tree reads none of the three settings: D683), which opens nothing by itself. The speech send (ElevenLabs'
speech-to-text, scribe_v2_medical) and the note writer (Anthropic's Fable, the coder's model and copy) are live under the
owner's recorded go, the one ruling file named twice above; the speech key - D545's file, the owner's chmod measured done
(root:root 0600, 71 bytes, D682) - was copied by the first window's secrets phase to /etc/cpt-studio/speech-elevenlabs-credentials.env
(10150:10150 0400; its receipt secrets-20261207T123449921131Z.json, 12:34:46Z to 12:34:49Z - this act's secrets reads
it present, byte-equal to its source) and is bound read-only into the worker alone, never the web; the coder's copy stays as it stands and is
bound once into the worker (the coder and the note writer). Each of the five practices is switched on by its own ruled
act after verify (`--phase manage --command dictation-access --access on`, its workspace id the Baseline block's), one
DictationAccess row and one dictation.access_set security event each. Dictation then admits, in each practice, a person
whose membership may dictate - an active owner or reviewer whose account is a person, never an automated agent (D-DB-7:
may_dictate; the GI practice's review agent is never admitted) - while SYNTHETIC_ONLY holds (each dictation attested
synthetic by its own doctor before a note is sent); at most $3 of speech and note sends a dictation, two at once, 15
minutes a dictation; no vendor copy deleted (DICTATION_VENDOR_DELETE hold). Real patients need the ElevenLabs enterprise
contract with a BAA and Zero Retention Mode and a separate Anthropic HIPAA organization first, and lifting SYNTHETIC_ONLY
is the owner's own decision. The worker's dictation loop runs from app on: one dictation.sweep security event each 30 s
tick, counts only (set aside by kind in the post-check).

The stages, the revision's HTTPS template rendered as install.render does it for each web port: STAGE_9150
`5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` and STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` (the first window's https-vhost wrote STAGE_9151 - release 4.1's web serves 9151 - and
app's S3 writes STAGE_9150, its switch 9151 to 9150; pre_app_r42.sh holds STAGE_9151 to quillmd-cpt before app and both
digests to the revision's HTTPS template rendered for each port by its installer's own render). Release 4.1's stage for
9151, 57e1bec0fd2260daf14230cb44d42fb5e35e58cad1fae141d842c5ff45ef0f19, is what quillmd-cpt held before the first window's https-vhost wrote STAGE_9151 (its receipt https-vhost-20261207T123623966189Z.json,
12:36:18Z to 12:36:23Z); it holds STAGE_9151 since,
which this act's https-vhost re-verifies (no reload).

Held declarations (DEPLOYMENT_RUNBOOK 2.5): held_check_r42.sh on `340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6..44653d9de10b4509b3cfdd25dfc1c0e489ebec35`:
held_check_r42.sh 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 at 2026-12-07T15:08:53Z (HELD_TREE /opt/meddoc-pro/.worktrees/dict-empty-retry-20261206; /home/claude/cpt-r42-20261205/release/act/r42-act/held-check-20261207T150853Z.txt; its READ IT and held lines the first declaration's run's, 08:48:10Z, exactly; the one declaration added to main since the revision this path's first version, the ended act's), its last line `possibly held: 4`: 132 runtime files (130 under cpt-studio/), 36 declarations and reports naming them; READ IT docs/foundation/mutations/20261129-quillmd-front-page.md - judged NOT held: it changes the QuillMD front page's own nginx file and no path this act ships; READ IT 20261130-, 20261202- and 20261205-cpt-studio-db-swap-restore.md - judged NOT held: executed swap-limit restores whose effect (memory.swap.max 0, read in the first window and again at item 8) this act requires; none POSSIBLY HELD (each POSSIBLY HELD or READ IT line judged here, by name; its last line's "possibly held" counts
the READ IT lines with them).

The tree read three ways (main_diff_r42.sh, its status on its own line, its console kept): CANDIDATE_TREE
main_diff_r42.sh /opt/meddoc-pro/.worktrees/dict-empty-retry-20261206 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 at 2026-12-07T09:13:00Z: the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r42-20261205/release/act/main-diff-r42-20261207T091300Z.console) - an identity by design (the candidate 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 - since the package's re-points the revision
itself, #1565's merge on main, its tree the PR head e96b76578's: D734's change over #1564's merge b004bcad, D700's, over
#1563's merge 1fa49bb3 - #1559's merge 2bf18d8d + the installer change 9328c7a1d + its refutation's repairs 6d7669607 +
the re-check's words aefe2b6da and b52ed04b2 - against the revision: 0, an identity: a tree compared with itself proves
nothing, so what proves this package's facts at the revision is its own suite and mutants run there
(PACKAGE_TESTS_RESULT; REBASE-LIVE.md); act_r42.sh refuses every phase on a revision whose tree is not the candidate's);
MAIN_DIFF reading 1, before this commit: main_diff_r42.sh /opt/meddoc-pro/.worktrees/dict-empty-retry-20261206 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 origin/main --fetch at 2026-12-07T15:09:13Z (main at 696455925537da41350a351455b7a50a9763fb82, the first declaration's merge), the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r42-20261205/release/act/main-diff-r42-20261207T150913Z.console); readings 2 (immediately before merge-pr.sh) and 3 (against the merge commit that lands this declaration) are the lead's at the merge, each recorded with its console in the act report - a 1 at either STOPS (the revision against origin/main before this commit, again before merge-pr.sh, and against the
merge commit that lands this declaration: 0 each time).

## The phases, in order (act_r42.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` under a new TAG (the first window's act-r42-preflight.log stands: a read-only phase runs once a log) -
   read-only: the host, the co-tenants, the serving pair release 4.1's; its receipt reports the speech
   key's source (speech_source: present, a root-owned 0600 regular file), never a problem.
2. `secrets` - the coder's copy as it stands (coding_secrets: present), then the speech key's copy in a run of its own
   (speech_secrets: present - the first window's copy, 10150:10150 0400, ELEVENLABS_API_KEY alone, byte-equal to its
   source: nothing written); refused unless key_check_r42.sh's newest KEY
   CHECK PASS (both keys' metadata, never their bytes) and baseline_diff_r42.sh's newest BASELINE PASS under this
   declaration are each at most 900 s old, and the newest preflight receipt under it reports the speech key's source a
   root-owned 0600 regular file.
3. `image` - builds cpt-studio:44653d9de10b (no row; refused unless the newest BASELINE PASS under this declaration is
   at most 900 s old and secrets' receipt names the speech copy created or present and the coder's present).
4. `converter` - the revision's converter, started in the first window, kept (state present: the same image id,
   revision and health); replaced with the same image only if one of those differs.
5. `cert` - the certificate lineage as the revision's installer keeps it (certbot --keep-until-expiring: a lineage not
   due is kept) and its receipt of THIS revision, which https-vhost requires.
6. `https-vhost` - quillmd-cpt holds the revision's stage for 9151 (STAGE_9151) since the first window: re-verified
   only, with no write, nginx -t or reload (already_installed true, replaced null); it runs because app and the
   post-check need its receipt under this declaration (the +11 lines reached nginx in the first window, before app's
   switch as required).
7. `preflight` again under another new TAG (not the first window's after-vhost) - app compares co-tenant routing with the newest preflight, which must follow https-vhost.
8. pre_app_r42.sh (not a phase) - read-only; PRE-APP PASS before app (item list in "Expected changes").
9. `app` - the dictation app's six migrations (one attempt), the web switched 9151 to 9150 blue/green (S1 to S6), the
   worker replaced (S4), `--coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md
   --speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode
   live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off` (act_r42.sh's
   app line with Dictation live, release_r42.json's app_arguments): no --provider-mode (the installer takes it at
   switch-back alone, PHASE_ARGUMENTS; app's provider mode is phase_app's own 'disabled'); both Dictation modes named,
   as the installer requires (an app line without them is refused: D683), checked before anything changes - each live
   copy by the installer's own check_credential_files and the application's own loaders (check_credential_parsing).
10. `verify` - read-only; app's availability record judged here (every sample 200, or the lead's decision file).
11. `access-gastroenterology`, `access-neurosurgery`, `access-orthopedic-surgery`, `access-vascular-surgery-vein`,
    `access-bariatrics-weight-loss` - each practice switched on by its own ruled act, in that order, after the newest
    verify (`--phase manage --command dictation-access --workspace-id <its access line's id> --access on --reason-file
    <a 0600 file of release/reasons/> --by <the person who runs it>`), each on a healthy site serving the revision.
No reference, cms-facts, passages, license-note, provisioning or billing-grant phase: release 4.2 changes none of their
inputs.

## What the owner and members see after the install

In each of the five practices, a person who may dictate (an owner or reviewer whose account is a person) sees
"Dictation Studio" in the sidebar and its page at /dictation/: record, transcribe, read the note, sign, the PDF and the
DOCX, and the hand-off to coding - for synthetic patients only. Nobody else sees anything new: the GI practice's review
agent (an automated account: may_dictate) and every signed-out visitor get, at every Dictation route, exactly what an
unknown path answers. CPT Studio's coding works as under release 4.1 (the coding path is byte-identical); the page is
the same client (no reload asked). The open pages keep working through the switch (blue/green, the site kept online; the
load lines of the rehearsal).

When Fable returns an EMPTY note for words the doctor dictated, Dictation writes it again by itself, ONCE per attempt
(each first try, Write it again or Try again that comes back empty gets one automatic write again, never a second),
only in a note type the answer fits, only within the dictation's $3 limit (both sends count), and in a different answer
form (D734): the answer format of the first try sometimes makes the writer end with an empty note, and without it - the
answer's shape written into the writer's instructions instead - every test send wrote the full note (7 of 7 in the shipped form read by the strict reader; 9 more, sent with no shape at all, wrote it in a shape the reader refuses). In the final paid pairs no answer was EMPTY, so the write again was not reached there: the lab and the suite prove it (D750). The write
again's answer is held to the same checks and to the note type's own sections and facts (anything else is shown as
unreadable: Try again or Discard); the first try is sent exactly as before; a rare empty answer of another shape, or the
write again's own, is shown as before (empty_note, the doctor's own Write it again).
This changes the house rule "no automatic resend of a paid request" for this one case: it is the lead's decision D700
under the standing authority, never an owner ruling, told to the owner to object to (RUNBOOK-r42.md item 5) - and
reversible: reverting #1565's and #1564's merges (two reverts) restores empty_note for every empty answer (D750).

## Cost and time

The act: about 5 minutes of changing phases as the rehearsal measured them (ACT_MINUTES; with the image build, cert, https-vhost, the five access acts, the post-check's ten-minute wait and the live check the whole act takes most of the window; the rehearsal's MIGRATE_SECONDS 7.3 s for the whole
migrate); no paid call in any phase (no phase dictates; the coder is live as release 4.1 runs it, sending only what
members send). After it, every dictation is paid: at most $3 of speech and note sends a dictation
(DICTATION_CEILING_USD), billed to the owner's ElevenLabs and Anthropic accounts. Each signed note of a coded type
(never a letter) is also coded like an upload, on his Anthropic account and outside that $3: coding round 1 queued in
the signing's transaction (dictation/handoff.py:258, studio/intake.py:79-80; the coder live), measured $0.5959-$0.8261 a
document in pair-1 (D656), at most DOCUMENT_CEILING_USD $25 a document's revision across its rounds (answers and the
automatic round included) - one dictation's worst case about $28 (an EMPTY note answer's write again, once per attempt,
is a send inside that $3: D700 and D734, both sends counted); with billing off no cap applies across dictations (release
4.2's package review round 2, finding 5). The paid checks before it: $15.1507 by the harness's own programme_total after the last pair (its runner's line after r42-pair-7 at 44653d9de10b: the programme $15.1507 of $45; exactly $15.15072808 - the speech harness's ledger $4.586968 and the nine pair lines' $10.56376008: pair-1 $2.29254623 at 45eaff9d1114; r42-pair-2 $1.34000312, r42-pair-3 $1.06915512, r42-pair-5 $0.14903512, r42-pair-6 $1.68631823 and r42-pair-7 $0.16305334 at 1fa49bb3; r42-pair-5 $0.24109912 at b004bcad; r42-pair-5 $1.50982268 and r42-pair-7 $2.11272712 at the revision) and $26.3952 true ($26.39520808, the $11.24448 sent outside the harness's ledger added: D699's 'Write it again' $0.191264 - write_note run c5e04cf4 in ledger/1fa49bb3bd89/DOWN-RECORDS-20261206T144533Z.json, in no pair's ledger line - and the lab's 52 paid sends $11.053216 - LEDGER.jsonl $3.821304 for 20, LEDGER-2.jsonl $3.805744 for 15, one settled by hand at an estimated $0.05, LEDGER-3.jsonl $3.426168 for 17); no later send outside a pair (the revision's copy's DOWN-RECORDS-20261207T083550Z.json holds r42-pair-5's and r42-pair-7's four dictations alone, $3.6225498, their two ledger lines exactly; b004bcad's DOWN-RECORDS-20261207T031011Z.json r42-pair-5's one, $0.24109912; the lab copy's DOWN-RECORDS-20261207T050453Z.json empty), $18.6048 under D739's $45 for the programme so far -
the harness's own total and the true total with every send recorded outside a pair (D699's $0.1913 and the lab's
$11.0532: $11.2445), both stated - read against D739's $45 (D450's $25 raised to $35 by the owner, D688, and to $45 by
the lead under his D736 go) when each pair was admitted (PAID-CHECKS.md, "The money": about $28 expected in all at the
D734 revision, where only r42-pair-5 and r42-pair-7 run, D702's reason and D734 - r42-pair-2, r42-pair-3 and r42-pair-6
standing at 1fa49bb3 for the non-empty path neither D700 nor D734 changes; each with --cap-usd 33.75: round 3b's review,
finding 4, D739). The live check after it: none paid (structural, by the GI agent). No live dictation is made (D689: the
owner does not dictate, D688): the full walk is the AI-voice campaign on the test copy, its cost inside the paid checks'
total.

## This declaration follows an ended act (D759)

Release 4.2's first declaration - this path's version committed as 4e380efce23ceaba5f727f5afd73ff37aaadb219 and merged
as 696455925537da41350a351455b7a50a9763fb82 (its sha256, first 16, 942f2da93cee0340) - ran preflight, the key check,
secrets, image, converter, cert, https-vhost and the after-vhost preflight in its window, every one exit 0
(2026-12-07T12:34:14Z to 12:36:47Z, the first preflight's start to the after-vhost preflight's end), and its act ended
before app: pre_app_r42.sh stopped on
`encounters_round_state_outside_eight 1` - release 2's row counting one encounter in other_specialty, a state the
revision labels (D759). Nothing of app ran: release 4.1 serves, with the revision's converter and its vhost render in
place. The repair is in pre_app_r42.sh alone among the act's scripts (PACKAGE-NOTES.md, "The D759 repair"): the
round-state gate reads the image's own state.LABELS and counts, read-only, the encounters with a round in a state
outside them - measured on live with the script's own query (the image's ten: no row; release 2's eight:
other_specialty 1; the ten without ready: ready 119); RUNBOOK-r42.md item 8 runs pre_app_r42.sh itself, and two
read-only checks of this text, before the commit; two rounds of read-only lenses found no defect in the gate (D761,
D762). This act is a continuation under a new declaration (act_r42.sh; RUNBOOK-r42.md, After a PRE-APP STOP, steps 1 to 7, and item 13): secrets, image,
converter, cert and https-vhost run again under it, in order, the first run's logs kept as
act-r42-<phase>.decl-942f2da93cee0340.log; its preflight and pre-app logs take new TAGs.

## Measured before this declaration

The rehearsal (rehearsal_r42.sh, r0 = release 4.1's revision, r1 = 44653d9de10b4509b3cfdd25dfc1c0e489ebec35; the live path on synthetic keys,
nothing sent): PASS - `rehearsal_r42.sh all` on 44653d9de10b (r0 release 4.1's 340f7c4cadce; R42_REV=44653d9de10b4509b3cfdd25dfc1c0e489ebec35, REHEARSAL_DIR /home/claude/cpt-r42-20261205/rehearsal-44653d9de10b), 2026-12-07 08:19:21Z-08:23:25Z, exit 0 (the launch line's own `rehearsal rc=0`), its last line `REHEARSAL PASS: every GATE line of both logs a PASS - secrets, forward, dictation, back and again each passed every gate it writes, no GATE FAIL line; the load lines m, s, b and f every sample 200 (RUNBOOK-r42.md item 3)`; its steps' lines `secrets: 3 gate(s) passed, 0 failed` (08:20:21Z), `forward: 5 gate(s) passed, 0 failed` (08:21:18Z), `dictation: 12 gate(s) passed, 0 failed` (08:21:52Z), `back: 7 gate(s) passed, 0 failed` (08:22:25Z) and `again: 6 gate(s) passed, 0 failed` (08:23:25Z) - 34 GATE PASS lines across both logs (33 in harness/logs/rh.log, X4's at 08:22:06Z among back's 7; and X4's verdict line in logs/rehearsal.log, 08:22:06Z), no GATE FAIL line (the words occur once, in the verdict's own "no GATE FAIL line"); the load lines each read once, every sample 200 (m 26, s 95, b 111, f 209); the R42 rows after migrate 17, 68 and 61, none invalid; `all automated steps ran: nothing by hand` (08:23:25Z); torn down 08:23:36Z (teardown exit 0; no cpt-r42-rh-* container or network left, images kept). The run's folder /home/claude/cpt-r42-20261205/rehearsal-44653d9de10b (logs/rehearsal.log sha256 7abd7b90aa81d47d, harness/logs/rh.log sha256 a6d9261e76091fe4), its console /home/claude/cpt-r42-20261205/rehearsal-44653d9de10b-20261207T081921Z.log (sha256 0d6af823f5f13725) and rehearsal-44653d9de10b-teardown.log (sha256 7ad98e9b5797de38); run with rehearsal_r42.sh b5a85ca0db660513 and rehearsal_harness_r42.py 61438f9dee641352, PACKAGE-NOTES.md's, unchanged since 08:11:20Z; D742; its switch-back to release 4.1 with the dictation tables and a dictation row present:
`back: 7 gate(s) passed, 0 failed` (08:22:25Z) - `GATE PASS X4` (08:22:06Z: the close answered, the newest encounter's round and code job failed under ICD-10 checker, icd10_failed 1; its verdict line in logs/rehearsal.log), `GATE PASS modes back` (08:22:23Z: both containers Dictation's three settings, CPT_STUDIO_DICTATION=on, no speech or note mode, path or bind), `GATE PASS document x4 as a (customer-2026-12-03): 200 failed` (08:22:24Z: the document read 200), `GATE PASS dictation tables during-back: 17 1 5` (08:22:24Z: the seventeen tables, the dictation row and the five access rows kept), `GATE PASS dictation gate during-back` (08:22:25Z: /dictation/ 404 as the signed-in owner), `GATE PASS dispose condition gastroenterology` (08:22:25Z: r0 340f7c4cadce without Dictation, r1 read with it, dictation rows 1) and `GATE PASS no billing during-back: 0 billing row(s)` (08:22:25Z); the load line b, `load b: 111 200` (08:22:22Z: 111 samples, every one 200) - release 4.1 serving through release 4.2's stage beside the dictation tables and rows (harness/logs/rh.log and logs/rehearsal.log of /home/claude/cpt-r42-20261205/rehearsal-44653d9de10b). The paid checks (PAID-CHECKS.md, on a test copy of the revision): at the revision 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 only r42-pair-5 and r42-pair-7 ran (D702's reason, D734), each with --speech-key placed --cap-usd 33.75 (ledger/44653d9de10b/LEDGER.jsonl lines 1 and 2): r42-pair-5 FAILED, judged document (its JUDGMENT.md, D743), $1.50982268 - V12C passed (dictation $0.1890 of its $3 with one write_note send, coding $0.4539) and N13A failed on one critical fact's unit word dropped by the speech engine, its number heard right (dictation $0.3004, coding $0.5666; signed and coded); r42-pair-7 PASSED (D744), accepted after the hand reads PAID-CHECKS.md requires (D745), $2.11272712 - C17B (dictation $0.3100, coding $0.6852) and R16A (dictation $0.5390, coding $0.5785) passed; every note answer at the revision written on its first send (one write_note run a dictation in the copy's DOWN-RECORDS-20261207T083550Z.json: no write again was needed); at D700's b004bcad46836ecf3d6a6048e7370e85a841dbe3 (ledger/b004bcad4683/LEDGER.jsonl line 1): r42-pair-5 FAILED, judged class-rule (D720), $0.24109912 - V12C's note answered EMPTY twice, its first answer and D700's write again; N13A never ran - and r42-pair-7 not run; at 1fa49bb3bd89fd6bbe584d055626b4982d25596b (D694 to D700; ledger/1fa49bb3bd89/LEDGER.jsonl lines 1 to 5): r42-pair-2 FAILED, judged document (D695: one sound-alike word in S08C; S04B never ran), $1.34000312; r42-pair-3 FAILED, judged check (D696: the harness's click policy at S04A-N; S01B-N never ran), $1.06915512; r42-pair-5 FAILED, judged document (D699: V12C's EMPTY note; N13A never ran), $0.14903512; r42-pair-6 PASSED (P15C and B14B), $1.68631823; r42-pair-7 FAILED, judged class-rule (D700: C17B's EMPTY note; R16A never ran), $0.16305334 - r42-pair-2, r42-pair-3 and r42-pair-6 standing at 1fa49bb3 for the non-empty path neither D700 nor D734 changes; no pair killed, $0 held, no run of unknown cost and no send without records on any ledger line (the ledgers under /home/claude/dictation-studio-20261126/e2e/ledger/). The
AI-voice campaign's results, the evidence the owner watches (D688, D689: per dictation the specialty, note type and
voice, the words' accuracy, the note's facts kept and anything it added, how the table-shaped values came out, the line
check, the signature and both files, the coding hand-off, time and cost - no clinical text): at the revision 44653d9de (harness ledger 44653d9de10b; D743, D744, D745; every value from each pair's `read`, REPORT.md and each dictation's *-score.json and *-seen.json - counts only): r42-pair-5 FAILED, judged document (D743) - V12C (vascular-surgery-vein, vein.duplex@2, voice C, 82.7 s in 6 pieces): WER 0.00% (0 of 167), 0 critical facts heard wrong; ONE write_note send, written in full, 27 of 27 facts, 15 sentences all supported, its measured values each kept; signed; PDF and DOCX 200; coded, needs_review; note 30 s, coding 90 s; dictation $0.1890, coding $0.4539. N13A (neurosurgery, neuro.office_visit@2, voice A, 135.4 s in 10 pieces): WER 1.51% (5 of 331), 1 critical fact heard wrong - the speech engine dropped one unit word after a correctly heard number, which the writer rightly did not add; ONE write_note send, 52 of 53 facts, 24 sentences all supported; the lead's hand reads: no spine level outside the script's, the self-corrected level absent as it should be, no sentence kept as the writer's own or edited; one line check; signed; PDF and DOCX 200; coded, needs_review; note 46 s, coding 120 s; dictation $0.3004, coding $0.5666. r42-pair-7 PASSED (D744, D745) - C17B (general.consultation@2 in gastroenterology, with the specialty check; voice B, 77.9 s in 6 pieces): WER 5.56% (9 of 162: every error one of four unit phrases the speech engine wrote as its abbreviation; every number heard right), 0 critical facts heard wrong; ONE write_note send, 26 of 26 facts, 19 sentences all supported; the lead's hand reads: each lab value with its own analyte and its own unit, the self-corrected slip absent, the follow-up's time word as said; two line checks; signed; PDF and DOCX 200; coded, awaiting_answer (the coder asked a question); note 50 s, coding 135 s; dictation $0.3100, coding $0.6852. R16A (orthopedic-surgery, ortho.arthroscopy@2, voice A, 139.1 s in 10 pieces): WER 0.00% (0 of 329), 0 critical facts heard wrong; ONE write_note send, 36 of 36 facts, 33 sentences all supported; the lead's hand reads: each of six surfaces its own grade in its own sentence, the self-corrected grade slip absent, the dictated side 6 of 6 and the other side 0, no swap, no changed site; one line check; signed; PDF and DOCX 200; coded, needs_review; note 96 s, coding 120 s; dictation $0.5390, coding $0.5785. No answer at the revision was EMPTY, so no dictation.note_empty_retry row and no text-form send occurred in the paid pairs; the text form is proven by the lab (7 of 7 read by the strict reader) and the suite. Before it: at 1fa49bb3 r42-pair-6 passed (P15C general.postoperative, B14B bariatric.sleeve_gastrectomy), r42-pair-2 stopped at S08C on a sound-alike word (document, D695), r42-pair-3 at S04A-N on the harness's click policy (check, D696), r42-pair-5 and r42-pair-7 on EMPTY notes (D699 document, D700 class-rule); at b004bcad r42-pair-5 stopped at V12C answered EMPTY by its first send and by the automatic write again (class-rule, D720: the reason for D734) and r42-pair-7 was not run; at 45eaff9d pair-1 passed (O11A, S01A; D656). The lab (D724 to D734; 52 paid sends on made-up dictations at b004bcad, outside the harness's ledger, $11.053216): EMPTY answers on three note types, clustered in time; two instruction fixes and higher efforts (xhigh, max) refuted; without the output format 16 of 16 wrote the full note; the shipped text form 7 of 7 read by the strict reader.
Dictation v1 makes no table sections (DS-D-17, dictation/library.py:159-183): a table-shaped dictation is written as
the template's lines, and the campaign measures whether every value is kept. The
package's tests: `16 of 16 tests exited 0; 1309 of 1309 checks passed` (summary sha256 6d2839a38dd3d659) - the lead's run after the D759 repair and its two review rounds, the revision compared 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 in /opt/meddoc-pro/.worktrees/cpt-r42-suite-20261207, 2026-12-07T14:15:02Z to 14:22:31Z (summary /home/claude/cpt-r42-20261205/release/scratch/test-work-20261207T141502Z/summary.txt): compare 42, baseline 13, baseline_diff 30, pre_app 88, act 428, post_check 108, live_check 36, walk_check 36, key_check 40, log_readers 29, rehearsal 157, phase 12, paid_checks 126, flat_credentials 13, lists 49 and docs 102 checks, each test exit 0 and every check passed; the mutation proofs: the whole batch at the package before the repair, 176 of 176 caught (scratch/mutants-20261207T082841Z, 08:28Z to 10:25Z), and at the repaired package every mutant of a changed file or judged by tests/t_pre_app_r42.py or tests/t_docs_r42.py - the round-state gate's sixteen, PR1 to PR16, among them - 45 of 45 caught, the mutated scripts unchanged (scratch/fix-d759/mutants-sel-134654, 13:46Z to 13:51Z) - at the package of 13:46Z, before review round 2's RUNBOOK-r42.md edits (14:13:51Z), so every mutant judged by tests/t_docs_r42.py or of RUNBOOK-r42.md ran again at the final package: 22 of 22 caught, the mutated files unchanged (scratch/fix-d759/mutants-docs-153934, 15:39Z to 15:42Z); before it two runs of the repaired package that did not pass, each for a cause outside the repair - test-work-20261207T130048Z, 1287 of 1289 (the docs test: two __pycache__ files the lead's syntax check wrote, and the review's mode lock; D760, D761) and test-work-20261207T133618Z, 1308 of 1309 (the docs test: a new 11.6 reference not yet classified; D762) - and the first declaration's run (test-work-20261207T081142Z, 1266 of 1266, b73cc9c47d778a16) and the earlier re-points' (TESTS.md); the package unchanged since the run began (no file of PACKAGE-NOTES.md's sha256 list modified after 14:15:02Z, read at this fill) (tests/run_tests.sh 44653d9de10b4509b3cfdd25dfc1c0e489ebec35). The gates on the revision (RUNBOOK-r42.md
item 2): the final full suite on the revision's tree (the run to cite: tools/full_suite_tree.sh on the WHOLE revision's tree (git archive of 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 at /home/claude/s42; CPT_TEST_PY the app's venv /home/claude/cpt-r1-20261124/venv-r1, cryptography 50.0.1, Django 5.2.17, pypdf 6.21.4), 2026-12-07T09:57:48Z to 11:04:40Z (/home/claude/s42out/full-suite.log and out/summary.txt): check exit 0; migrations exit 0; django-v1 exit 0, Ran 4221 tests, OK (skipped=8) - every tests/test_*.py module, one process each; verification exit 0, Ran 49, OK; node app.test exit 0, # pass 299 # fail 0; ops Ran 1481 with 1 failure and 5 errors and the walk 175 of 176 - every one of the seven on the COPY, not the product: five ops tests and walk test 63 run `git rev-parse HEAD` on the tree and an archive copy is no repository, and ops test_bench.BenchTabPaintTests measured a paint at 339.3 against its 340 floor under the gate's full load; each RE-RUN GREEN in a clean detached checkout of the revision, /opt/meddoc-pro/.worktrees/cpt-r42-suite-20261207 (HEAD 44653d9de, status clean before and after; the same environment): test_install_admin_host Ran 62 OK, test_install_dictation_records Ran 15 OK, test_install_r1_repair Ran 80 OK, test_install_release4 Ran 44 OK (10:54:48Z to 10:55:21Z), test_bench Ran 126 OK alone (10:55:31Z to 10:57:20Z, load 0.61), ops/test_walk.cjs # tests 176 # pass 176 (11:04:37Z to 11:13:17Z; /home/claude/s42out/rerun/). Two earlier runs are VOID and named: the first (09:12:32Z to 09:30:47Z) ran under a venv without the cryptography package (D752); the second (09:31:13Z, stopped at 09:59Z) ran cpt-studio/ alone at a path too long for the converter's socket and without scripts/ and front/ (D753)); the walk's browser tests among it
(ops/test_walk.cjs with Playwright in the clean detached checkout of the revision (/opt/meddoc-pro/.worktrees/cpt-r42-suite-20261207, HEAD 44653d9de10b4509b3cfdd25dfc1c0e489ebec35), 2026-12-07T11:04:37Z to 11:13:17Z: exit 0, `# tests 176 # pass 176 # fail 0 # cancelled 0 # skipped 0 # todo 0` (/home/claude/s42out/rerun/node-test_walk.log); in the full run on the archive copy 175 of 176, its test 63 reading `git rev-parse HEAD` on a copy that is no repository (SUITE_RESULT)); the revision's runs - CI, cpt-studio and secrets-scan - by full SHA and by branch (read 2026-12-07T09:12:49Z by full SHA (`gh run list --commit 44653d9de10b4509b3cfdd25dfc1c0e489ebec35`) and by branch main filtered to that SHA, both views identical (/home/claude/cpt-r42-20261205/release/act/r42-act/ci-citation-20261207T091249Z.txt): cpt-studio (push) completed/success, run 47776679364, attempt 1 (2026-12-07T08:01:48Z to 08:42:16Z); CI (push) completed/success, run 47776679374, attempt 1 (08:01:48Z to 08:24:50Z); secrets-scan (push) completed/success, run 47776679305, attempt 1 (08:01:48Z to 08:02:14Z) - no failed attempt; PR #1565's head e96b76578a5b7bcbd39ed581c0206855537e7abf on the identical tree (f59015a9d950fd0dbfd544e664a10c78820402f7): CI 47768902345, secrets-scan 47768902341 and cpt-studio 47768902373, each pull_request completed/success, attempt 1; an
attempt that failed named beside the attempt cited, never left out - D686's rule, from main's cpt-studio 47612231711 on
the earlier revision 1fa49bb3, whose attempt 1 failed one race test and was re-run once: both attempts named).
The owner told, in two messages: (1) 2026-12-07T14:24:07Z (D762), the last message of the lead's turn (session
b2984a7a-23d8-4d4d-b0d7-db36c615c053's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/b2984a7a-23d8-4d4d-b0d7-db36c615c053.jsonl
line 57832, 4159 characters, sha256 8546818715007ee4dcfbb4b4b6ecb87f0609ebb252fba02a4caca5f3821b9568; the owner's reply
next, line 57834): why a second window (the first stopped itself before the switch-over on an out-of-date check -
fixed, tested and reviewed in two rounds, nothing else in the release changed); when (the window and the stay-off
below, under The window, in UTC and Pacific with their weekday and date, about 5 minutes for the switch and about 30 for the checks after
it, the site online, the daily maintenance at about 19:09 UTC well after the window); the stay-off as no use at all,
and why (a change after item 8's reading costs the window; one between the switch and the after-checks stops them for
good and leaves a switch-back to decide); what installs (Dictation Studio switched on in the five practices during the
window; a person who may dictate - an owner or reviewer who is a person - records, transcribes, reads the note, signs
it and hands it to coding; never the GI review agent); the live sends under his go (ElevenLabs speech-to-text, Fable
for the note, his keys); synthetic patients only, each dictation attested by its own doctor; at most $3 of speech and
note sends a dictation, two at once, 15 minutes each; each signed note of a coded type coded on his Anthropic account
($0.60 to $0.83 told as measured - pair-1's at 45eaff9d, corrected in (2) to the revision's $0.45 to $0.69 - $25 a
document revision, about $28 a dictation at worst, nothing capping the total with
billing off); an EMPTY note written again once, by itself, in another answer form, inside the $3 (D700: the house
rule's one exception, the lead's decision, told as undone by one revert - corrected in (2): two; the shipped form 7 of 7 in the lab); no vendor copy
deleted without his go; before any real patient the ElevenLabs enterprise contract with a BAA and Zero Retention and a
separate Anthropic HIPAA organization, neither in place, lifting synthetic-only his; Data use off and the key narrowed
recommended, not a gate; tables written as lines; the campaign's results, counts only, and the note types its pairs
passed; the paid checks finished at $26.40 of the $45 cap, the speech key copied into the test copy alone; the
switch-back and its limits (release 4.1 again, Dictation gone from every practice, a dictation in progress stopping, the
tables and the speech copy kept, deleting them his; a refused switch-back's reconcile his on admin.quillmd.com, told
in one line); nothing asked of him, and the one-line told message when it is finished. (2) 2026-12-07T15:41:43Z (transcript line 58417, 1575 characters, sha256 46c628fc1bf573fc96171a71dd49ae31b24ca4460d13bdcca8f1867a043e5497) (D765), the last message of
its turn: two corrections of (1) - undoing the EMPTY note's write again takes two reverts, #1565's then #1564's, not
one (D750), and the exception is his to object to; the coding measured at the revision $0.45 to $0.69 a note, as the
morning's message told ($0.60 to $0.83 was pair-1's, D656) - and the words of item 5 that (1) left out: the write
again once per attempt, only in a note type the answer fits, both sends counted inside the $3, its answer held to the
same checks (an unreadable one shown as such, a rare empty one as before); a note of another specialty's type
specialty-checked first, three paid reads outside the $25; a letter never coded; the rehearsal's result and its
switch-back's (each PASS); the test copy's copy of his speech key removed by down, its removal read back; the note
types never voice-tested (most of each specialty's, general.procedure and general.letter); the cap raised from $35 to
$45 under his own go (D736, D739). Not told, of item 5's words: none left. Release 4.2's first declaration
was told in three messages that morning (D746, D748, D751; its version of this file records them). Nothing of this act is asked of him, a dictation least of all (D689: he
does not dictate, D688; he watches the feature through the campaign's results, CAMPAIGN_RESULTS above). Anything else:
this declaration is not committed.

## Baseline (read-only, `read_at 2026-12-07T15:16:31Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r42.sh are binding)

baseline_r42.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r42.sh, baseline_diff_r42.sh and
post_check_r42.sh hold the declared baseline file to this block byte for byte):

    read_at 2026-12-07T15:16:31Z
    transaction_read_only on
    encounters 229
    revisions 230
    source_files 223
    contexts 106
    routing_runs 116
    provider_runs 607
    provider_runs_sent 571
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 2893
    reports 209
    jobs 812
    jobs_active 0
    users 16
    memberships 14
    workspaces 5
    login_attempts 222
    reference_sources 9
    reference_facts 81516
    studio_migrations 31
    studio_migration_last 0031_codinground_specialty_check
    studio_providerexchange 264
    studio_toolcall 173
    studio_findingconfirmation 0
    studio_passagesource 3
    studio_referencepassage 62
    studio_memberanswer 29
    studio_memberanswerrevocation 6
    studio_operatorgrant 2
    studio_operatorrevocation 1
    studio_workerbeat 1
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
    run_participant anthropic coding_checker succeeded 158
    run_participant anthropic coding_reader succeeded 158
    run_participant anthropic interpretation succeeded 3
    run_participant anthropic specialty_pages succeeded 2
    run_participant anthropic specialty_text succeeded 2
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
    encounter_state awaiting_answer 8
    encounter_state extraction_failed 1
    encounter_state needs_clarification 47
    encounter_state needs_review 7
    encounter_state no_codes 4
    encounter_state other_specialty 1
    encounter_state ready 119
    encounter_state ready_for_review 8
    encounter_state reviewed 34
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 158
    run anthropic coding_reader succeeded t f 158
    run anthropic interpretation succeeded t f 3
    run anthropic specialty_pages succeeded t f 2
    run anthropic specialty_text succeeded t f 2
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
    job code failed 1
    job code succeeded 158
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
    last_audit export.created 2026-12-06T01:45:23Z 135068
    account amir human t owner t
    account demo-reviewer human t reviewer t
    account kasra human t owner t
    account ops-agent agent t  
    account owner human t owner t
    account owner-bariatrics human t owner t
    account owner-neuro human t owner t
    account owner-ortho human t owner t
    account owner-vein human t owner t
    account platform-operator human t  
    account ramtin human t owner t
    account review-agent agent t reviewer t
    account review-agent-bariatrics agent t reviewer t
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
    current_context_by_version none 141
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
    studio_codinground 159
    studio_codinganswer 21
    studio_codedecision 30
    studio_exportartifact 20
    jobs_code failed 1
    jobs_code succeeded 158
    runs_coding coding_checker succeeded 158
    runs_coding coding_reader succeeded 158
    interpreter_holds_standing 0
    categories 5
    category bariatrics-weight-loss fable-coding@1 present
    category gastroenterology gi-profiles@3 present
    category neurosurgery fable-coding@1 present
    category orthopedic-surgery fable-coding@1 present
    category vascular-surgery-vein fable-coding@1 present
    workspace bariatrics-weight-loss Bariatrics_(weight_loss) present
    workspace gastroenterology Gastroenterology present
    workspace neurosurgery Neurosurgery present
    workspace orthopedic-surgery Orthopedic_Surgery present
    workspace vascular-surgery-vein Vascular_surgery_(vein) present
    member amir gastroenterology Gastroenterology owner t
    member demo-reviewer gastroenterology Gastroenterology reviewer t
    member kasra gastroenterology Gastroenterology owner t
    member owner gastroenterology Gastroenterology owner t
    member owner-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) owner t
    member owner-neuro neurosurgery Neurosurgery owner t
    member owner-ortho orthopedic-surgery Orthopedic_Surgery owner t
    member owner-vein vascular-surgery-vein Vascular_surgery_(vein) owner t
    member ramtin gastroenterology Gastroenterology owner t
    member review-agent gastroenterology Gastroenterology reviewer t
    member review-agent-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) reviewer t
    member review-agent-neuro neurosurgery Neurosurgery reviewer t
    member review-agent-ortho orthopedic-surgery Orthopedic_Surgery reviewer t
    member review-agent-vein vascular-surgery-vein Vascular_surgery_(vein) reviewer t
    password_hashes_digest 1099bd90aaaa4fb9e61a00810d81f19faf75ad1767bd61cca1d7aede9edc9b19
    operator_grant ops-agent ended
    operator_grant platform-operator standing
    audit_event account.provisioned 11
    audit_event answers.recorded 19
    audit_event assessment.created 186
    audit_event assessment.recompute_queued 12
    audit_event assessment.refreshed 20
    audit_event coding.round_done 158
    audit_event coding.round_failed 1
    audit_event coding.round_queued 159
    audit_event context.changed 17
    audit_event decision.recorded 93
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 229
    audit_event export.created 20
    audit_event member.password_changed 2
    audit_event operator.member_added 3
    audit_event operator.password_reset 2
    audit_event operator.viewed 134
    audit_event pipeline.resumed 8
    audit_event pipeline.stopped 8
    audit_event provider.counting 296
    audit_event provider.finished 571
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 571
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    audit_event specialty.checked 2
    sessions 0
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 802
    r1_table studio_accessrecordrepeat 27
    r1_table studio_securityevent 37
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 11
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 0
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870912 shm 134217728
    encounters_coded 140
    encounters_round_state_outside_eight 1
    jobs_code_active 0
    table_rows studio_encounter 229
    table_rows studio_providerrun 607
    table_rows studio_codinground 159
    table_rows studio_accessrecord 802
    table_bytes studio_encounter 286720
    table_bytes studio_providerrun 16719872
    table_bytes studio_codinground 2121728
    table_bytes studio_accessrecord 1097728
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-06T19:09:02Z
    last_maintenance_weekly 2026-12-02T19:04:38Z
    web_db_connections 4
    web_db_connection_ages 779,475,323,48
    table_rows studio_codinganswer 21
    table_rows studio_user 16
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
    r41_column_set studio_workspace.added_specialties 0
    r41_column_set studio_codinground.specialty_check 2
    r41_password_others 34c90021ddc343e041aef92c87869258eed215fefdf467b064a552783c6fd1f5
    r41_password_set owner-vein usable
    r41_password_set review-agent-vein usable
    r41_password_set owner-bariatrics usable
    r41_password_set review-agent-bariatrics usable
    r41_password_change owner-vein t
    r41_password_change review-agent-vein f
    r41_password_change owner-bariatrics t
    r41_password_change review-agent-bariatrics f
    r42_migrations dictation 0
    r42_migration_last dictation none
    r42_table dictation_audiosegment absent
    r42_table dictation_dictation absent
    r42_table dictation_dictationaccess absent
    r42_table dictation_dictationhold absent
    r42_table dictation_dictationholdrelease absent
    r42_table dictation_dictationjob absent
    r42_table dictation_dictationlink absent
    r42_table dictation_dictationrun absent
    r42_table dictation_notedecision absent
    r42_table dictation_notedraft absent
    r42_table dictation_noteedit absent
    r42_table dictation_notefile absent
    r42_table dictation_notesignature absent
    r42_table dictation_printname absent
    r42_table dictation_transcriptversion absent
    r42_table dictation_vendorcopydeletion absent
    r42_table dictation_vendorcopydeletiondone absent
    r42_content_types dictation 0
    r42_permissions dictation 0
    r42_workspace_id bariatrics-weight-loss 187a392d-29a7-4852-850d-16b61a2eba13
    r42_workspace_id gastroenterology ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8
    r42_workspace_id neurosurgery c19e918c-e640-4a8d-b11a-c27723bc861d
    r42_workspace_id orthopedic-surgery 49680997-2a2e-450b-8140-5109105f95bc
    r42_workspace_id vascular-surgery-vein a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d
    r42_access bariatrics-weight-loss none
    r42_access gastroenterology none
    r42_access neurosurgery none
    r42_access orthopedic-surgery none
    r42_access vascular-surgery-vein none
    r42_security_events dictation.sweep 0
    r42_security_events dictation.access_set 0
    r42_app_role_super cptstudio t
    r42_indexes dictation 0
    r42_indexes_invalid dictation 0
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-11-26T06:48:03.550463829Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r42.sh holds it before app
and post_check_r42.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:44653d9de10b again (the
  first window's build, from its cache: the same tag); converter keeps the revision's converter the first window started
  (its receipt converter-20261207T123552253660Z.json, healthy by 12:35:52Z), or replaces it with the same image.
- secrets: no row; /etc/cpt-studio/speech-elevenlabs-credentials.env present as the first window's secrets created it
  (its receipt secrets-20261207T123449921131Z.json, 12:34:46Z to 12:34:49Z), 10150:10150 0400, from D545's source (ELEVENLABS_API_KEY alone, its bytes never read outside the
  installer's helper), byte-equal to it; the coder's copy /etc/cpt-studio/anthropic-credentials.env present as it stands
  (coding_secrets: present); app.env and db.env as they stand; the receipt's speech_credentials present and
  coding_credentials present, key names only (review round 2 of the D759 repair, L8-2).
- cert: no row; the lineage kept unless due (2027-02-21T18:19:31Z (release 3.2's declaration:486-487; cert-20261123T191752916593Z-01-certbot.log:6) read before the act), its receipt of this revision.
- https-vhost: no row; quillmd-cpt holds STAGE_9151 since the first window's https-vhost (its receipt, 12:36:18Z to 12:36:23Z, from
  release 4.1's stage 57e1bec0fd2260da): re-verified, no reload (its receipt already_installed true, replaced null), the
  co-tenants' answers unchanged (L8-2).
- baseline_diff_r42.sh runs before secrets (it compares exactly, with no deltas, and reads the database container's line
  against this declaration's): act_r42.sh refuses secrets and image unless its newest kept reading says BASELINE PASS
  under this declaration, made at most 900 s before.
- pre_app_r42.sh (not a phase): read-only; PRE-APP PASS - no encounter with a round in a state none of the revision's
  (state.LABELS, printed by the image: D759), pending exactly the six dictation migrations, the seventeen
  tables absent, the serving pair release 4.1's (its web on 127.0.0.1:9151), quillmd-cpt the declared STAGE_9151 and
  both declared stages the revision's own renders, the database container the declared one, no test copy (cptg-*)
  running, the reading equal to this Baseline (no row moved).
- app: migrate applies the six dictation migrations alone (one attempt); the web switched 9151 to 9150 blue/green, the
  worker replaced; every container started with the six feature settings, `CPT_STUDIO_BILLING=off`,
  `CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`, `CPT_STUDIO_DICTATION=on` and the other two settings, both Dictation modes live,
  both authority references the owner's ruling file and the speech key's path in the worker's layout
  (/run/cpt-studio/speech-elevenlabs-credentials.env, given to the web and the worker alike - the web gets the path,
  never the file); the speech key bound read-only into the worker alone, the coder's copy bound once into the worker;
  app's dictation grants 'nothing to grant' (the application's role is the bootstrap superuser: r42_app_role_super t);
  app's clinical counts equal the reading it ran on; its receipt names release 4.1's pair as the one it replaced and
  Dictation's settings and modes as given. About 2 s after S4 the new worker's dictation loop writes its own WorkerBeat
  row 'dictation' (dictation/worker.py LOOP_BEAT; studio.jobs.beat: one row per name), so studio_workerbeat goes from 1
  to 2; release 4.1's 'worker' row stays (release 4.2's package review round 1, finding 7).
- verify: read-only.
- the five access acts: one DictationAccess row 'on' and one dictation.access_set security event each, for its own
  practice's workspace; nothing else. billing-grant: none.

**Database deltas against the reading app ran on:**

    r42_migrations dictation 0 6
    r42_migration_last dictation none 0006_link
    r42_content_types dictation 0 17
    r42_permissions dictation 0 68
    r42_indexes dictation 0 61
    studio_workerbeat 1 2
    r42_table dictation_audiosegment absent 0
    r42_table dictation_dictation absent 0
    r42_table dictation_dictationaccess absent 5
    r42_table dictation_dictationhold absent 0
    r42_table dictation_dictationholdrelease absent 0
    r42_table dictation_dictationjob absent 0
    r42_table dictation_dictationlink absent 0
    r42_table dictation_dictationrun absent 0
    r42_table dictation_notedecision absent 0
    r42_table dictation_notedraft absent 0
    r42_table dictation_noteedit absent 0
    r42_table dictation_notefile absent 0
    r42_table dictation_notesignature absent 0
    r42_table dictation_printname absent 0
    r42_table dictation_transcriptversion absent 0
    r42_table dictation_vendorcopydeletion absent 0
    r42_table dictation_vendorcopydeletiondone absent 0
    r42_security_events dictation.access_set 0 5
    r42_access gastroenterology none on
    r42_access neurosurgery none on
    r42_access orthopedic-surgery none on
    r42_access vascular-surgery-vein none on
    r42_access bariatrics-weight-loss none on

The rows set aside (ordinary use and the daily maintenance, baseline_compare_r42.py's list, and dictation.sweep's count -
the worker's loop writes one each 30 s tick from app) are judged by kind, not by number; every other row of the reading
is unchanged, and the clinical counts - encounters, documents, rounds, runs, answers, members, accounts - identical.

## After the install: the live check (ordinary use, not a phase)

After post_check_r42.sh ends `post-check exit 0`: `live_check_r42.py --mode live` (GET, HEAD for the hashed static
files, and the GI agent's own sign-in and sign-out). Release 1 to 4's standing rows, as release 4.1's live check read
them: /health/ on cpt.quillmd.com and admin.quillmd.com, each 200 with the revision's digest, no release, no Server
version, HSTS; /ops/ signed out 404; /login/ 200, its csrf cookie Secure, Path=/, no Domain, and the AMA line; the
sign-in's session cookie Secure, HttpOnly, Path=/, no Domain; /api/session carrying release 3's diagnosis_acknowledgement
and release 4's billing, null; the page shell carrying /api/session's keys, this tree's app.js and billing.js by their
hashed names, each hashed file 200 and immutable, billing null and the AMA line; /api/billing and
/api/billing/activity.csv 404 {"error": "Not found."}; /ops/ and /ops/billing as the member 404; admin.quillmd.com's /
signed out 302 to /login/, its /login/ 200 with the AMA line and its fonts by this tree's hashed names, /ops/people 302
to the sign-in, /api/session 404. Dictation's rows, with every practice switched on: for a signed-out visitor and for the
GI practice's review agent - an automated account, which dictation/access.py's may_dictate refuses whatever the switches
say, so Dictation stays an unknown path to it with Dictation on - /dictation/, /dictation and /api/dictations each
answering exactly as /dictationx/, /dictationx and /api/dictationsx (404, the same body by sha256); the agent's shell
naming no Dictation link (dictationNav: shown only when on_for holds) and keeping Permissions-Policy `camera=(),
microphone=(), geolocation=()`; /api/session naming nothing of Dictation; sign-out, and the ended session refused (a
sign-in that set no session cookie is no pass). Release 4.1's own content is not carried, each named in PACKAGE-NOTES.md
"What was dropped, and why": the customer scan (ops/scan_customer.py) and its evidence rows, the three lists' shape, the
marker search, release 4's client 409, the GI walk document's release-3 keys, the vein walk, the stop document and the
Excel download. What the agent cannot see - a person's dictation, the page's own microphone policy - is measured on the
test copy by the AI-voice campaign (D689: the full walk, record to the hand-off to coding, on the revision's image built
as the installer builds it), never on live: no live dictation is made (the owner does not dictate, D688; the runbook's
live dictation step is marked NOT RUN and walk_check_r42.sh is kept, unrun; release 4.2's package review round 2,
finding 9). Then the owner is told, in one line, that the install's checks are finished but the first hour's reading
(The access log, below: until S3 + 1 h a 5xx of the new web, his and the members' requests among them, can still decide
the switch-back, a dictation in progress then stopping where it stands) - and that CPT Studio is his and the members'
to use (the runbook's told line after the live check; release 4.1's PKG-r3-3-4, restored by review round 2, finding 7).

## The access log, the hour before against the hour after

access_report_r42.sh act (S3 + 1 hour): every request by route template, the hour before the switch against the hour
after; Dictation's routes listed by their own templates (the revision's ROUTE_WORDS): in the hour after, no dictation
asked of anyone (D689): a 200 is a person's own use, read by hand; the agent's and every signed-out caller's 404. Any 5xx
of release 4.2's web in its first hour to a request but /health/ is STOP AND JUDGE: the lead decides switch-back or not
(Rollback per phase; access_report_r42.sh exits 1 on it).

## Must not change

Every clinical count; every account, membership, grant and password; billing's tables (none exist rows: billing off);
studio's migrations (0031 last); the six feature settings; the coder's credentials copy; release 4.1's image (kept for
the switch-back); the co-tenants' containers, ports and answers; the database container (no restart).

## Validation per phase

Each phase's receipt read before the next (receipt.py; act_r42.sh itself reads preflight's report of the speech key's
source before secrets and secrets' copies before image); app's availability record judged at verify; post_check_r42.sh
after the access acts, no sooner than ten minutes after app's S1 and S4; live_check_r42.py after its exit 0 (no live
dictation: D689); access_report_r42.sh at S3 + 1 hour; the act's report
(docs/deploy-reports/) naming every log and receipt by path.

## Rollback per phase, and its limits

- before app (secrets, image, converter, cert, https-vhost): the running pair is release 4.1's, which reads no speech key
  and no Dictation setting; the speech copy the first window's secrets wrote stays in /etc/cpt-studio, unread (deleting a key copy is
  the owner's decision, class d); quillmd-cpt holds R's stage for 9151 since the first window, whatever this act
  reaches, and it serves release 4.1's web unchanged (its Dictation location answers what 4.1 does for an unknown path)
  - no rollback needed; this act's https-vhost only re-verifies it, so a failed one wrote and restores nothing.
- app or after: `switch-back` to release 4.1's pair with the arguments switch-back takes for it (`--provider-mode
  disabled --coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`;
  release 4.1's app took no --provider-mode, its installer starting Corti disabled itself), with
  SWITCH_BACK_DECISION_FILE and a fresh preflight; before it, switchback_read_r42.sh `<until>` (release 4.1's two reads
  and Dictation's: the practices holding dictation rows, what passes its deletion date while switched back - no
  dictation sweep runs then - the unknown dictation runs and the unknown coding runs). Release 4.1's pair is started
  with this installer's Dictation settings (CPT_STUDIO_DICTATION=on among them: its tree reads none of the three, D683)
  and no Dictation mode, path or bind: Dictation goes dark - release 4.1 has no Dictation route - for every person, a
  dictation in progress stopping where it stands. The six migrations, their seventeen tables and every row in them stay
  (Django never unapplies on a switch-back; release 4.1 never reads them), the five access rows among them; the speech
  copy stays in /etc/cpt-studio, unbound; quillmd-cpt is rewritten by the switch-back (B5) from STAGE_9150 to STAGE_9151
  - the revision's own template rendered for 9151, the port release 4.1's web starts on (install.py switch_upstream
  renders the revision's template for both ports) - never to release 4.1's 57e1bec0fd2260da; its Dictation location
  answers what 4.1 answers for an unknown path; the switch-back receipt's
  details.switch.vhost_sha_before/vhost_sha_after record it (release 4.2's package review round 2, finding 4); the
  worker's dictation loop stops with R's worker. Limit: a dispose step on a practice holding dictation rows is refused
  while release 4.1 serves (dictation_dispose_problem).
- If switch-back refuses with "<n> encounter(s): unknown ...; nothing was started or stopped" (an unknown coding run on an
  encounter touched since app), release 4.2 serves until it is cleared: only an operator's reconcile clears it; the only
  standing operator is the owner's platform-operator account (password and passkey); the lead cannot reconcile and tries
  no other way; the owner is told in one line; the switch-back runs again on switchback_read_r42.sh's reads taken again
  and a new decision (RUNBOOK-r42.md item 12; PKG-r4-3-4).
- An app that does not end exit 0 (its -next, parked-worker or exit 124/137 layouts): no switch-back (it needs app's
  receipt); let nobody reload nginx and start no worker by hand; the database judged row by row first; then this
  revision's rollback-app by hand through the door: `(cd /opt/meddoc-pro/.worktrees/cpt-r42-act-20261207 &&
  RULED_ACT_MAX_SECS=9000 bash scripts/run-ruled-mutation.sh --declaration
  docs/foundation/mutations/20261207-cpt-studio-release-4-2-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
  rollback-app --revision 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 --receipts /home/claude/cpt-studio-install-20261023)` (act_r42.sh refuses
  rollback-app). Killed inside S3 with the vhost naming 9150, STAGE_9151 is put back first (through the root helper). The
  six dictation migrations and their seventeen tables stay applied. The act then ends, and the owner is told in one line.
- An access act that did not end exit 0 (its receipt read first; release 4.2's package review round 2, finding 1): one
  whose receipt reads details.exit 0 has switched its practice on, even with ok false (the RAM-folder wipe or a signal
  after the act: install.py raise_after_act) - it is never run again (act_r42.sh refuses its second run), and the next
  practice follows it, act_r42.sh naming that receipt in the next act's log. One whose command failed (details.exit
  non-zero) wrote nothing: the practices before it stay on, and it and the rest stay off; a second run happens only with
  RERUN_DECISION_FILE after a fresh preflight. One interrupted with no exit recorded, or whose run lasted the act's
  one-shot timeout with none recorded, is checked in the database (baseline_r42.sh's r42_access row of its practice,
  read-only) before any decision, act_r42.sh running neither it again nor the next practice. A practice switched on that
  must be switched off again is the installer's same act with `--access off`, under a declaration of its own.

## Known limits

- Any write between the reading app ran on and the post-check stops the post-check for good: a first sign-in's password
  change, a download, a decision, a coding, a Retry, and - in a practice already switched on - a dictation started or a
  print name set (dictation_dictation, dictation_printname and the dictation.* audit rows are declared 0). The live check
  and walk_check_r42.sh take only a passing post-check log, so they cannot then run: hence the stay-off of RUNBOOK-r42.md
  item 5 (release 4.1's PKG-r2-3-0, restored by review round 2, finding 6).
- The paid checks ran on a test copy of the revision, not on live; no live speech or note send is verified on live (D689:
  the live dictation is dropped, the owner does not dictate) - live verification is structural (the post-check, the live
  check and the access report), and the full walk is the AI-voice campaign on the test copy.
- The live check cannot see what a person sees: may_dictate refuses the agent.
- The post-check's member.list rule and its record equation read no row in the quiet window (release 4.2 runs no scan,
  and its live check, after the post-check, lists nothing): 0 = 0, a pass with nothing read. The access records'
  positive control on live is release 4.1's act's own (its scan's one member.list row, its record equation's `list
  1=1`: docs/deploy-reports/20261205-cpt-studio-340f7c4c-release-4-1-install-and-live-check.md), the member.list
  path unchanged since (studio/api.py and studio/models.py: `git diff --quiet 340f7c4c..44653d9de10b` 0; studio/read_audit.py
  gained Dictation's four view names alone) (release 4.2's package review round 2, finding 3).
- An admitted paid pair's coding is bounded by the copy's DOCUMENT_CEILING_USD alone, not by the programme's $45
  (D739, D688's $35 raised; PAID-CHECKS.md, "The money"; review round 2, finding 11).
- The campaign's scorer cannot see everything its scripts name (PAID-CHECKS.md, the pairs table): units it does not read
  (C17B's panel), a dose bound to another medicine inside one sentence (P15C), a spine level changed in a sentence that
  holds no critical fact (N13A), values swapped inside one sentence - each read by hand before a pair's pass is accepted
  into CAMPAIGN_RESULTS - and a value exchanged with another value the script says, or one of a fact's two mentions
  changed (N13A's vital signs and doses, B14B's ports and its fact 2: round 3b's review, finding 5), which at the
  revision, as at 1fa49bb3 and b004bcad, cannot reach a signed note (the words check names it in the transcript;
  keep_own is offered only for a sentence not found, which the harness deletes; a joined sentence stops the harness -
  D700 moved the review's fit reading into checks.misfit and checks.better_template, the same expressions, and changed
  no other check; D734 changes none) and is read by hand where a sentence was kept as the writer's own or edited
  (PAID-CHECKS.md, the conditional read).

## What is not claimed

That billing works (it is off); that Dictation is fit for a real patient (SYNTHETIC_ONLY holds; no BAA, Zero Retention
or separate HIPAA organization yet); that any specialty or note type beyond the pairs PAID_CHECKS_RESULT names writes a
right note - general.procedure and general.letter among them, which no pair of the order uses (a letter is never
coded and the harness cannot run one, D690), general.follow_up at this revision (paid-checked once, by pair-1 at
45eaff9d1114, D656), and every note type of the five specialties but those the order uses (round 3b's review,
finding 1) - nor any type whose dictation was never sent or did not pass (at 1fa49bb3 and b004bcad the pairs stopped before N13A's
neuro.office_visit and R16A's ortho.arthroscopy: D699, D700, D720; at the revision R16A passed and N13A failed on one word the speech engine dropped, judged document: D743); that a note holds a table (Dictation v1 makes none, DS-D-17: a table-shaped dictation is written as the
template's lines); that the write again fills every EMPTY note (it asks once per attempt, in the text form: its own
empty answer is shown as empty_note, D700 and D734 - the lab's 16 of 16 written and 7 of 7 read are measurements on made-up
dictations, not a promise); that release 4.1 after a switch-back behaves exactly as before (its limits are above).

## Stop conditions

Any refusal of act_r42.sh; a PRE-APP STOP; a non-200 sample in app's availability record (judged at verify, before any
access act); a post-check UNEXPECTED (or any exit but 0); a live check FAIL; a 5xx of the new web in its first hour
(access_report_r42.sh's STOP AND JUDGE): stop, judge, and decide the switch-back by the rollback above (release 4.1's
Stop conditions, restored by release 4.2's package review round 2, finding 6). A post-check UNEXPECTED whose every row
was written by a member's own use after app is judged by hand: its audit listing names a member, never an act - a
dictation started from the new link is one such use - and those rows are recorded by id; it is no switch-back by itself,
and the live check and the walk check are named in the act's report as not run under this declaration (release 4.1's
PKG-r2-3-0). A difference not in this declaration is the finding, whatever its explanation.

The owner objecting (RUNBOOK-r42.md item 5; his replies to this declaration's told message: 2026-12-07T15:06:12Z, verbatim: "No one is working with cpt tho you can isntall when ever you want"
- read as a statement that the stay-off holds already and a leave to install at any time,
not an objection to any told item; answered in one message, the last of its turn (2026-12-07T15:13:00Z, transcript line 57984, 390 characters, sha256 6572bed578d4334fd6a58639f794682be6b86d6d42dee08e0ca20e47c11ab24f), the told
times kept (the commit's and the merge commit's CI, not the stay-off, bound the act's start); none since, before this
commit; the first declaration's reply, 2026-12-07T08:46:42Z, "ISNTEAD OF 3 AM PACIFI C CAN YOU RUN RIGHT NOW?", as
its version records): an objection to a told item before this
commit - the act does not start under this declaration, his words recorded; after it, the act stops before the next phase
up to app; after app has started, app is not undone - no further access act runs (an objection naming a practice stops
that practice's act and every later one), the post-check's rows for the access acts not run are judged by hand, and it
opens the incident path, the lead deciding the switch-back before the live check (release 4.1's PKG-r1-0-13 and
PKG-r1-3-3, restored by review round 2, finding 6).

## The window

Monday 2026-12-07 16:30Z to 18:00Z (Monday 7 December 08:30 to 10:00 Pacific, PST; told at 2026-12-07T14:24:07Z, D762 -
release 4.2's second window: the first, 10:30Z to 13:30Z, ended before app, D759) (UTC and Pacific, each with its
weekday and date, told to the owner: RUNBOOK-r42.md item 5), placed away from the maintenance due times
(last_maintenance_daily 2026-12-06T19:09:02Z and last_maintenance_weekly 2026-12-02T19:04:38Z, the rows of the first
window's read-only readings - its pre-app reading of 2026-12-07T12:36:53Z,
/home/claude/cpt-r42-20261205/release/act/baseline-r42-pre-app-20261207T123651Z.txt - and read again at item 8): the
next daily about Monday 2026-12-07T19:09Z and the next weekly about Wednesday 2026-12-09T19:04Z, both away from the
window - its end 69 minutes before the next daily, app expected about 16:45Z; the owner and every member off CPT
Studio from Monday 2026-12-07 15:15Z (Monday 7 December 07:15 Pacific, PST; told at 2026-12-07T14:24:07Z, D762, as no
use at all - an upload, a coding, a Review again or Code it, an answer, a download or a password change: review round 1
of the D759 repair, L4-1; the owner's reply at 15:06:12Z: no one is working with CPT Studio) until told the install is
finished: any write between app and the post-check - a dictation started among them - stops the post-check for good,
and the live check takes only a passing post-check log (release 4.1's PKG-r1-0-9, PKG-r2-3-0 and PKG-r3-3-1, restored
by review round 2, finding 8).

The window's end: no changing phase up to app starts after it, a WAIT or a continuation included; the act then ends
under this declaration and a new declaration names another hour, told to him in a one-line message of its own, the last
of its turn; switch-back and rollback-app excepted. Once app has ended exit 0, the phases after it - verify and the five
access acts - are completed whatever the hour. Whatever ends the act without RUNBOOK-r42.md 11.12's line, the owner is
told in one line that CPT Studio is his and the members' to use again (RUNBOOK-r42.md item 12's last bullet).
