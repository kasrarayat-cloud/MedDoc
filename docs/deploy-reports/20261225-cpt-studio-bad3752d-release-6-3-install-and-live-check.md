# CPT Studio release 6.3 (a5a5b77aadb8 to bad3752da371): an addendum to a signed document, the practice's letterhead, and Dictation on phones and in current Chrome, Edge, Firefox and Safari, installed live on 2026-12-25

**Outcome.** Release 6.3 was installed on 2026-12-25 in its told window (10:55 to 12:45 UTC), under one declaration and through the
ruled-act door, each phase's receipt read before the next. It brings the people who use CPT Studio four things. A doctor who finds a mistake
in a document they signed, or has something to add, dictates an addendum: a document of its own, signed on its own, that names the first and
leaves it as it is (DA-18). An owner of the account sets the address, the phone and the fax that print under the practice's name on what is
signed from then on, and every member can copy the text of a signed document that was not coded with one button (DA-19). And Dictation
works in current Chrome, Edge, Firefox and Safari, on a phone and on a tablet, where it had been for desktop Chrome and Edge alone (DA-20).
The page of a coded dictated note says when an addendum to it was signed, opens it, and says that the codes are made without it
(docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md, DA-18 to DA-20).

The blue/green switch went from 9150 to 9151 at 11:03:24Z (app's S3), with 1,241 samples of the site, every one 200. Two migrations ran: two nullable columns and one new
table, and no row was written with them. No coding model, prompt or request, no setting, no reference row, no image input and no
provisioning moved, as declared; what Dictation's agents are told moved for an addendum alone. The client build moved, so a page left open
asks once to be reloaded. The post-check: exit 0 on every part, 0 unexpected differences. The live check: 95 of 95. Billing stayed off. Dictation is on in all ten
practices, as before.

The act proves which code live runs, that its new table and columns are there and hold nothing, that Dictation's library and its agents load
there, and that the web and the worker alone are given the file of the key of the stored files. For it no dictation was made on live, no
addendum signed and no practice's details set: what stands for those is the tests and the rehearsal. Nor has a person made one yet: a read-only reading of the live database at 12:04:22Z counts 245 documents, the
  newest of 2026-12-22 17:02Z, none since the switch; no job waiting or running; no dictation, no addendum, no signature, no practice detail and no file key.
  All four containers ran without a restart.

## The revision, the declaration and the citations

- **The revision:** `bad3752da371540c477501a6ecbe90790bb92a3a`, the merge commit of PR #1622 (2026-12-25, 08:56:10Z), its tree the head `546536663479`'s; release 6.3's first two pull requests, #1618 and #1621, are ancestors of it. On main at the revision, each on its first attempt: secrets-scan 51758887632, CI 51758887628 and
  cpt-studio 51758887738 (ended 10:07:06Z: 5,712 Django tests, 31 skipped, and every other step); the pull request's own long run 51755550264 had passed on
  the same tree. CI skips the tests that need a browser: they ran here on that tree, 94 tests in 27 pieces, all passed, and Dictation's page nine times,
  three in each of the engines of Chromium, Firefox and WebKit, all passed. The page-speed test, which CI does not run either, passed 17 of 18: V16 failed
  through its own rule, which counted a finished download that the page had let go of as a failure; the page had drawn the right file in every repeat, and the
  corrected test comes with the change after this release.
- **The declaration:** docs/foundation/mutations/20261225-cpt-studio-release-6-3-install.md, commit `3e2fb2b46029` (10:32:26Z), PR
  #1623, merged 11:00:36Z as `04db802df86d`: committed 28 min 46 s before the act's first phase, merged 36 s before it. The four checks main requires had passed on its head `3e2fb2b46029` (CI 51771073009, the last of them at 10:58:24Z). The merge commit's own runs passed too: secrets-scan 51774438617 at 11:01:18Z, and CI 51774438648 at 11:28:51Z, after the act: the merge moves papers alone, and `MAIN_DIFF` read 0 before and after it.
- **The package:** its own runner - tests: 19 of 19 exited 0; checks: 2345 of 2345 passed; summary sha256 c5f08f86e43d6d06 -, its 436 breakages all caught, the rehearsal passed at the revision.
  Two reviewers who read a frozen copy found eighteen things, sixteen of them different, all true, none in the application and none above low; all were put
  right before the package named its revision. The three pull requests had reviewers of their own: on the addendum and the letterhead twenty-one different
  things, then seven, then six; on the page for phones and other browsers fifteen, then twelve, twelve and three; on the accuracy test and what the agents are
  told of an addendum twelve, then five, four and two; each was read again by the lead and put right, or written down as a known limit (DECISIONS D1318
  to D1322). In the package's own proof every breakage was caught by its own check in one run, none cut off.

## The act, in order

| step | ended (UTC) | read |
|---|---|---|
| the reading against the Baseline | 11:01:08 | BASELINE PASS: 442 rows exactly, 40 coding rows as a finished coding moves them, 1 that may only grow, 1 that may only fall |
| preflight | 11:01:24 | exit 0 |
| image | 11:02:00 | exit 0, `sha256:9bc6b5dfaba8` |
| converter | 11:02:16 | exit 0, replaced and healthy |
| the two free token counts | 11:02:24 | `COUNTED: claude-opus-5-6 answers this key`, `COUNTED: claude-haiku-5-5 answers this key` |
| preflight again | 11:02:37 | exit 0 |
| pre-app | 11:02:52 | PRE-APP PASS: no job active, no run reserved, sending or unknown, 0 dictations on live; the two migrations pending, their table and columns absent; the running pair holding the key of the stored files; the library and the four agents read in the image |
| app | 11:13:46 | exit 0; one migrate, S1 11:03:19, S2 11:03:22, S3 11:03:24, S4 11:03:28, S5 11:03:38, S6 11:13:39; the old pair's drain ran to its bound, 0 connections left |
| verify | 11:15:14 | exit 0 |
| post-check | 11:15:25 | exit 0, 0 unexpected differences |
| live check | 11:15:32 | 95 of 95 |

From the image's start (11:01:29Z) to verify's end: 13 min 45 s, 600 s of them the wait for the old web's
connections, with the new pair already serving.

## Each declared line against what was read

- **Database deltas:** eight rows declared, what the two migrations move and nothing else: `r42_migrations dictation` 9 to 11; `r42_migration_last dictation` 0009_signature_passkey to 0011_practice_details; `r42_content_types dictation` 1 more; `r42_permissions dictation` 4 more; `r42_indexes dictation` 4 more; `r63_table dictation_practicedetails` absent to 0; `r63_column dictation_dictation.adds_to_id` absent to uuid/null/none; `r63_column dictation_notesignature.practice_details_id` absent to int8/null/none.
  Read once before the act: 442 rows equal exactly, 40 coding rows as a member's finished
  coding moves them, and what may move by itself: r42_security_events dictation.sweep: 50851 -> 50911; r43_bulk_rate: 0 -> 0. After it, 0 unexpected differences.
- **The key of the stored files:** release 6.2's act made it, and this one gave it to the new pair. Read by the post-check:
  app's receipt says files_key true; the web and the worker each hold it read-only at /run/cpt-studio/files-kek.env with CPT_STUDIO_FILES_KEK_FILE naming it, the converter and the database neither; no practice has a file key (nothing is sealed yet)
- **Dictation's library and agents**, read in the image before the switch: 51 groups (49 specialties, the general documents, the schedules) with 510 kinds, as release 6.2's; `claude-haiku-5-5`
  hears the kind, `claude-opus-5-6` writes, checks and corrects. Dictations on live before the switch: 0.
- **The AI provider's live key:** one free token count each of claude-opus-5-6 and claude-haiku-5-5 with the installed key, both answered at 11:02:24Z
  (`model-access-20261225T110220Z.txt`).
- **The static files:** app.js, dictation.js, dictation-worklet.js and dictation.css move and signed.js is new, each served by this tree's own
  hash; every other one is release 6.2's. The client build is customer-2026-12-27, and a page of release 6.2 is told to reload, read by the
  live check.
- **The nine coding models**, in app's receipt, the web and the worker, each once, as release 6.2 left them:
  `CPT_STUDIO_MODEL_READER`, `CPT_STUDIO_MODEL_CHECKER`, `CPT_STUDIO_MODEL_QUOTE_CHECK`, `CPT_STUDIO_MODEL_SPECIALTY`, `CPT_STUDIO_MODEL_ANESTHESIA`, `CPT_STUDIO_MODEL_ANSWERED` are `claude-opus-5-6`;
  `CPT_STUDIO_CODER_MODEL`, `CPT_STUDIO_MODEL_ANSWER`, `CPT_STUDIO_MODEL_DATE` are `claude-fable-5-2`.
- **The no-swap limit:** web 1,073,741,824, worker 2,684,354,560 and converter 1,610,612,736 bytes, each with swap.max 0 in its own cgroup and
  `MemorySwapMax=1` in its systemd unit, which outlives a daemon-reload: read by the post-check.
- **Declared unmoved:** the seven feature settings; 8 documents at once and the 25-dollar ceiling; the worker's 2,560 MB; billing off;
  Dictation's settings and modes; every workspace's switch row; the clinical counts; the database container; the ingress (quillmd-cpt
  the revision's stage for 9151) and the co-tenants.

## The documents coded before the install

245 uploads, 156 of them coded, in 196 coding rounds; 30 rounds hold a page check (the reading app ran on).

Their codes, statuses, answers, page checks and decisions did not move, and nothing was sent again.

## The access report (S3 + 1 h)

windows (act, app's receipt app-20261225T111345247596Z.json: S1 2026-12-25T11:03:19Z, S3 2026-12-25T11:03:24Z, the availability record to 2026-12-25T11:13:39Z): the hour before 2026-12-25T10:03:19Z .. 2026-12-25T11:03:19Z; the new web's first hour, from S3 2026-12-25T11:03:24Z .. 2026-12-25T12:03:24Z
read whole: 2 file(s), cpt-studio-access.log, cpt-studio-access.log.1; the earliest line read 2026-12-24T00:05:01; lines without a time in the cpt_studio form (not counted): 0
== the hour before: 2026-12-25T10:03:19Z .. 2026-12-25T11:03:19Z
  cpt: 5 requests; 2xx 3, 3xx 2, 4xx 0, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /login/: 3, p50 7 ms, p95 7 ms
    HEAD /: 2, p50 4 ms, p95 5 ms
  admin: 15 requests; 2xx 0, 3xx 15, 4xx 0, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /: 12, p50 4 ms, p95 11 ms
    HEAD /: 3, p50 3 ms, p95 3 ms
  other: no request
== the hour after: 2026-12-25T11:03:24Z .. 2026-12-25T12:03:24Z
  cpt: 1355 requests; 2xx 1304, 3xx 8, 4xx 43, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /health/: 1243, p50 3 ms, p95 4 ms
    GET /login/: 43, p50 4 ms, p95 7 ms
    GET other: 15, p50 7 ms, p95 8 ms
    HEAD /static/*: 14, p50 2 ms, p95 3 ms
    GET /: 3, p50 6 ms, p95 69 ms
    GET /api/bulk: 3, p50 32 ms, p95 59 ms
    GET /api/session: 3, p50 26 ms, p95 64 ms
    GET /api/dictation-passkeys: 2, p50 4 ms, p95 11 ms
    GET /api/dictation-passkeys/options: 2, p50 4 ms, p95 11 ms
    GET /api/dictation-practice-details: 2, p50 4 ms, p95 13 ms
    GET /api/dictations: 2, p50 2 ms, p95 12 ms
    GET /api/dictations/{id}/sign-options: 2, p50 6 ms, p95 11 ms
    GET /dictation: 2, p50 3 ms, p95 6 ms
    GET /dictation/: 2, p50 3 ms, p95 38 ms
    GET /ops/: 2, p50 5 ms, p95 7 ms
    GET /signed/: 2, p50 3 ms, p95 45 ms
    GET /signed/{id}/docx: 2, p50 3 ms, p95 11 ms
    GET /signed/{id}/pdf: 2, p50 3 ms, p95 10 ms
    GET /signed/{id}/text: 2, p50 3 ms, p95 11 ms
    GET /api/billing: 1, p50 8 ms, p95 8 ms
    GET /api/billing/activity.csv: 1, p50 7 ms, p95 7 ms
    GET /api/encounters: 1, p50 3 ms, p95 3 ms
    GET /ops/billing: 1, p50 7 ms, p95 7 ms
    GET /static/*: 1, p50 3 ms, p95 3 ms
    POST /login/: 1, p50 182 ms, p95 182 ms
    POST /logout/: 1, p50 14 ms, p95 14 ms
  admin: 47 requests; 2xx 18, 3xx 23, 4xx 6, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /: 15, p50 3 ms, p95 21 ms
    GET /health/: 9, p50 3 ms, p95 6 ms
    HEAD /: 6, p50 2 ms, p95 3 ms
    GET /static/*: 4, p50 3 ms, p95 4 ms
    HEAD /static/*: 4, p50 2 ms, p95 3 ms
    GET /api/session: 3, p50 3 ms, p95 6 ms
    GET /login/: 3, p50 6 ms, p95 6 ms
    GET /ops/people: 1, p50 2 ms, p95 2 ms
    GET /ops/people/{id}/passkeys: 1, p50 2 ms, p95 2 ms
    GET other: 1, p50 5 ms, p95 5 ms
  other: no request
== 5xx, every host, every request but /health/ (9.8 as the lead's ruling R3P-1, D-R2-55: a count, never a rate)
  the new web's first hour, from S3: 0
  the hour before S1 (context only, never judged): 0
  every request to /health/ set aside, never counted here: the hour after 1252 (5xx 0), the hour before 0 (5xx 0); the availability record to 2026-12-25T11:13:39Z
no 5xx from the new web in its first hour, from S3, to any request but /health/ (the hour before 0, context only); /health/ 5xx after the availability record's end: 0: none to judge

## The cost

- **At install: nothing.** Two free token counts; no document, no dictation, nothing generated.
- **After it:** a coding costs what it did, and so does a dictated note: 3 to 16 US cents of AI in release 6.0's test, about 9 on average,
  the speech aside.
- **What was tried with the real agents:** no request of coding moved, and for every document but an addendum no sentence an agent is told,
  so release 6.0's test stands with its limits (DECISIONS D1305, D1307). What was tried of an addendum, by the
  declaration's ADDENDA_TESTED: nothing: no addendum has been written or checked by the real agents yet (nothing was sent to a paid service; by hand with fresh agents on 2026-12-25, on the final wording: twelve made-up addenda (the four of the set and eight more, seven of those with earlier addenda) and five planted documents: every fact right, ten of ten planted mistakes found; five addenda with one mistake each given to the checking agent alone: all found).

## Deviations and findings

- **None from the declaration in force.** The drain ran to the installer's own bound of 600 s: no connection was left to the old web,
  and one old nginx worker was still shutting down (`bounded_out` true). The new pair served from 11:03:24Z throughout.

## Known limits

The declaration's Known limits and What is not claimed stand as written. The ones to remember first:

- **Dictation was tried in the engines of Chrome, Firefox and Safari on this server, not on a real phone or tablet**: what a call or a lock
  does in mid-sentence, and an iPhone's own questions for the microphone and the passkey, nobody has seen yet;
- **an addendum is never coded**, and a document is not coded again together with its addenda: where one changes what was done, no code
  changes, and the page of the coded document says so. Only the doctor who signed a document adds to it;
- **nothing checks an address, a phone or a fax**: they print as an owner of the account typed them;
- **a passkey was set up and used in Chromium with a device that the browser plays**, not yet with a person's own phone or computer;
- **the key of the stored files is held and not used**: nothing is sealed yet, and until the owner has their safe copy it is on this server alone;
- **the legal hold and a recording's key have still never been used on live**, and what a hold keeps is kept on this server alone: no copy
  of the database is made on a schedule, and none was made for this act;
- **the agents were tested on twelve whole made-up dictations** before release 6.0, read by one reader who is no doctor. In 41 of the 49
  specialties no whole note was written by the real agents; a change asked for in words, a correction inside a whole run and the check of
  a document the doctor wrote were not tried either;
- **made-up patients only**, until the five items of `cpt-studio/dictation/owed.py` are done and the contracts with the two vendors
  are signed.

## The switch-back pair

Release 6.2's, `a5a5b77aadb8`, image `sha256:bebef15ee2c4`, kept and read by the post-check. The way back is
`act_r63.sh switch-back`: `switchback_read_r63.sh` first, then a decision file, then the pair on 9150 (RUNBOOK-r63.md, item 12), with
the same nine models and the key of the stored files. It is refused while a coding answer is unknown, once a practice has a key for its
files, and while the key's own file does not stand as it was made. The new table and columns stay, and release 6.2 does not read them.
Passkeys are asked for there as here. A signed addendum stays a signed document of its own there; one that is not signed yet is an ordinary
dictation there, so its doctor is told to discard it and to dictate it again after the next forward install. What is signed there prints the
practice's name alone, and the page says that Dictation is for desktop Chrome and Edge. A document is disposed of from this release's
checkout as long as that pair serves (ops/INSTALL.md). Dictation Studio sends nothing until that install; a note made by release 6.3 opens
there; a step whose send is out is finished first, while one still in line ends there with nothing sent, to be asked for again after a
forward install. A document whose check was in line is marked as not checked, and its doctor compares it themself before they sign it. It
lets a document whose coding reads have begun finish, and stops the ones queued or still in the specialty check, each to go on only by a
person's Resume. Rehearsed on the test copy, not run on live.

## What is left

- The release that switches the sealing of stored files on, once the owner has said that their safe copy of the key is kept (cpt-studio/ops/INSTALL.md, "The key of the stored files").
- The five items of cpt-studio/dictation/owed.py, that release among them, before Dictation takes a real patient; and the two contracts only the owner can sign.
- Dictation tried on a real phone and a real tablet: a call or a lock in mid-sentence, and an iPhone's own questions for the microphone and the passkey (DA-20).
- Pillow's advisory CVE-2026-137940 stays set aside by its id until 13.1.0 can be pinned; the older QuillMD application takes pypdf 7.2.0 or later in a change of its own.
- **The next release:** an addendum signed after its note was coded is shown on that note's own page, and "Signed documents" lists it with a link to the
  coded document. The start page, the documents list, the approval's box and the coding report will name it too (built, in review). The declaration's known limit names the note's own page
  only: "Signed documents" was left out there.
- **The release that seals the stored files** waits for the owner's checked copy of the key.
- After the host's next daemon-reload: memory.swap.max of all four containers, read once more.

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Under `/home/claude/cpt-studio-install-20261023/`:

- `app-20261225T110300073842Z-01-migrate.log` `ae7fca4c24e17cb1`
- `app-20261225T110300073842Z-02-nginx-t.log` `ca33e751342fe6f1`
- `app-20261225T111345247596Z.json` `bd101cffd8a92a39`
- `converter-20261225T110214013423Z.json` `12468377ad0810bc`
- `image-20261225T110129772640Z-01-docker-build.log` `d77a72406be28985`
- `image-20261225T110155333141Z.json` `dba5ff788dcb10a6`
- `preflight-20261225T110113313747Z-01-nginx-t.log` `8ad520e289532eff`
- `preflight-20261225T110119139122Z.json` `3f2885f7abae56e8`
- `preflight-20261225T110227121885Z-01-nginx-t.log` `6e7025f6ca97914b`
- `preflight-20261225T110233443767Z.json` `b26a03d82731c040`
- `verify-20261225T111510265829Z.json` `1e9abf462d7ad226`

Under `/home/claude/cpt-r63-act-20261225/release/act/`:

- `act-r63-preflight.log` `7f680f1f0d1bd9bb`
- `act-r63-image.log` `7a49f96821ea4b75`
- `act-r63-converter.log` `50e70544ac27dca2`
- `model-access-20261225T110220Z.txt` `4111939efe5a352a`
- `act-r63-preflight-before-app.log` `9fb46f36fddc0568`
- `pre-app-r63-bad3752da371.log` `7c1597f6dc62072b`
- `act-r63-app.log` `69f5a8d5d71c8c5b`
- `act-r63-verify.log` `126d213d245ef78c`
- `post-check-r63-20261225T111514Z.log` `1e3fb2b9545d5097`
- `baseline-r63-before-preflight-20261225T110105Z.txt` `5d19f5b0f58b41f9`
- `baseline-r63-pre-app-20261225T110241Z.txt` `82e9390ca2bf8f5c`
- `baseline-r63-after-20261225T111515Z.txt` `cbf73d34d426b59d`
- `live-check-20261225T111529Z/summary.json` `cfcbb7f10f7f653b`
- `ci-revision-final-20261225T110049Z.txt` `86836fe4c911ce52`
- `main-diff-r63-20261225T110044Z.console` `e418a381a8990636`

Under `/home/claude/cpt-r63-act-20261225/lead/`:

- `told/told-1.md` `d414219b72df69ed`
- `ci/main-reading-20261225T100733Z.txt` `3934432650baeb90`
- `ci/pr-reading-20261225T100727Z.txt` `851f12937b39e13b`
- `proof/bad3752da371/result.json` `dc1d479df89a0e82`

## The told messages

- **10:10:50Z** (`told/told-1.md`): stay off, and run no other installer on the server, from 10:30 UTC until told; the window 10:55 to 12:45
  UTC, the install itself about 13 minutes; what it installs, for whom, what was tested and what was not; no AI cost at install, billing off, two free checks
  of the live key; what a switch-back would do; nothing needed from the owner for this install, the copy of the key of the stored files still to be saved.
- **11:16:57Z** (`told/done.md`): installed, open again, other installers may run; the switch at 3:03 am Pacific, the site online the whole
  time; the addendum, Dictation on phones and in Safari and Firefox, "Copy text"; that an addendum to a coded note is shown on that note's own page only
  until the next update (incomplete, and corrected to the owner at 11:36:56Z, `told/correction.md`: "Signed documents" lists every signed addendum too, newest first, with a link to the coded note); "Practice details", once in each account; it cost nothing; the copy of the key with its check code; made-up patients
  only, and what that waits for.

The owner sent no message between them.
