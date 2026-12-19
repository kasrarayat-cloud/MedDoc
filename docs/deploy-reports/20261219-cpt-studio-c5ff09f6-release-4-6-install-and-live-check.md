# CPT Studio release 4.6 (24edd02775c0 to c5ff09f6387e): plain page words, the account hold, the common upload formats, 8 documents at once and the Ophthalmology (eyes) category installed live on 2026-12-19 - one window moved earlier, the eyes practice provisioned, the post-check exact, the live check 88 of 88 and the first hour

<!-- DRAFT for the lead to finish and commit. Written read-only from the declaration, DECISIONS.md D1136-D1145, the
receipts, the act's logs and the lead's consoles named in the last section. The access report section is the lead's.
Remove this comment at the commit. -->

**Outcome.** Release 4.6 and the Ophthalmology (eyes) category were installed together, under one declaration, in one
window on 2026-12-19. They bring:

- CPT Studio's page warnings in plain words: a picture page is "a scan or photo of a page", drawn text "its words are an
  image", and a document coded before the page checks says so (R46-6);
- an account refusal shown as what it is: a token count the account refuses holds coding for every practice and tells
  the member that coding is paused for the account, until an operator releases the hold with a note (R46-7);
- the common upload formats beside PDF, Word and text - an old Word file, RTF and OpenDocument text, and JPEG, PNG,
  HEIC/HEIF, TIFF and WebP photos and scans - each made into PDF pages before coding, its original kept as uploaded
  (R46-F; pillow-heif 1.9.0 added to the image);
- 8 documents coded at once instead of 4 (R46-C);
- the Ophthalmology (eyes) category and its practice, with the owner login owner-eyes and the review agent
  review-agent-eyes, and the specialty check naming the sixth specialty (the owner's D1120 and D1121).

The first four are PR #1583 (merged as `f70250d9`); the eyes category is PR #1584, whose merge is the revision.

It went through the ruled-act door, each phase's receipt read before the next. The blue/green switch ran from 9150 to
9151 at 20:36:54Z: 302 availability samples were taken during it, and none was other than 200. No migration ran ("No
migrations to apply."), as declared. The eyes provisioning made the 17 declared rows and no other, and every other
account's password hash is unchanged. Billing stayed off, Dictation stayed on with both modes live, and the clinical
counts did not move. The post-check ended exit 0 with 0 unexpected differences. The live check ran as packaged and passed
88 of 88: its document A was stopped before coding as not the eyes practice's, and its document B was coded. The install
made no AI call; the live check's two documents cost a few cents of provider money that its summary does not record.

**Nothing in the act departed from the declaration. Around it, five things did not go as planned**, each set out under
Deviations:

- the stay-off and the window moved earlier, to 19:30Z and 20:30-23:30Z, on the owner's own message;
- the before-told reading, which gives the maintenance times, was taken 2 min 13 s after the first told message rather
  than before it;
- item 8 passed on its second run, after three refusals of the lead's own making, none of which changed anything;
- the package's own tests ran 17 of 19: the two repoint tests' expectations are stale since M0 moved, a known limit
  recorded before the act;
- the eyes coverage paid test the owner ordered began its offline build before the act's last step, the access report at
  S3 + 1 h (D1144).

## The revision, the declaration and the citations

- **The revision** is `c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b`, the merge of PR #1584 (`feat/cpt-eyes-20261218`,
  final head `e02cd738f`) on `main` at 2026-12-19T11:49:11Z, through `scripts/merge-pr.sh` (D1136). Its parents are
  `f70250d9` - PR #1583's merge, release 4.6's four changes (`feat/cpt-r46-quote-check-20261218`) - and `e02cd738f`. Its
  tree `e2f79ee7` is the final head's and M0 `d8d7d9429`'s. From release 4.5's revision `24edd027` it changes 103 files
  (+11084 -685; 95 under cpt-studio/, 8 under docs/) in five first-parent merges, #1580 to #1584 (the declaration's
  DIFF_STAT). It was cited on `main` by full sha and by branch, both views agreeing (read at 13:58Z, D1138). Each of
  these runs ended `success`:
  - CI `50483697861` (11:49:15Z-12:13:54Z)
  - secrets-scan `50483697858`
  - cpt-studio `50483697880` (to 13:58:24Z)
- **The full suite** ran at M0 `d8d7d9429`, whose tree is the revision's, 07:08:23Z-11:47:54Z, rc 0: Django 259
  modules each exit 0, ops 1,504 tests OK, verification 56 OK, the node suites, the browser gate 12 of 12, and the CI
  script's own checks 20 PASS and 0 FAIL (the declaration's SUITE_RESULT and BROWSER_GATE; D1136). Its two HEIC tests
  skip locally for want of pillow-heif and ran in CI, which installs it.
- **The package's own tests** at the revision (18:50:40Z-18:57:32Z): 17 of 19 tests exit 0, 1,785 of 1,789 checks. The
  four failing checks are the two repoint tests' stale expectations (Deviations). The repairs R1-R4 were copied in at
  18:49:56Z; their mutation proofs are the declaration's PACKAGE_TESTS_RESULT.
- **The rehearsal of record** passed at the revision, 15:51Z-15:56:42Z: REHEARSAL PASS, 71 GATE PASS in the harness log
  and 0 GATE FAIL, its provisioning step among them (both eyes accounts created on the first run; the second made
  nothing), and every load sample 200; ACT_MINUTES 2, 68 s (`/home/claude/cpt-r46-20261218/rehearsal-1/RESULT.md`,
  sha256 `d297047b1cc60104`).
- **The release-candidate paid tests** passed and were carried to the revision with no new payment (D1132, D1136):
  release 4.6's eight probes, 8 of 8 EXACT at `c528635b` ($5.606728); the tall pictures, 4 of 4 at `c716db43`
  ($4.066368); and the eyes category at `210c604a4` ($3.224984: 3 of 4 EXACT, e1 differing on the shared section reader's
  false hold, judged a pass for the change, D1129-D1130) - $12.898080 in all (PAID_CHECKS_RESULT).
- **The held check** (19:04:20Z) read `possibly held: 4`: the 2026-11-29 QuillMD front page and the database swap-limit
  restores of 2026-11-30, 12-02 and 12-05, each judged NOT HELD for releases 4.3's and 4.4's reasons (D1140).
- **Before the act, the owner was told** in two messages, each one message and the last of its turn:
  - at 19:04:56Z: what installs, the first window and stay-off, the money, the live check's two made-up eye documents,
    and the switch-back's limits (`lead/OWNER-TOLD-20261219.md`);
  - at 19:22:30Z: the stay-off and the window moved earlier on his own message of 19:20:53Z, "if everythign is ready then
    run it if you dont have to wait unti l20 utc", and "Everything else in my earlier message stays the same."
    (`lead/OWNER-TOLD-2-20261219.md`).

  Item 8 counted that one reply. D1142 and D1143 record no other message of his before the act.
- **Item 8's reading** (`baseline_r46.sh`, read_at 19:30:42Z, exit 0, stderr empty) became the declaration's Baseline
  block. MAIN_DIFF reading 1 at 19:30:44Z read `diff rc` 0, EQUAL, with origin/main the revision. The dry pre-app (TAG
  `item8-dry-193041`, on the rehearsal's image) read PRE-APP PASS from 19:31:12Z. The declaration's pre-check read
  DECLARATION PRECHECK PASS, and its act-check DECLARATION ACT CHECKS PASS, for every phase and the switch-back under
  en_US.UTF-8 and C.
- **The declaration** is `docs/foundation/mutations/20261219-cpt-studio-release-4-6-install.md` (969 lines, sha256
  `26260b9ba71d0fbd`). It was committed as `c0c9206da4c7` at 19:31:51Z on `docs/cpt-r46-declaration-20261219` and
  pushed with a declared typecheck skip (D1141). PR #1585's runs, CI `50530255438` and secrets-scan `50530255319`, ended
  green on it. MAIN_DIFF reading 2 at 20:04:28Z read EQUAL, and `scripts/merge-pr.sh 1585` then merged it at 20:04:42Z as
  `2a9ff087c38e496d8e43633a38376e49351a6039` (parents the revision and `c0c9206d`; its whole diff from the revision is
  the declaration, +969). The merge commit's runs, CI `50533520715` (success, 20:27:09Z) and secrets-scan `50533520640`
  (success, 20:05:26Z), were read by full sha and by branch, the same in both (D1142): the citation was complete before
  the window opened. MAIN_DIFF reading 3 at 20:05:16Z, against the merge commit: EQUAL.
- **MAIN_DIFF** read five times, each `diff rc` 0 (EQUAL): at 15:57:49Z (the candidate against itself, an identity by
  design), at 19:30:19Z (item 8's first run), and readings 1 to 3 above.
- **The act checkout** is `/opt/meddoc-pro/.worktrees/cpt-r46-act-20261219`, detached at `2a9ff087`. Its declaration is
  byte for byte the committed one, and its two 0600 reader-made files are untracked: `DECLARED_BASELINE.txt`, byte for
  byte item 8's reading (sha256 `5255fe965c9e31d0`), and `EXPECTED.txt`, the 17 rows (sha256 `93e03b9edb774071`). Every
  receipt names its tree as head `2a9ff087`, `descendant-without-runtime-change`.

## The window (2026-12-19, opened 20:30:00Z)

At the opening:

- the QUIET-HOLD was set (`lead/QUIET-HOLD`, 0600: D1143);
- the preflight report is `docs/preflight-reports/preflight-20261219T203000Z.md` (report-only), FIX-AND-GO, written by
  hand because its grader refuses above 80% disk:
  - disk 82% used, 104G available (the one flag);
  - 26,865 MB of 32,082 MB available; swap 238 of 4,095 MB used; load 0.39 on 40 cores;
  - CPT Studio's web and converter healthy, its worker and database up 38 h;
  - the OOM check skipped, as dmesg needs sudo (the post-check read each new container's oom_kill 0 instead);
  - the co-tenants exit 0 (200/200/302/302/410).

From 20:30:10Z to 20:34:16Z the inert pass (`lead/inert_r46.sh --apply`) found 208,230 copies of the package's 55
script names. It made the 207,545 still readable mode 000 and verified 0 readable left. The release folder's own files
were untouched; its scratch/ was included.

At 20:34:23Z `baseline_diff_r46.sh` read BASELINE PASS: 398 rows exactly, the dictation sweep's row grown 34710 -> 34837,
and `r43_bulk_rate` 0 -> 0 (its reading sha256 `c02e4e8b6e3cb69b`). That was 30 s before image, inside its 900 s.

Each phase ran through `act_r46.sh` and the ruled-act door, under the declaration's commit `c0c9206da4c7` (19:31:51Z).
Every door banner shows its start after that commit, and every act log names the package as run exactly as the
declaration binds it. The times below are the door's 'starting at' and 'FINISHED at'; each receipt's own times sit
inside them. `pre_app_r46.sh`, read-only, ran on its own before app:

| phase | ran (the door) | exit | result | receipt |
|---|---|---|---|---|
| preflight | 20:34:34Z-20:34:45Z | 0 | baseline recorded; no blocking problem | `preflight-20261219T203440684644Z.json` |
| image | 20:34:53Z-20:35:39Z | 0 | built `cpt-studio:c5ff09f6387e` = `sha256:507327216412`; the pip layer built anew (16.9 s, not cached; pillow-heif 1.9.0 among its packages); the converter self-test ok | `image-20261219T203535356137Z.json` |
| converter | 20:35:46Z-20:35:57Z | 0 | the converter on `sha256:507327216412`, no network; release 4.5's replaced | `converter-20261219T203555182430Z.json` |
| preflight (before-app) | 20:36:03Z-20:36:14Z | 0 | baseline recorded; no blocking problem | `preflight-20261219T203609230222Z.json` |
| pre_app_r46.sh (not through the door) | 20:36:22Z, its log's start (read_at 20:36:24Z) | PASS | PRE-APP PASS: 54 migrations applied on live and 54 on disk, pending none; last audit 156,395 s old | `act/pre-app-r46-c5ff09f6387e.log` |
| app | 20:36:33Z-20:39:29Z | 0 | migrate: no migrations to apply; the switch 9150 -> 9151 (applied 20:36:54.042Z, vhost `5939fd71...` -> `994705fe...`, https 200); 302 availability samples, 0 not 200; coding live at effort high, 8 documents at once and the 25-dollar document ceiling; billing off; Dictation's modes live | `app-20261219T203924060535Z.json` |
| verify | 20:39:42Z-20:39:53Z | 0 | installed c5ff09f6387e verified; co-tenants and app.quillmd.com unchanged; billing off; TLS policy 2 findings (D27) | `verify-20261219T203948605521Z.json` |
| provision-ophthalmology-eyes | 20:40:01Z-20:40:12Z | 0 | accounts owner-eyes created, review-agent-eyes created; require_password_change true, reset_passwords false | `provision-20261219T204008353889Z.json` |

The app phase's steps were S1 20:36:47.707Z, S2 20:36:51.198Z, S3 20:36:53.102Z, S4 20:36:57.021Z, S5 20:37:06.626Z
and S6 20:39:18.322Z. Its availability samples ran every 0.5 s from S1 to 20:39:18.312Z and saw two release digests,
release 4.5's `f63e6cade8cf4253` and the revision's `5f12856c3199bac5`. Release 4.5's web on 9150 drained in 130.9 s
(122 samples, no connection left). The receipt read 238 encounters, 149 coded, 0 unknown outcomes, 0 holds, no stage
stuck, and no state changed by the recompute (149 encounters, 89 kept). Its "1 item(s) for the owner" is the standing
report line "the tables of the Fable coding build already hold rows", as in releases 4.4's and 4.5's app receipts.

Verify read the converter healthy on the revision's image, the database's `memory.swap.max 0` and
`memory.max 536870912`, `/health/` naming the revision's digest `5f12856c3199bac5`, and both hosts answering 421 to a
mismatched name. Its two TLS findings are TLSv1.3 ChaCha20 accepted on cpt and admin, the same two as release 4.5's
verify.

The provisioning ran after verify, under the declaration app ran under, while `/health/` answered ok with the revision's
digest. R4's read-only count came first: "0 studio_user rows named owner-eyes or review-agent-eyes". The installer was
given `--by` the person running the act; the receipt, the audit row and the phase's act log and console carry that
name, and this report does not. The receipt names the two credential files by path, and neither was opened:

- the eyes owner's first password, root-only: `/etc/cpt-studio/initial-credentials-ophthalmology-eyes.json`;
- the eyes agent's file, 0600: `/home/claude/.cpt-studio/agent-credentials-ophthalmology-eyes.json`.

## Each declared row against what was read

`post_check_r46.sh` ran at 20:47:05Z-20:47:11Z, S4 + 10 min 8 s
(`/home/claude/cpt-r46-20261218/release/act/post-check-r46-20261219T204705Z.log`). Its comparison's before is the
reading app ran on (20:36:24Z), its after was read at 20:47:06Z, and its expected deltas are the act checkout's
`EXPECTED.txt`. It ended `post-check exit 0`, every section exit 0: comparison, health, co-tenants, ingress, release-1
controls, release-2 reads, feature settings, dictation, billing off, counts, record equation and phases.

**The comparison.** Each declared row moved exactly as declared:

| row | declared | read before (20:36:24Z) | read after (20:47:06Z) |
|---|---|---|---|
| categories | 5 -> 6 | 5 | 6 |
| workspaces | 8 -> 9 | 8 | 9 |
| users | 19 -> 21 | 19 | 21 |
| table_rows studio_user | 19 -> 21 | 19 | 21 |
| memberships | 17 -> 19 | 17 | 19 |
| audit_event account.provisioned | 11 -> 13 | 11 | 13 |
| category ophthalmology-eyes fable-coding@1 | `<missing>` -> present | `<missing>` | present |
| workspace ophthalmology-eyes Ophthalmology_(eyes) | `<missing>` -> present | `<missing>` | present |
| member owner-eyes ophthalmology-eyes Ophthalmology_(eyes) owner | `<missing>` -> t | `<missing>` | t |
| member review-agent-eyes ophthalmology-eyes Ophthalmology_(eyes) reviewer | `<missing>` -> t | `<missing>` | t |
| account owner-eyes human t owner | `<missing>` -> t | `<missing>` | t |
| account review-agent-eyes agent t reviewer | `<missing>` -> t | `<missing>` | t |
| r42_access ophthalmology-eyes | `<missing>` -> none | `<missing>` | none |
| r46_password_set owner-eyes | absent -> usable | absent | usable |
| r46_password_set review-agent-eyes | absent -> usable | absent | usable |
| r46_password_change owner-eyes | absent -> t | absent | t |
| r46_password_change review-agent-eyes | absent -> f | absent | f |

`audit_events` moved 3182 -> 3184 by its declared parts: account.provisioned 11 -> 13, every other audit kind unchanged.
Unexpected differences: 0.

Read from the two readings themselves, the other rows that moved are all ones the declaration sets aside from the
comparison or judges apart:

- `read_at`, and `last_audit`, the newest audit row now account.provisioned at 20:40:07Z;
- the two digests the eyes accounts' random password hashes move, `password_hashes_digest` and `r41_password_others`
  (`r46_password_others`, every account but the two, unchanged);
- the dictation loop's sweeps: `dictation.sweep` 34841 -> 34863 and `studio_securityevent` 34914 -> 34936, the same 22,
  so no other security event was written;
- the web's database connection ages;
- the eyes workspace's own switch row and category, by its id `ff9fa40e-fcc2-40b2-87d0-ee74f24089c5`: none, and
  ophthalmology-eyes.

**Its other reads**, each passing:

- `/health/`: status ok, database ok, serving the revision (release digest `5f12856c3199bac5`).
- Every judged co-tenant answered its expected status (four distinct codes). The quillmd vhost is the pinned after state
  (`b3ab66023547`). quillmd-cpt is the revision's stage for 9151 (`994705fe8e61`): app switched 9150 to 9151. Both cpt
  hosts are served the cpt-studio certificate, and app.quillmd.com still QuillMD's.
- The converter runs the revision's image (`507327216412`): no network, healthy, read-only, the convert volume alone and
  no secret in its environment. Release 4.5's image `1b7dd6f3d916` is kept with its revision `24edd02775c0`, the
  switch-back's way back. The database container is as declared (`1c5498b3aacc`, its start
  2026-12-18T06:58:43.560974347Z: no restart). ops-agent holds no standing grant.
- The web: 1g with no swap and 128 pids, started at S1, no restart, oom_kill 0, one gunicorn master and four workers,
  none started after S3. The worker: this revision, started at S4, no restart, oom_kill 0.
- The declared six feature settings, and the coding figures 8 and 25, in app's receipt, the web and the worker. The
  worker runs with the declared cap, `memory=2684354560 memory_swap=2684354560` (its swap equal).
- Dictation's declared settings and both modes live in app's receipt, the web and the worker; the speech key bound into
  the worker alone, read-only. Every workspace's switch row as the reading app ran on holds it, workspace by workspace,
  and one workspace more, the eyes category's, its switch row none.
- Billing off: the declared settings, no payment key or file, no billing account and no billing row.
- The clinical counts equal to the reading app ran on, Dictation's nothing in flight, and no session ended. No document
  was made since that reading (`encounters_made_since 0`), and no member.list row since S4.
- No security event since the Baseline reading (19:30:42Z) but the maintenance's own and the dictation loop's 153
  sweeps, their standing counts one set throughout and every other count 0.
- The eyes practice's two accounts usable, the owner to choose a password at the first sign-in and the agent not; every
  other account's password hash unchanged.
- nginx: 339 access lines since the act began, each with a request id, and nothing buffered to a temporary file.
- The record equation holds since S4. The phases ran in order: image and converter before app, verify after it, the
  eyes provisioning after verify with its two accounts created, and no access act, secrets, cert or https-vhost phase.
- The eyes agent's file is present, regular, this user's and mode 0600, read by path only and never opened.

## The live check: run as packaged, 88 of 88

`live_check_r46.py --mode live` ran at 20:47:32Z-20:50:06Z: 88 of 88 checks passed, 0 failed
(`/home/claude/cpt-r46-20261218/release/act/live-check-20261219T204732Z/summary.json`; console
`lead/live-check-20261219T204732Z.console`). It took the post-check log above, the newest and only one (R3). It read
the GI agent's flat file by path (`/home/claude/.cpt-studio/agent-flat-gastroenterology-r42.json`, reused as releases
4.3 to 4.5 did, D1140) and the eyes agent's file by path, and printed neither. Every row passed:

- **Signed out, release 1 to 4.5's standing rows** (rows 1-20 and 65-74):
  - both hosts' `/health/` 200, the revision's digest `5f12856c3199bac5`, naming no release, Server `nginx` with no
    version, and HSTS;
  - cpt `/ops/` 404, Dictation's three routes answering as unknown paths, and `/api/bulk` answering as
    `/api/encounters` (401);
  - cpt `/login/` 200, its `__Host-cptstudio_csrf` cookie Secure, Path=/ and no Domain, and the AMA line;
  - admin `/` 302 to `/login/`; `/login/` 200 with the AMA line and the console's four fonts by hashed names, each 200
    and immutable; `/ops/people` 302 to the sign-in; and `/api/session` 404.
- **Signed in as the GI agent** (rows 21-64), the kind of row release 4.5's install left unverified:
  - the sign-in (302 to /) and its `__Host-cptstudio_session` cookie (Secure, HttpOnly, Path=/, no Domain);
  - `GET /api/session` 200 with no key for Dictation, release 3's and release 4's keys, and billing null;
  - release 4.5's client header `customer-2026-12-16`, the revision's own, answering 200 - no page is told to reload -
    and an older build's (`customer-2026-12-09`) 409 `client_outdated`;
  - the page shell: no Dictation link, its Permissions-Policy, its session's keys and billing null, the review dialog's
    hidden page paragraph, the "Upload many" link and the AMA line;
  - the agent's Dictation routes answering as unknown paths, its `/api/bulk` read empty, `/api/billing` and
    `/api/billing/activity.csv` 404 with billing off, and `/ops/` and `/ops/billing` 404 as the member;
  - the sign-out (302 to /login/) and the ended session's replay (401).
- **Release 4.6's own rows**, among the signed-in ones:
  - the shell naming the revision's `app.e9b28f1a6a09.js` and `bulk.c1a2cd1d86f9.js` (both moved), with
    `billing.27bb41769d71.js`, `bulk.1d0a0cce8f8f.css` and `styles.f35d4c411dd3.css`;
  - the revision's hashed files, the shell's and Dictation's two read by their URLs, each 200 and immutable;
  - the served app.js (315,776 bytes) carrying release 4.6's plain page words, its CODED_BEFORE sentence and the
    viewer's three sentences for a page with no searchable words, each cut from the revision's own app.js;
  - its upload name rule (UPLOAD_NAME) taking every suffix the revision's storage takes - .doc, .docx, .heic, .heif,
    .jpeg, .jpg, .odt, .pdf, .png, .rtf, .tif, .tiff, .txt and .webp - and the shell's upload input carrying the same
    accept list.
- **The eyes practice** (rows 75-88): its review agent signs in (302 to /); its session names the workspace and
  specialty `Ophthalmology (eyes)`, the agent a reviewer, billing null; its Documents list answers 200 with no row; then
  its two uploads:
  - **Document A**, "Live check document A" (release 4.1's stop document, the gastroenterology note `gi-01.txt`; id
    `7c90872c-9dbc-4d95-93a9-5ab826e7ccf4`), uploaded 201 only after every earlier row had passed (R2). The specialty
    check stopped it before coding: `other_specialty` after 20 s, one round, no code row, its sentence naming
    Gastroenterology and saying nothing was coded or charged. The agent's "Don't code it" was refused 409 with the
    practice-only sentence, and A still reads `other_specialty`.
  - **Document B**, "Live check document B" (`ey-05-fundus-photographs-choroidal-nevus-right-eye.txt`, one expected
    code, 92250; id `f1275204-8c8b-4e02-930e-a93e57f6e467`), uploaded 201 while the practice held A alone. The check
    passed it and the coder coded it: `needs_review` after 130 s, round 1, 1 code row.
  - Then `/api/billing` 404 (billing off: nothing charged) and the sign-out (302 to /login/).

The QUIET-HOLD was removed at 20:51:17Z (the lead's command, after D1143 was appended). The owner was told the install
finished (RUNBOOK item 11.10) at 2026-12-19T20:51:39.360Z, in one message, the last of its turn: session
a46db068-ccc1-445c-a7ab-f621b647caa6's transcript, line 18527, stop_reason end_turn, 1,258 characters, sha256
5addbd90d2052f9a. It lifted the stay-off; named the first-hour 5xx reading still due; gave owner-eyes's 72-hour sign-in
and the path of its root-only first password; and left "Live check document A" for his "Don't code it" and "Live check
document B" coded, to be left as it is.

## The access report (S3 + 1 h)

`REV=c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b DECL=docs/foundation/mutations/20261219-cpt-studio-release-4-6-install.md
bash /home/claude/cpt-r46-20261218/release/access_report_r46.sh act`, run by the lead from 21:37:00Z to 21:37:02Z, exit 0.
Its windows come from app's receipt (app-20261219T203924060535Z.json): S1 20:36:47Z and S3 20:36:53Z. The hour after is
the new web's first hour, 20:36:53Z to 21:36:53Z; the hour before is 19:36:47Z to 20:36:47Z. It read nginx's
cpt-studio-access.log and cpt-studio-access.log.1 whole, and every line had a time in the cpt_studio form.

- **The hour after:**
  - cpt: 409 requests - 2xx 375, 3xx 9, 4xx 25, **5xx 0**; 429 0, 503 0; the document view answered 2, both 200.
  - admin: 44 requests - 2xx 18, 3xx 21, 4xx 5, **5xx 0**.
  - other hosts: no request.
- **The hour before** (context only): cpt 2 requests (3xx 2), admin 13 (3xx 13), 5xx 0.
- **5xx, every host, every request but `/health/`:** the new web's first hour from S3, **0**; the hour before S1, 0.
  `/health/` is set aside: 312 requests in the hour after, 5xx 0; the availability record ran to 20:39:18Z.
- Its verdict: "no 5xx from the new web in its first hour, from S3, to any request but /health/ ... none to judge". The
  route templates match release 4.5's words (no route added). Each row is counted with its p50 and p95, among them POST
  /api/encounters 2 (the live check's two uploads) and POST /api/encounters/{id}/not-coded 1 (the refused "Don't code
  it").
- Console: /home/claude/cpt-r46-20261218/lead/access-report-act.console (49 lines, sha256 6c1fb75356d8ac7d).

With it, the act's last step is done. No STOP AND JUDGE arose anywhere in the act.

## Measured times

- **The window**, from its opening (20:30:00Z, the preflight report's stamp) to the live check's end (20:50:06Z): 20 min
  6 s. Of it, the inert pass took 4 min 6 s (20:30:10Z-20:34:16Z).
- **The install work**, from image's start to the provisioning's end, by the door: 20:34:53Z-20:40:12Z, 5 min 19 s.
  D1143 gives 20:34:52Z-20:40:12Z, 5 min 20 s: its phase starts are each a second or two before the door's
  (Deviations). From the first preflight's start: 20:34:34Z-20:40:12Z, 5 min 38 s.
- **Each phase**, by the door:
  - image 46 s, its pip layer 16.9 s built anew (the rehearsal's PIP_LAYER_SECONDS: 16, built);
  - converter 11 s, and each preflight 11 s;
  - app 2 min 56 s (20:36:33Z-20:39:29Z), within which the availability samples ran 150.6 s from S1 and release 4.5's
    web drained in 130.9 s;
  - verify 11 s, and the provisioning 11 s.
- **Against the told figure:** the rehearsal's ACT_MINUTES 2 (68 s: image, converter, pre-app reads, app, verify) was
  measured on the test copy without live's waits, and the owner was told "about 2 minutes". On live, image to verify took
  5 min 0 s (20:34:53Z-20:39:53Z), the receipt reads between phases included.
- **After the act:** the post-check 20:47:05Z-20:47:11Z, S4 + 10 min 8 s; the live check 20:47:32Z-20:50:06Z, 2 min
  34 s, document A's round 20 s and document B's 130 s.

## The cost

- **At install: nothing.** The act made no AI call: `provider_runs` 657 and `provider_runs_sent` 621 read the same in
  the reading app ran on (20:36:24Z) and in the after reading (20:47:06Z), and the readings before them equal the
  declared Baseline. The provisioning sends nothing. Billing is off.
- **The live check's two documents** are paid sends on the owner's funded account: document A, the specialty check's
  reads; document B, the check's reads and one coding round. The declaration, and the owner's told message, said "a few
  cents". Their cost is not measured by this report: `summary.json` records no cost (its only words on money are its
  "nothing charged" rows). The eyes paid test's ledgers put a one-page eye document's whole round at $0.64-0.65 (e2 and
  e4, D1129-D1130). So document B's round is estimated at well over a few cents, about $0.6-0.9, and document A's two
  check reads at a few cents. The told "a few cents" understated B: corrected to the owner after this report. Nothing
  was charged to any practice.
- **Release 4.6's paid evidence** is the release-candidate paid tests, $12.898080 in all, carried to the revision with no
  new payment (D1132, D1136). The eyes coverage paid test the owner ordered after the install (D1144) is its own, not
  this install's.

## Deviations and findings

- **The stay-off and the window moved earlier, on the owner's own message.** The first told message (19:04:56Z) gave the
  stay-off from 20:00Z and the window 21:00-23:30Z. That window was itself 30 minutes earlier than the "about
  21:30-23:30" given at 18:0xZ, the package being ready sooner (D1139). At 19:20:53Z the owner wrote "if everythign is
  ready then run it if you dont have to wait unti l20 utc". The only wait was the told stay-off, so the second told
  message (19:22:30Z) moved the stay-off to 19:30Z and the window to 20:30-23:30Z and kept everything else (D1141, as
  release 4.5's D1037). The declaration names both: STAY_OFF_FROM and WINDOW in the second message's words, beside the
  first's. Item 8's guard moved to 19:30Z with it, and the window opened at 20:30:00Z.
- **The before-told reading was taken after the told message.** PLACEHOLDERS.md asks for the maintenance times from a
  reading taken before the told message. `baseline_r46.sh` read them at 19:07:09Z (exit 0, stderr empty), 2 min 13 s
  after the first told message. Judged against the told window, they stand (D1140): the daily maintenance runs about
  19:15Z (it ran at 19:15:19Z, before item 8's reading) and next after the window's end, the weekly next on 2026-12-23,
  and neither fell in the window. The declaration's MAINTENANCE_TIMES states the order as it happened.
- **Item 8 passed on its second run, after three refusals of the lead's own making.**
  - Run 1 (19:30:16Z) made its read-only steps - the reading, the co-tenant check, the database container's line and
    MAIN_DIFF (`main-diff-r46-20261219T193019Z.console`: `diff rc` 0, EQUAL) - and then stopped at its step 4. It had read
    line 2 of the console, where `--fetch` adds two lines above `diff rc`. Both scripts were fixed to read the line after
    `diff rc`, with `fetch rc 0` and `origin/main <rev>`.
  - Run 2 (19:30:41Z) filled 51 of 51 placeholders, and its dry pre-app then refused its TAG, exit 2, before any read.
    Run again, it refused a second TAG the same way. Its one message, "TAG: lowercase letters, digits and
    hyphens", covers both rules (at most 24 characters): D1141 names the first an upper-case TAG and the second one of 26
    characters. With TAG `item8-dry-193041` it read PRE-APP PASS.
  - None of the three changed anything. D1141 says none of them read anything; in fact run 1's read-only steps came
    before its stop, and its reading was not used.
- **The package's tests ran 17 of 19, a recorded known limit.** The two repoint tests (`t_repoint_r46.py` 20 of 22,
  `t_repoint_apply_r46.py` 15 of 17) hold expectations made stale when the eyes extension moved M0 to `d8d7d9429`
  (D1136). None of the four failures is a defect of the tool, and none of their four files changed in the repair. The
  repoint was applied and verified at 11:51Z, and the act never runs `repoint_r46.py`. D1139 point 6 judged it by D1117
  rule 3 as a known limit, not a repair. So RUNBOOK-r46.md item 1's "every test exit 0" is not met, as the declaration's
  PACKAGE_TESTS_RESULT says, and the 15 R-* mutants those tests kill stay unproved until release 4.7's derivation aligns
  them.
- **The eyes coverage paid test's build overlapped the act's last step.** RUNBOOK item 10 asks that no other lane's
  workflow run during the window. The access report at S3 + 1 h (21:36:53Z) was still to come when the owner's ordered
  coverage build (workflow `wf_221e80ab-d85`) launched at about 21:09Z. D1144 point 5 judged it: the live phases had
  ended at 20:50Z, the access report reads only nginx's logs for the new web's 5xx, and the workflow is offline - no
  docker, no live container, no network, no provider call. Its probe copy comes up only after the access report. The
  six lanes of D1145, this draft's among them, launched at about 21:13Z, also before the access report. By D1145 point 3
  none pushes, makes a paid or provider call, runs docker of its own or touches live; D1145 does not name the overlap.
- **D1143's phase starts are one or two seconds early.** Its table gives each phase's start 1-2 s before the door's
  'starting at': for example preflight 20:34:33Z against 20:34:34Z, image 20:34:52Z against 20:34:53Z and app 20:36:31Z
  against 20:36:33Z. Its ends are the door's, and its source for the starts is not named. This report gives the door's
  times, as release 4.5's report did (D1043), so the install work is 5 min 19 s here and 5 min 20 s in D1143.
- **FINDING - the declaration's Dictation note counts six workspaces.** Its lines 131-133 say "Live holds six workspaces
  - two of bariatrics-weight-loss, the sixth with no Dictation switch row" and call the eyes workspace "the seventh".
  Those are release 4.5's act report's figures. The declaration's own Baseline block reads `workspaces 8`, with eight
  `r46_workspace` rows: two each of bariatrics-weight-loss, gastroenterology and orthopedic-surgery, and one each of
  neurosurgery and vascular-surgery-vein. Three of them have no switch row (`r46_access ... none`), and the eyes
  workspace is the ninth. The sentence binds nothing: the deltas table declares `workspaces 8 9`, and the post-check
  held every switch row workspace by workspace and passed. The first told message gives no workspace count.

## Known limits (from the declaration; unchanged)

The declaration's Known limits stand as written:

- the plain page words, the account hold and the new formats have no switch: every practice has them once release 4.6
  serves, and 8 documents at once is the installer's own figure for every pair it starts;
- a picture page's warnings stand until release 4.7's AI check of quotes on pages with no text layer (R46-0, D1071): a
  photo or scan uploaded under release 4.6 reads "Pages to check" for each picture page;
- the switch-back's limits (below) were read in release 4.5's code, never on the live host;
- the paid figures are the three paid-test copies' (made-up documents, photos and eye notes): no real doctor's document
  was paid-checked;
- release 4.5's own limits stand. Its live check's signed-in rows, unverified on its install, were made on this one and
  passed;
- the eyes category (D1127): every practice's specialty-check request changes by one line at install, so a check read
  made under release 4.5 is not reused, and a round requeued mid-check at the install, or at a switch-back, pays both
  check reads again (a few cents). Its overlap questions are unmeasured: the optic nerve and the orbit against
  Neurosurgery, an orbital fracture against Orthopedic Surgery, an eyelid lift by a plastic surgeon, retinal photographs
  in a primary-care note, and the word "optometry" absent from its subject text. None has been shown to give a wrong
  verdict;
- the live check reads document B coded, never its codes. The eyes category's accuracy evidence is the eyes paid test's
  (D1129-D1130), and none of the 23 eye verification documents, ey-05 included, has had its codes checked (D1144);
- the eyes owner's first sign-in must come within 72 hours of the provisioning phase's start (20:40:01Z, so by
  2026-12-22T20:40:01Z), else an operator's reset on the console gives a new password and a new 72 hours.

## The switch-back pair

The pair this act replaced is the switch-back's target:

- release 4.5's revision `24edd02775c02c43e18213b54cd3c2068e6f3718`;
- its image `cpt-studio:24edd02775c0` = `sha256:1b7dd6f3d916aac7d2a316ecd9e7eec420c18acd11d767b3c2b636c3f07d3352`, kept
  (the post-check's release-1 controls);
- its web on 127.0.0.1:9150 behind STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b`, until
  app's switch at 20:36:54Z.

App replaced its web and worker, and the converter phase its converter. The installer kept their logs under
`/var/log/cpt-studio/containers/` (the receipts' `logs_kept` and `replaced_log`).

The way back is `act_r46.sh switch-back`, from the act checkout `/opt/meddoc-pro/.worktrees/cpt-r46-act-20261219`, to
release 4.5's pair with `--provider-mode disabled --coding-mode live --authorization-ref
docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`. It runs after `switchback_read_r46.sh`
(`9f49ae0ac749f7b7`) and a recorded decision, and moves quillmd-cpt back to STAGE_9150. It passed act_r46.sh's
declaration checks under en_US.UTF-8 and C at item 8. The rehearsal ran its back and again steps (15 and 12 gates
passed) on the test copy. Nothing of the database is undone (there is no migration), and the eyes practice stays.

Its limits, told to the owner before the commit:

1. release 4.5's pair restarted by a switch-back runs Dictation's sends disabled (Dictation Studio shows, nothing is
   transcribed or written until a forward install), codes 8 documents at once, and its worker runs under the revision's
   memory cap;
2. an unknown coding run touched since app refuses the switch-back until the owner reconciles it on admin.quillmd.com;
3. release 4.6's data reads otherwise under release 4.5, with no wrong code in any case. A document in a new format shows
   no in-page view, and its Retry fails "This kind of document cannot be coded." A count_refused run is named by its
   stored purpose. A standing account hold still pauses coding until released, and the page words go back to release
   4.5's;
4. a page of release 4.6 left open keeps its app.js until reloaded and may offer a new format that release 4.5's intake
   refuses;
5. the eyes practice stays. EYES-SB-1: a practice holding Ophthalmology (eyes) among its added specialties reads without
   it at once, its label and its specialty check alike, so an eye document there is stopped until someone presses Code
   it, and a console change to its added specialties drops the eyes specialty. EYES-SB-2: the operator's encounter card
   names the slug 'ophthalmology-eyes' where the category's name stood.

No switch-back was needed.

## The owner items still open

- owner-eyes chooses its password at the first sign-in, by 2026-12-22T20:40:01Z (72 hours from the provisioning's start).
- Document A's "Don't code it" is his to press (final, never charged). Document B is to be left as it is: an answer to a
  question on it starts a new coding round at our provider cost.
- Dictation is off for four workspaces, each with no switch row: the eyes practice's (`ff9fa40e...`), and three that
  read so in the declared Baseline, as before the install - `10b11fd4...` (bariatrics-weight-loss), `22d897fa...`
  (orthopedic-surgery) and `a2ce9b87...` (gastroenterology). Switching any on is a separate access act, his to ask for.

## Close-out

To follow this report (D1143 point 6):

- retire `docs/cpt-r46-declaration-20261219` on both sides with `scripts/retire-branch.sh` (the dry checkout
  `/opt/meddoc-pro/.worktrees/cpt-r46-act-20261219-dry` holds it);
- retire the worktrees (D1143 names no list). Present at this draft, besides the act checkout and the eyes worktree:
  the dry checkout, release 4.5's act checkout `/opt/meddoc-pro/.worktrees/cpt-r45-act-20261217` (detached at
  `6f729d18`) and release 4.6's branch worktree `/opt/meddoc-pro/.worktrees/cpt-r46-20261218` (at `7e0b25a2b`);
- reap the scratch through the sanctioned path, the package's inert copies (208,230 files, mode 000) among it, and the
  rehearsal keys by the root-via-docker path;
- remove the rehearsal images `cpt-r46-test:*`.

To keep:

- the act checkout `/opt/meddoc-pro/.worktrees/cpt-r46-act-20261219`, detached at `2a9ff087`, with its
  `DECLARED_BASELINE.txt` and `EXPECTED.txt`, for a switch-back;
- release 4.5's image `1b7dd6f3d916`, the switch-back's way back;
- the eyes worktree `/opt/meddoc-pro/.worktrees/cpt-eyes-20261218`, which the act package names (D1136).

## The receipts, logs and consoles of record, by path and sha256

Receipts and the installer's logs (`/home/claude/cpt-studio-install-20261023/`):

| file | sha256 |
|---|---|
| `preflight-20261219T203440684644Z.json` | `709ea0bc2e8510e061c2ef9225d3a1ea8797c964f506c06bbfa4e85c086e2393` |
| `preflight-20261219T203435059136Z-01-nginx-t.log` | `0b369c0af477a860abf7b89b9c4b3c883f8be10ac9f099e51e8b766c0cbe10fc` |
| `image-20261219T203535356137Z.json` | `44676c23211e09b86ab710ac4a1565754b8d0bb48619a39f5126b8cb72d9f68f` |
| `image-20261219T203454092014Z-01-docker-build.log` | `53546305089f9c3eeb225c000089f10095287d27707aa82d067ae6d72ef0deff` |
| `converter-20261219T203555182430Z.json` | `ef39678954d4d74f428940c1d2693f2a436b844fb3f9f699c8a4ae075fb76e9b` |
| `preflight-20261219T203609230222Z.json` | `baec4b4360841337457671f930e8bdb383158ad7bb4ddb13671cdc50d8c57189` |
| `preflight-20261219T203604011378Z-01-nginx-t.log` | `da4ac28a3735457091730d9d6a4087920f289204e1877fe0ccbcfe04cec1e739` |
| `app-20261219T203924060535Z.json` | `939a2227ad0e7e15385948355dbd349ba6d722e0d85e73a44c8b1b613245cafc` |
| `app-20261219T203633580913Z-01-migrate.log` | `3b2acf488803be14cd4b199c7d1074d0690cc9daef5bf870f15745c50223f669` |
| `app-20261219T203633580913Z-02-nginx-t.log` | `017a31c873a303c236c9a2be3eab3d4a85e9263c4c1ae8fd9e542cdea2f9a51a` |
| `verify-20261219T203948605521Z.json` | `b97d317b5d1b904647e5621b39c5ee9022b99dad24fab57f5012876bf70d83ab` |
| `provision-20261219T204008353889Z.json` | `48276900b5a18451ab86dda4a1a252a40a813c70353256a76ba74e9f3ba4a686` |
| `provision-20261219T204001596376Z-01-provision.log` | `e1a3f8f237d118f6898a9d907f83d4ba239e61d088198d4dbb55a6c4ceeab439` |

The act's logs and readings (`/home/claude/cpt-r46-20261218/release/act/`):

| file | sha256 |
|---|---|
| `act-r46-preflight.log` | `0fadf0a729930cc87170e99d83a5ef53f315f0015a3ae530628f4704fb64478c` |
| `act-r46-image.log` | `56c8e772ab6152d498ff3b391312b54eb8eb965e468e9ab36ed01bb91acd85d1` |
| `act-r46-converter.log` | `91e98fe44b508f967ff93aa52c2b3d87d565a55bd3added5bfe5dfb0e7d74b10` |
| `act-r46-preflight-before-app.log` | `467fb9bcb6a633d6c864438b4f0e6a2aa8666dbff218b38bf1e7545f7bf98444` |
| `act-r46-app.log` | `7f2325b18f9c6395d35c22e87d3bbf79aad645921bdaf3b55afdd525f99f76ea` |
| `act-r46-verify.log` | `d935e026d37e27690c92c347e3a1ab39f4266262bcd857a206203e3b0d1e1e32` |
| `act-r46-provision-ophthalmology-eyes.log` | `3e527810ceb9a7d4ec2a11014620efa53ab60af4c799a68e73e040a246f4e585` |
| `pre-app-r46-c5ff09f6387e.log` | `9ead9737725c84ee897caa09619957d3c3748c9c4d9c8e7ee3c3576a33c4453e` |
| `pre-app-r46-c5ff09f6387e-item8-dry-193041.log` | `f283b02c67ac8cef5422904a444868900a3fb645a27e6a8cd525555353f66579` |
| `post-check-r46-20261219T204705Z.log` | `3faa4346a7d9d04b939f8d739c5a1f8e59276c77f1779d0f18b2c05fe831bb92` |
| `post-check-app-facts-20261219T204705Z.json` | `206e3ee543166308267c1725720ba3af90e729a85943deeaf4c0007c91c1b10e` |
| `post-check-made-since-20261219T204707Z.txt` | `bc15fa13d53dbdcc081b999dc9c280fd8e00c8de2c6adecc4318c8d54c3cbd2d` |
| `baseline-r46-before-preflight-20261219T203423Z.txt` | `c02e4e8b6e3cb69b29d247c2c1d1a8405ac6e81e624b3e335445ea42a6189de0` |
| `baseline-r46-before-preflight-20261219T203423Z.console` | `d93e3076a93e94fbe75f7e2c7af1cae8b334fb68c7659f1ef5ad1f1244a41fcd` |
| `baseline-r46-before-preflight-20261219T203423Z.verdict` | `cfe14a8dd2a062edab6c5b252fca860ab7cbed98b77f36c0ddc8dd9c1a9772e7` |
| `baseline-r46-pre-app-20261219T193112Z.txt` (item 8's dry pre-app reading) | `1300d44901e0d597853b919675d718b14f23f77feacd88322db01a04e23891ee` |
| `baseline-r46-pre-app-20261219T203622Z.txt` | `2dd8c34c50043b1729dd5f979b5421b36820f6bd4e2996c7ba677af3fdb2f50a` |
| `baseline-r46-after-20261219T204705Z.txt` | `09b5a692e3d5ebc1c77f28a13446b2494537a25ab860320b8b9da579d34d7015` |
| `live-check-20261219T204732Z/summary.json` | `94f4c2fdaf03902fec8b23decb26cd95eff3a4da00a23b7d3cf7eee9178a7a2f` |
| `main-diff-r46-20261219T155749Z.console` | `c743c0f01374826dc729bf49274b35e03978f481988bc1a775734b52bda22e28` |
| `main-diff-r46-20261219T193019Z.console` | `c0ebd64362bddb5e2612c036829a829eeb85c7b0a0893387ac4565af4af65433` |
| `main-diff-r46-20261219T193044Z.console` | `61f3fe02b0471d335685bb80a07529c77fc6669f603030f916afaa23231a0f1d` |
| `main-diff-r46-20261219T200428Z.console` | `8aeeb6a9becb1011f1e625d47467952a775b4fd4fe7dcf56a6d70f493e507fc7` |
| `main-diff-r46-20261219T200516Z.console` | `6c4dcd223480884a8bc34fb5c445a22ee48ed6b4af827f5446be6badc106411c` |
| `held-check-20261219T190420Z.txt` | `bf67d73185f328eeed701a8df9f1b44e17afb725aa527dd260e455020b908b51` |

The lead's consoles and records (`/home/claude/cpt-r46-20261218/lead/`):

| file | sha256 |
|---|---|
| `phase-preflight-1.console` | `49b2e39f3b2204cbc1892a00f10fc1405380da9b0dc59277ee7f0dc20ebbcadf` |
| `phase-image.console` | `246a86fa14444ff7cf6bd8413b09b5dcb8a7e72d7da5bae456472548f71d1267` |
| `phase-converter.console` | `0472ae3f6bc0583c70c0f9ef9f5829946b4539d10563a7f09066c911e8170776` |
| `phase-preflight-before-app.console` | `7a354d9951b018d2495628fe84253667229b899da3f96fc903f22e1ab77488ff` |
| `phase-app.console` | `a2b53fce368fc90ae7404ed31e6e94053e446a2e80a5c602c16adc95b2ff9d64` |
| `phase-verify.console` | `1508e6996322b6315bbecf7e276f19b0bf7055129652de8e78a38466ae34559c` |
| `phase-provision-eyes.console` | `6ac056a54517e480db8f28a7cf0e33391f40aa65edd8bbacab6c57ba42f79255` |
| `pre-app-window.console` (byte for byte the act's pre-app log) | `9ead9737725c84ee897caa09619957d3c3748c9c4d9c8e7ee3c3576a33c4453e` |
| `post-check-window.console` (byte for byte the post-check log) | `3faa4346a7d9d04b939f8d739c5a1f8e59276c77f1779d0f18b2c05fe831bb92` |
| `baseline-diff-20261219T203423Z.console` | `d93e3076a93e94fbe75f7e2c7af1cae8b334fb68c7659f1ef5ad1f1244a41fcd` |
| `inert-apply-20261219T203010Z.console` | `1fcdbdefd5540d66646c61838d63206f0d49a578fae903ace2cbc93987cc77fb` |
| `inert-list-dry.console` (the dry list, 19:18Z) | `c7abfb95cce2523db92ef0dfa63d13ec44ccf8bc04a5782561bc6aa050e0b025` |
| `live-check-20261219T204732Z.console` | `35a64723d496aa7f6841ff71ef136d78d2cf62952a5a67a30d6b53fa199c0cfb` |
| `baseline-before-told-20261219T190709Z.txt` | `309ebfa461c4435c04b002730a879ab8dbaf34acb1a1e20fce159f3a58945cb1` |
| `OWNER-TOLD-20261219.md` | `2c38aaf55859f8ba847c8a17addd3430ae93d0e592a7ef2dc936e011b5f362f7` |
| `OWNER-TOLD-2-20261219.md` | `3ac78e4d936fb9f57b5abdb6468be8df2595b21458426c382ced51c942441479` |
| `WINDOW-r46.md` (the window's checklist) | `fb260aaa698e682c65d1b5b71a465362256cbc9902cb5ceefc1c48c91bc78edb` |
| `inert_r46.sh` | `fee47650265db710d5296a06bcdf0e8f2ce24d80f6b003e050466296bab86b5b` |

Item 8's records are in `lead/fill/item8/` and its two runs' consoles in `lead/fill/`
(`item8-run-20261219T193016Z.console`, `item8-run-20261219T193041Z.console`).

The window's preflight report: `docs/preflight-reports/preflight-20261219T203000Z.md` (in the shared tree), sha256
`aedfba3afae5e6393a3c60bc4d53b475eb3e89047f5901bd6ea5255f1a90d057`.

The credential-class files, by path only - never opened, so no digest:

- `/etc/cpt-studio/initial-credentials-ophthalmology-eyes.json` (the eyes owner's first password, root-only);
- `/home/claude/.cpt-studio/agent-credentials-ophthalmology-eyes.json` (the eyes agent's, 0600);
- `/home/claude/.cpt-studio/agent-flat-gastroenterology-r42.json` (the GI agent's flat file the live check read).

The act checkout, kept for a switch-back: `/opt/meddoc-pro/.worktrees/cpt-r46-act-20261219`, detached at `2a9ff087`
(`DECLARED_BASELINE.txt` sha256 `5255fe965c9e31d06d793523bc19bd9a39eea0c5d3e1873f5e954d80d59932d9`, `EXPECTED.txt`
sha256 `93e03b9edb77407124683c80ad18eed896687f3a57deadaa3a7deded06066a3e`).
