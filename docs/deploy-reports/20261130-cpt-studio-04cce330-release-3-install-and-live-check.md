# CPT Studio release 3 (2008ffddc946 to 04cce3303c02): the install of 2026-11-30 and the live check

Session `799ffbc5`, 2026-11-30. Owner directions recorded verbatim in
`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`: D458 (standing since release 2), D460
(install as soon as everything is ready) and D484 (start now, 19:39:20.498Z). Declaration
`docs/foundation/mutations/20261130-cpt-studio-release-3-install.md`: last commit 65d9e1d10a27 (17:43:43Z), merged in
#1544 as 9369420cfdac (18:08:41Z). Every phase ran through `scripts/run-ruled-mutation.sh` (`RULED_ACT_MAX_SECS` 9000,
the door's ceiling) from the clean act checkout `/opt/meddoc-pro/.worktrees/cpt-r3-act-20261130` (9369420cfdac); every
start came after the declaration's commit. Receipts: `/home/claude/cpt-studio-install-20261023/`. The act's logs and
readings: `/home/claude/cpt-r3-20261126/release/act/`; the window's evidence (the database's memory, the live check,
the post-check, the hour after): `/home/claude/cpt-r3-20261126/repair4/window/`; the lead's log:
`/home/claude/cpt-r2-20261125/lead/STATE.md`.

**Result: installed, verified and complete.** The site served throughout the switch (306 availability samples, all
200), nothing was deleted, the live check passed 45 of 45, the post-check ended exit 0 with 0 unexpected differences,
and release 3's web answered no 5xx in its first hour. **Two told figures were not met as told**, both below: the act
began 19 minutes before the declared hour, at the owner's word, and the coding pause took 7.9 s against "about 5
seconds".

## The revision

`04cce3303c025dc825cf7d06dbf56389241164dd`, the merge commit of #1542. Image cpt-studio:04cce3303c02 =
sha256:2aed78f1ad9d3d1518964e3ca6fd5cb0f11c3bfb725733c73c0ccc9dc6f60ea3; /health/ answers release_digest
`f6f6038930a525c5`, database ok. In force, as app's receipt, the web and the worker each name them:
`CPT_STUDIO_ICD10=on`, `CPT_STUDIO_AUTO_ANSWER=off` (the audit agent is installed off: its paid gates did not pass,
D-X-153), `CPT_STUDIO_ANSWER_EFFORT=high`, `CPT_STUDIO_FEATURE_SPECIALTIES=all`.

Citations:
- on the revision: CI 46316948662, cpt-studio 46316948635 (pip-audit among its steps), secrets-scan 46316948647, all
  success, read by commit (the full sha) and by branch at 16:56:19Z;
- on the declaration's merge commit 9369420cfdac: CI 46481061546, secrets-scan 46481061312, both success before the act
  (both views agreed at 18:40:14Z).

The final suite on the revision passed whole on its fourth run (15:33:51-15:47:15Z, release 3's quiet hold set; the
third run's one failure, a 20 ms list-timing budget missed by 0.97 ms under the suite's own eight workers, is named in
the lead's `suite-final3.cause`), the speed gate passed, and the browser gate passed 129 of 129 (D-X-150, D-X-163 (3)).

## Before the window: the database's swap limit

The owner's removal of VoiceAssist from this host (D482, 15:12:33-15:18:32Z) ran a host `systemctl daemon-reload`, and a
daemon-reload sets cpt-studio-db's memory.swap.max back to max (the container's own configuration stayed 512m/512m).
Release 3's pre-app check and the installer's verify require 0. It was restored under its own declaration
(`docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md`, committed 3b4cfc721 at 17:42:17Z) by the installer's
own in-place update, `docker update --memory 512m --memory-swap 512m cpt-studio-db`, through the ruled-act door at
17:42:26-17:42:32Z, exit 0: memory.swap.max max to 0; memory.max, StartedAt and HostConfig unchanged; no 5xx; the
baseline re-read at 17:42:53Z became the declared baseline.

## The hour

The declared and told window: Monday 2026-11-30 20:00 to 21:00 UTC, "one hour, never moved". **The act began at
19:41Z, 19 minutes early, at the owner's word**: at 19:39:20.498Z he wrote "why dont you strat rightnow?" (D484). The
daily maintenance had ended at 19:06:26Z and baseline_diff passed at 19:40:12Z. Every changing phase ran from 19:41:15Z
to 19:47:32Z, so the whole act and the post-check (to 19:53:44Z) ended before the told window opened. The gates after
the switch are timed from app's own receipt (S1, S3, S4), so none moved with the start. No other told figure depended
on the clock. The act took about 12.5 minutes from the first preflight to the post-check's end, against the declared
"about 14 minutes".

## Before the first phase

- Release 3's QUIET-HOLD set at 19:41Z (D-X-152).
- The database's memory before step a (D-X-162 (5)), 19:40:38Z: 58.44 MiB of 512 MiB (11.41%); memory.events low,
  high, max, oom, oom_kill and oom_group_kill all 0.
- The health check (`docs/preflight-reports/preflight-20261130T194049Z.md`): GO.
- The operator's reads in the act checkout (step b): all clean; baseline_diff BASELINE PASS at 19:41:07Z.

## The act, phase by phase (UTC, the receipts' own times)

| phase | ran | receipt summary |
|---|---|---|
| preflight | 19:41:15-19:41:21 | ok |
| image | 19:41:39-19:42:02 | built cpt-studio:04cce3303c02 = sha256:2aed78f1ad9d; the converter's self-test ok (a PDF of 10,121 bytes) |
| converter | 19:42:11-19:42:19 | replaced release 2's converter (sha256:42b745b6a5dc, 2008ffddc946), healthy |
| preflight (after converter) | 19:42:32-19:42:38 | ok |
| pre_app_r3.sh | 19:42:46 | PRE-APP PASS |
| app | 19:42:57-19:45:46 | web and worker on 04cce3303c02 (coding live); blue/green 9151 to 9150; S1 19:43:10.716, S2 19:43:13.189, S3 19:43:17.119, S4 19:43:21.119, S5 19:43:30.777, S6 19:45:43.350; 306 availability samples, 0 not 200 (digests seen d730927df8f953c8 then f6f6038930a525c5); install counts 102 encounters, 13 coded, 0 standing holds |
| icd10cm | 19:45:57-19:46:51 | the 3 pinned releases imported (294,775 rows: 224,317 valid codes, 70,458 headers); the read-back selects the pinned release for each of its 5 dates (2025-09-30 none, 2025-10-01 FY2026-October, 2026-04-01 FY2026-April, 2026-10-01 FY2027, 2027-10-01 none) |
| passages | 19:46:59-19:47:09 | already loaded from 3 files; nothing changed |
| license-note | 19:47:15-19:47:20 | no reference source holds the old note; nothing changed |
| verify | 19:47:26-19:47:32 | installed 04cce3303c02 verified; both hosts' ACME probes 200; TLS policy 2 findings (TLSv1.3 ChaCha20 on cpt.quillmd.com and admin.quillmd.com), recorded, never a stop (D27) |

**The coding pause** (S2 to S4) took 7.93 s. The declaration told "about 5 seconds when nothing is coding: 4.3 to 6.4 s
on this host's 17 blue/green app receipts that release 2 counted, 6.3 s at release 2's own install". Nothing was coding
(PRE-APP PASS: no job queued or running), so no document waited, but the figure is outside the told range and the next
release's declaration should say so.

## The live check (step f)

`live_check_r3.py` once, 19:47:47-19:47:48Z, as the synthetic agent account on the recorded walk document: 45 of 45
passed. It checks /health/ on both hosts (200, the revision's digest, no release named), no server version and HSTS;
the session cookies' flags; /api/session and the page shell with release 3's acknowledgement key; the hashed immutable
assets and fonts; the three lists in release 2's shape with their totals; the walk document with release 3's keys
(diagnoses, service_date_corrected, can_correct_date); an empty search; release 2's client answered 409 client_outdated
on a list and on the search; /ops/ 404 to a member; sign-out, and the ended session's replay 401; the console's routes
signed out. Evidence: `release/act/live-check-20261130` and `repair4/window/live-check.out`.

## The post-check (step g)

`post_check_r3.sh` at 19:53:39-19:53:44Z (S1 + 628 s, S4 + 618 s; app's receipt read first, S1 and S4 each carrying a
time): exit 0, **unexpected differences 0**, against `expected-deltas-20261130.txt` (sha256 a0693c1dbb17719d). The
expected deltas exactly:
- two indexes valid on their tables: icd10cm_code_prefix (studio_diagnosiscode), studio_run_round3
  (studio_providerrun);
- six columns present: studio_codinganswer.chosen_from_id and .replaces_found_id; studio_codinground.answer_result,
  .automatic_from_id, .diagnoses and .diagnosis_reference;
- release 3's indexes 0 to 22;
- six tables: studio_diagnosisrelease 3, studio_diagnosiscode 294,775, studio_foundanswer, studio_foundansweraction,
  studio_answerhold and studio_answerholdrelease each 0;
- the last migration 0021_r2_round_sweep to 0028_r3_run_lookups; the migrations 21 to 28.

Health ok on the revision's digest; co-tenants as expected; the ingress read back (stages 9150 3532f50c8f74 and 9151
57e1bec0fd22); release 1's controls and release 2's reads held; release 3's reads held (the four settings in app's
receipt, the web and the worker; the icd10cm receipt and its read-back); the web started at S1 (1 GiB with no swap, 128
pids), no restart, memory.events oom_kill 0; the worker started at S4, no restart, oom_kill 0; no security event since
the declared baseline but the scheduled maintenance's own and the three ICD-10-CM imports; the record equation and the
phases' order held.

**The D-X-93 rounds: none.** No round was coded with ICD-10 on between app's S1 (19:43:10.716Z) and the read-back's end
(19:46:51Z), as D-X-93 expects, so no round was coded again.

**The database's memory after step g** (D-X-162 (5)), 19:53:58Z: 168.2 MiB of 512 MiB (32.84%); memory.events low,
high, max, oom, oom_kill and oom_group_kill all 0. The declaration set no figure for this reading. It stayed under the
installer's DB_PEAK_SHARE (0.8 of 512 MiB, 409.6 MiB). The QUIET-HOLD was lifted at 19:53:59Z
(`QUIET-HOLD.lifted-20261130T195359Z`).

## The hour after (step h)

`access_report_r3.sh act` at 20:43:40-20:43:41Z, after the script was checked as declared: release 3's first hour from
S3 (19:43:17Z to 20:43:17Z), **5xx 0** to any request but /health/, on either host. The hour before S1 also had 0
(context only). Every request to /health/ was set aside: 313 after (5xx 0), 0 before. The script answered "none to
judge", exit 0. **No /health/ 5xx was listed, so none needed reading by hand.** The hour's requests on cpt.quillmd.com
were 364 (2xx 347, 3xx 8, 4xx 9, 5xx 0), the document view answered twice (200 both). On admin.quillmd.com the operator
console was used (a sign-in with its second factor, /ops/, /ops/people, one member added, a sign-out). Evidence:
`repair4/window/access-report.out` and `step-h.out`.

## The baseline read afterwards (step k)

`baseline_r3.sh` at 20:46:06Z, compared with the post-check's after reading (19:53:40Z). **The clinical counts are
equal**: encounters 102, coded 13, jobs 666 with none active, provider runs 313 (277 sent), and release 3's tables as
installed. It differs only in ordinary use:
- at 19:55:18Z the operator console added one member account (owner role, one practice): users 11 to 12, memberships
  9 to 10, one `operator.member_added` audit event (audit events +1), and the password-hash digest;
- two sign-in attempts, five access records, six rate windows;
- the one open session ended (sessions 1 to 0);
- the web's database connection ages.

## The owner's look (step i) and the opens reading (step j)

Not asked and not run: **"not asked: D458"**. The owner's D458 (2026-11-28T16:52:54.735Z), verbatim: "Do what ever you
need to do and dotn ask me question but make sure you not using a lot". This session's id
(799ffbc5-8ca9-43e1-aba9-1f7afcee640d) and that line were written to STATE.md at 19:54:13Z; no wake was set and no
message asked anything. **Step j was not run**: no question was asked, so there is no window of his to read.
access_report_r3.sh's opens reading stays in the package, unused at this install. His own word on release 3, whenever
it comes, is recorded verbatim with its time in STATE.md and DECISIONS.md.

## The package and its reviews

The package (`/home/claude/cpt-r3-20261126/release/`) was derived from release 2's. It was reviewed in rounds of four
lenses (truth, scripts, safety, owner), each finding re-tested. The last round's findings were decided by the lead
(`lead/R3-LEAD-DECISIONS-34.md`, D-X-148 to D-X-163) and applied by one repair with the document tests and their
mutants. act_r3.sh and post_check_r3.sh check each script against "The package as run" and refuse otherwise. None
refused, and step h's script was checked as declared before it ran. What was not rehearsed is listed in the
declaration's "What is not claimed".

## Rollback

Not needed. The switch-back to release 2's pair (cpt-studio:2008ffddc946, its image kept: sha256:42b745b6a5dc) stands
as declared, with D-X-163 (2)'s two recorded limits. A converter that stays unhealthy after app has no declared way
back, and after an S6 stop rollback-app also refuses. Either is met under a new declaration.

## Notes for the next release

- A host `systemctl daemon-reload`, from any tenant's unit change, sets cpt-studio-db's memory.swap.max back to max. The
  pre-app check catches it, and the restore is the installer's own in-place update under a ruled declaration, as here.
- The coding pause was 7.9 s here. A told figure should say "about 5 to 8 seconds".
- TLS 1.3 ChaCha20 on the shared listener is recorded again (D27).
- Release 3.1 (the AMA copyright line, D469, and a forced password change that goes on to the dashboard, D481) follows
  under its own declaration.
