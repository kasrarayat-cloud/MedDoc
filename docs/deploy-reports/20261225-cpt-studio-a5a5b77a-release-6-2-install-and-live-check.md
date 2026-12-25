# CPT Studio release 6.2 (0a1c394a7e1d to a5a5b77aadb8): a doctor's passkey at each signature and the key of the stored files, installed live on 2026-12-25

**Outcome.** Release 6.2 was installed on 2026-12-25 in its told window (03:45 to 05:30 UTC), under one declaration and through the
ruled-act door, each phase's receipt read before the next. It settles one of the six things that stood between Dictation and a real
patient, and builds another as far as it can go without the owner. The one: a doctor can set up a passkey - a fingerprint, a face or a
PIN on a device of theirs -, and from then on every signature of theirs asks for it, so a computer left open signs nothing; the console
removes a person's passkeys when a device is lost (DA-16). The other: the sealing of stored files, with a key of each practice's own
(DA-17), is installed and switched off. This act made the key they will be sealed with, on this host alone, and gave it to the web and the
worker; nothing is sealed with it before a release of its own, which waits for the owner's safe copy. Besides, a document made from a
signed dictation is called a dictated note in the lists and the search too, and a stored report is compared with its recorded sha256
whenever it is given out (docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md, DA-16 and DA-17).

The blue/green switch went from 9151 to 9150 at 03:48:54Z (app's S3), with 1,231 samples of the site, every one 200. One migration ran: one nullable column, and no
row was written with it. No coding model, prompt or request, no sentence an agent is told, no reference row, no image input and no
provisioning moved, as declared; the client build did, so a page left open asks once to be reloaded. The post-check: exit 0 on every part, 0 unexpected differences.
The live check: 89 of 89. Billing stayed off. Dictation is on in all ten practices, as before.

The act proves which code live runs, that its new column is there and names nothing, that Dictation's library and its agents load there,
and that the key of the stored files was made, is read by the application and is held by the web and the worker alone. For it no passkey
was set up on live, no dictation made and no file sealed: what stands for those is the tests and the rehearsal. Nor has a person made one yet: a read-only reading of the live database at 04:50:18Z
counts 0 documents made since the switch, 0 dictations and 0 jobs active.

## The revision, the declaration and the citations

- **The revision:** `a5a5b77aadb8349f9ed89346dd7a7345e5cb82d9`, the merge commit of PR #1615 (2026-12-25, 00:10:10Z), its tree the head `8995a2a8ed2f`'s; release 6.2's first pull request, #1613, is an ancestor of it. On main at the revision: secrets-scan 51691735301 and CI 51691735238, each on its first attempt; cpt-studio 51691735207 on its second
  (02:45:24Z: 5,633 Django tests, 30 skipped, and every other step). The first attempt had failed in one test, tests.test_lists' plan of a new page (two of
  its sub-cases): at 20,000 documents the planner has two parallel reads that cost nearly the same, and what earlier tests leave behind decides which it takes. The
  same tree had passed in the pull request's own run 51688734610. The test plans for one process since PR #1617. CI skips the tests that need a
  browser: they ran here on that tree, 92 tests in 25 pieces.
- **The declaration:** docs/foundation/mutations/20261225-cpt-studio-release-6-2-install.md, commit `63d075d79648` (03:22:11Z), PR
  #1619, merged 03:45:22Z as `9e9ad335e4c9`: committed 24 min 17 s before the act's first phase, merged 1 min 6 s before it. The four checks main
  requires had passed on its head `63d075d79648` (CI 51716385350, the last of them at 03:44:54Z). The merge commit's own runs:
  secrets-scan 51719278100 at 03:46:06Z, and CI 51719278182 at 04:14:01Z, after the act: the merge moves papers alone, and `MAIN_DIFF` read 0
  before and after it.
- **The package:** its own runner - tests: 19 of 19 exited 0; checks: 2398 of 2398 passed; summary sha256 e6ae1c8722b397ba -, its 409 breakages all caught, the rehearsal passed at the revision.
  Two reviewers who read a frozen copy found eighteen things, fifteen of them different, none in the application; all were put right before the package
  named its revision. The two pull requests had reviewers of their own: twenty-three findings on the passkey, twelve and three on the sealing, all true, all put right or
  written down as small (DECISIONS D1315, D1316, D1317). In the package's own proof 27 breakages were cut off by a time limit and one stopped its test before it
  printed a result; each was run again and caught by its own check.

## The act, in order

| step | ended (UTC) | read |
|---|---|---|
| the reading against the Baseline | 03:46:24 | BASELINE PASS: 439 rows exactly, 40 coding rows as a finished coding moves them, 1 that may only grow, 1 that may only fall |
| preflight | 03:46:39 | exit 0 |
| image | 03:47:16 | exit 0, `sha256:bebef15ee2c4` |
| converter | 03:47:33 | exit 0, replaced and healthy |
| files-key | 03:47:49 | exit 0, the key made, fingerprint `7345512b920b78b2` |
| the two free token counts | 03:47:55 | `COUNTED: claude-opus-5-6 answers this key`, `COUNTED: claude-haiku-5-5 answers this key` |
| preflight again | 03:48:09 | exit 0 |
| pre-app | 03:48:22 | PRE-APP PASS: no job active, no run reserved, sending or unknown, 0 dictations on live; the one migration pending, its column absent; the key made; the library and the four agents read in the image |
| app | 03:59:16 | exit 0; one migrate, S1 03:48:49, S2 03:48:52, S3 03:48:54, S4 03:48:58, S5 03:49:08, S6 03:59:08; the old pair's drain ran to its bound, 0 connections left |
| verify | 03:59:39 | exit 0 |
| post-check | 04:00:01 | exit 0, 0 unexpected differences |
| live check | 04:00:07 | 89 of 89 |

From the image's start (03:46:45Z) to verify's end: 12 min 54 s, 600 s of them the wait for the old web's
connections, with the new pair already serving.

## Each declared line against what was read

- **Database deltas:** four rows declared, what the one migration moves and nothing else: `r42_migrations dictation` 8 to 9; `r42_migration_last dictation` 0008_recording_key to 0009_signature_passkey; `r42_indexes dictation` 1 more; `r62_column dictation_notesignature.passkey_id` absent to uuid/null/none.
  Read once before the act: 439 rows equal exactly, 40 coding rows as a member's finished
  coding moves them, and what may move by itself: r42_security_events dictation.sweep: 49994 -> 50046; r43_bulk_rate: 0 -> 0. After it, 0 unexpected differences.
- **The key of the stored files:** made at 03:47:46Z, fingerprint `7345512b920b78b2`, against which the owner checks their safe copy. Read by the
  post-check: the key was made by a5a5b77aadb8 (files-key-20261225T034746077462Z.json), fingerprint 7345512b920b78b2; app's receipt says files_key true; the web and the worker each hold it read-only at /run/cpt-studio/files-kek.env with CPT_STUDIO_FILES_KEK_FILE naming it, the converter and the database neither; no practice has a file key (nothing is sealed yet)
- **Dictation's library and agents**, read in the image before the switch: 51 groups (49 specialties, the general documents, the schedules) with 510 kinds, as release 6.1's; `claude-haiku-5-5`
  hears the kind, `claude-opus-5-6` writes, checks and corrects. Dictations on live before the switch: 0.
- **The AI provider's live key:** one free token count each of claude-opus-5-6 and claude-haiku-5-5 with the installed key, both answered at 03:47:55Z
  (`model-access-20261225T034751Z.txt`).
- **The static files:** app.js, dictation.js and dictation.css move, each served by this tree's own hash; every other one is
  release 6.1's. The client build is customer-2026-12-26, and a page of release 6.1 is told to reload, read by the live check.
- **The nine coding models**, in app's receipt, the web and the worker, each once, as release 6.1 left them:
  `CPT_STUDIO_MODEL_READER`, `CPT_STUDIO_MODEL_CHECKER`, `CPT_STUDIO_MODEL_QUOTE_CHECK`, `CPT_STUDIO_MODEL_SPECIALTY`, `CPT_STUDIO_MODEL_ANESTHESIA`, `CPT_STUDIO_MODEL_ANSWERED` are `claude-opus-5-6`;
  `CPT_STUDIO_CODER_MODEL`, `CPT_STUDIO_MODEL_ANSWER`, `CPT_STUDIO_MODEL_DATE` are `claude-fable-5-2`.
- **The no-swap limit:** web 1,073,741,824, worker 2,684,354,560 and converter 1,610,612,736 bytes, each with swap.max 0 in its own cgroup and
  `MemorySwapMax=1` in its systemd unit, which outlives a daemon-reload: read by the post-check.
- **Declared unmoved:** the seven feature settings; 8 documents at once and the 25-dollar ceiling; the worker's 2,560 MB; billing off;
  Dictation's settings and modes; every workspace's switch row; the clinical counts; the database container; the ingress (quillmd-cpt
  the revision's stage for 9150) and the co-tenants.

## The documents coded before the install

245 uploads, 156 of them coded, in 196 coding rounds; 30 rounds hold a page check (the reading app ran on).

Their codes, statuses, answers, page checks and decisions did not move, and nothing was sent again.

## The access report (S3 + 1 h)

windows (act, app's receipt app-20261225T035915143501Z.json: S1 2026-12-25T03:48:49Z, S3 2026-12-25T03:48:54Z, the availability record to 2026-12-25T03:59:08Z): the hour before 2026-12-25T02:48:49Z .. 2026-12-25T03:48:49Z; the new web's first hour, from S3 2026-12-25T03:48:54Z .. 2026-12-25T04:48:54Z
read whole: 2 file(s), cpt-studio-access.log, cpt-studio-access.log.1; the earliest line read 2026-12-24T00:05:01; lines without a time in the cpt_studio form (not counted): 0
== the hour before: 2026-12-25T02:48:49Z .. 2026-12-25T03:48:49Z
  cpt: 5 requests; 2xx 2, 3xx 3, 4xx 0, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /login/: 2, p50 8 ms, p95 20 ms
    HEAD /: 2, p50 5 ms, p95 5 ms
    GET /: 1, p50 8 ms, p95 8 ms
  admin: 14 requests; 2xx 0, 3xx 14, 4xx 0, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /: 12, p50 4 ms, p95 10 ms
    HEAD /: 2, p50 3 ms, p95 6 ms
  other: no request
== the hour after: 2026-12-25T03:48:54Z .. 2026-12-25T04:48:54Z
  cpt: 1313 requests; 2xx 1274, 3xx 4, 4xx 35, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /health/: 1243, p50 4 ms, p95 5 ms
    GET /login/: 15, p50 4 ms, p95 8 ms
    GET other: 12, p50 4 ms, p95 10 ms
    HEAD /static/*: 12, p50 2 ms, p95 3 ms
    GET /api/bulk: 3, p50 49 ms, p95 98 ms
    GET /api/session: 3, p50 21 ms, p95 22 ms
    GET /: 2, p50 4 ms, p95 69 ms
    GET /api/dictation-passkeys: 2, p50 3 ms, p95 12 ms
    GET /api/dictation-passkeys/options: 2, p50 4 ms, p95 12 ms
    GET /api/dictations: 2, p50 3 ms, p95 13 ms
    GET /api/dictations/{id}/sign-options: 2, p50 4 ms, p95 16 ms
    GET /dictation: 2, p50 3 ms, p95 9 ms
    GET /dictation/: 2, p50 5 ms, p95 24 ms
    GET /ops/: 2, p50 6 ms, p95 9 ms
    GET /signed/: 2, p50 3 ms, p95 30 ms
    GET /api/billing: 1, p50 9 ms, p95 9 ms
    GET /api/billing/activity.csv: 1, p50 8 ms, p95 8 ms
    GET /api/encounters: 1, p50 3 ms, p95 3 ms
    GET /ops/billing: 1, p50 8 ms, p95 8 ms
    GET /static/*: 1, p50 4 ms, p95 4 ms
    POST /login/: 1, p50 189 ms, p95 189 ms
    POST /logout/: 1, p50 14 ms, p95 14 ms
  admin: 59 requests; 2xx 28, 3xx 26, 4xx 5, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /: 16, p50 3 ms, p95 10 ms
    GET /login/: 13, p50 5 ms, p95 8 ms
    GET /health/: 9, p50 3 ms, p95 5 ms
    HEAD /: 8, p50 3 ms, p95 8 ms
    GET /static/*: 4, p50 3 ms, p95 3 ms
    HEAD /static/*: 4, p50 2 ms, p95 3 ms
    GET /api/session: 3, p50 4 ms, p95 6 ms
    GET /ops/people: 1, p50 3 ms, p95 3 ms
    GET /ops/people/{id}/passkeys: 1, p50 2 ms, p95 2 ms
  other: no request
== 5xx, every host, every request but /health/ (9.8 as the lead's ruling R3P-1, D-R2-55: a count, never a rate)
  the new web's first hour, from S3: 0
  the hour before S1 (context only, never judged): 0
  every request to /health/ set aside, never counted here: the hour after 1252 (5xx 0), the hour before 0 (5xx 0); the availability record to 2026-12-25T03:59:08Z
no 5xx from the new web in its first hour, from S3, to any request but /health/ (the hour before 0, context only); /health/ 5xx after the availability record's end: 0: none to judge

## The cost

- **At install: nothing.** Two free token counts; no document, no dictation, nothing generated.
- **After it:** a coding costs what it did, and so does a dictated note: 3 to 16 US cents of AI in release 6.0's test, about 9 on average,
  the speech aside.
- **No paid test was made for this release:** no request of coding moved and no sentence an agent is told, so release 6.0's test stands with
  its limits (DECISIONS D1305, D1307).

## Deviations and findings

- **None from the declaration in force.** The drain ran to the installer's own bound of 600 s: no connection was left to the old web,
  and two old nginx workers were still shutting down (`bounded_out` true). The new pair served from 03:48:54Z throughout.

## Known limits

The declaration's Known limits and What is not claimed stand as written. The ones to remember first:

- **a passkey was set up and used in Chromium with a device that the browser plays**, not yet with a person's own phone or computer; until a
  doctor sets one up, their signature proves what it proved before, that somebody pressed Sign in their session;
- **the key of the stored files is on this server alone** until the owner has taken their safe copy (ops/INSTALL.md, "The key of the stored
  files"). Nothing is sealed with it yet, so its loss before that would cost nothing: the installer would make another;
- **the legal hold and a recording's key have still never been used on live**, and what a hold keeps is kept on this server alone: no copy
  of the database is made on a schedule, and none was made for this act;
- **no browser test opens the page of signed documents**: it was looked at by hand in Chromium, on made-up documents, before release 6.1;
- **the agents were tested on twelve whole made-up dictations** before release 6.0, read by one reader who is no doctor. In 41 of the 49
  specialties no whole note was written by the real agents; a change asked for in words, a correction inside a whole run and the check of
  a document the doctor wrote were not tried either;
- **made-up patients only**, until the five items of `cpt-studio/dictation/owed.py` are done and the contracts with the two vendors
  are signed.

## The switch-back pair

Release 6.1's, `0a1c394a7e1d`, image `sha256:9efe5a37ef08`, kept and read by the post-check. The way back is
`act_r62.sh switch-back`: `switchback_read_r62.sh` first, then a decision file, then the pair on 9151 (RUNBOOK-r62.md, item 12), with
the same nine models. It is refused while a coding answer is unknown, and once a practice has a key for its files or a file is sealed, which
release 6.1 cannot read; a practice under a legal hold refuses it no more, because release 6.1 reads the holds. The new column stays and the
key stays on the host, given to nobody. Under it nobody is asked for a passkey, and release 6.1 removes none: the passkey of a device lost
meanwhile opens nothing there and is removed first thing after the next forward install. Dictation Studio sends nothing until that install;
a note made by release 6.2 opens there, and the page of signed documents is there too; a step whose send is out is finished first, while one
still in line ends there with nothing sent, to be asked for again after a forward install. A document whose check was in line is marked as
not checked, and its doctor compares it themself before they sign it. It lets a document whose coding reads have begun finish, and stops the
ones queued or still in the specialty check, each to go on only by a person's Resume. Rehearsed on the test copy, not run on live.

## What is left

- The owner's safe copy of the key of the stored files, checked against its fingerprint, and then the release that switches the sealing on (cpt-studio/ops/INSTALL.md, "The key of the stored files").
- The five items of cpt-studio/dictation/owed.py, that release among them, before Dictation takes a real patient; and the two contracts only the owner can sign.
- One whole note with the real agents in each of the 41 specialties that had none, about 4 US dollars: the owner's to say.
- Pillow's advisory CVE-2026-137940 stays set aside by its id until 13.1.0 can be pinned; the older QuillMD application takes pypdf 7.2.0 or later in a change of its own.
- The next release: an addendum to a signed document, the practice's address, phone and fax on its documents, and a button that copies a signed document's text.
- After the host's next daemon-reload: memory.swap.max of all four containers, read once more.

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Under `/home/claude/cpt-studio-install-20261023/`:

- `app-20261225T034829773213Z-01-migrate.log` `2b749541fbe012c8`
- `app-20261225T034829773213Z-02-nginx-t.log` `6ff0a5b5c6706f6d`
- `app-20261225T035915143501Z.json` `1e52edc1f25c1fb2`
- `converter-20261225T034730260971Z.json` `2b5b2fd6dbd11b40`
- `files-key-20261225T034746077462Z.json` `ddeb6c25ff412051`
- `image-20261225T034646163967Z-01-docker-build.log` `3e30ebbfd34a1172`
- `image-20261225T034712123779Z.json` `c126b72526921a11`
- `preflight-20261225T034628894857Z-01-nginx-t.log` `29157596353dc01a`
- `preflight-20261225T034635352739Z.json` `73c14a0d43727028`
- `preflight-20261225T034758513071Z-01-nginx-t.log` `ac8db53987b22db9`
- `preflight-20261225T034805018157Z.json` `51907253b8e010fb`
- `verify-20261225T035935573984Z.json` `87b142abf23681ef`

Under `/home/claude/cpt-r62-act-20261225/release/act/`:

- `act-r62-preflight.log` `e9856236a3a3fd9f`
- `act-r62-image.log` `6f911e5f669a1195`
- `act-r62-converter.log` `1d26430c5f880d07`
- `act-r62-files-key.log` `00f438b12de4607d`
- `model-access-20261225T034751Z.txt` `cba258a9f35287f7`
- `act-r62-preflight-before-app.log` `e2c170b6f9e59e26`
- `pre-app-r62-a5a5b77aadb8.log` `6a91924333a1f3ca`
- `act-r62-app.log` `30acb935eedd3ec4`
- `act-r62-verify.log` `25179cfc0ffe37fb`
- `post-check-r62-20261225T035951Z.log` `0b8151b2add64585`
- `baseline-r62-before-preflight-20261225T034620Z.txt` `697182877c9adbcb`
- `baseline-r62-pre-app-20261225T034811Z.txt` `135a043645a84563`
- `baseline-r62-after-20261225T035951Z.txt` `c65d5701b2071b87`
- `live-check-20261225T040003Z/summary.json` `b07a9bf12c311b29`
- `ci-revision-final-20261225T034533Z.txt` `c46a7c2ff28b5380`
- `main-diff-r62-20261225T034529Z.console` `5d6a6ef3b43e20fd`

Under `/home/claude/cpt-r62-act-20261225/lead/`:

- `told/told-1.md` `00a05e2f99dbae88`
- `ci/main-reading-20261225T030501Z.txt` `9457cd696e1f4d6c`
- `ci/pr-reading-20261225T030455Z.txt` `af26424d7bae0405`
- `proof/a5a5b77aadb8/result.json` `a6a88747e512dbb5`

## The told messages

- **03:06:06Z** (`told/told-1.md`): stay off, and run no other installer on the server, from 03:20 UTC until told; the window 03:45 to 05:30
  UTC, the install itself about 13 minutes; what it installs, for whom, what was tested and what was not; no AI cost at install, billing off,
  two free checks of the live key; what a switch-back would do; nothing needed from the owner.
- **04:00:49Z** (`told/done.md`): installed, open again, other installers may run; the switch at 7:48 pm Pacific, the site online the whole
  time; "Your passkeys" and "Dictated note"; the safe copy of the key of the stored files, in five steps in a terminal of the owner's own, with the
  fingerprint a right copy answers, and that encryption waits for it; it cost nothing; what the next version holds; made-up patients only,
  and what that waits for; the fuller test at about $7.50, on the owner's word.

The owner sent no message between them.
