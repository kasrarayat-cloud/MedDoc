# CPT Studio release 6.7 (9235e9418ec5 to 4eea83461485): an unsigned visit or dictation discarded at any moment, installed live on 2026-12-27

**Outcome.** Release 6.7 was installed on 2026-12-27 in its told window (00:30 to 02:30 UTC), under one declaration and through the
ruled-act door, each phase's receipt read before the next. Until now a doctor's Discard was refused while a visit or a dictation was being sent
to the speech service, or its note was being written or checked. Now it is taken at any moment, and the visit or the dictation is gone at once,
its recording deleted with it. What was already sent cannot be called back: it is paid for, its answer is thrown away, and until that answer has
come a row without a word of the visit stands in for it, which counts the cost. Beside that, small things of the Dictation page were put right
(docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md, DA-22).

The blue/green switch went from 9150 to 9151 at 00:44:57Z (app's S3), with 1,242 samples of the site, every one 200. The release is code alone: no migration, no
declared row, no address, no setting, no audit event and nothing of the installer; no coding model, prompt or request, nothing that Dictation's
agents are told, no reference row, no image input and no provisioning moved, as declared. The client build stayed, so an open page went on. The post-check:
exit 0 on every part, 0 unexpected differences. The live check: 103 of 103. Billing stayed off. Dictation is on in all ten practices, as before.

The act proves which code live runs, that Dictation's library and its agents load there, and that the web and the worker alone are given the
file of the key of the stored files. For it nothing was discarded on live, no dictation made, no visit recorded, no addendum signed and no report
drawn: what stands for those is the tests and the rehearsal. Nor has a person made one yet: read-only readings of the live database at 01:47:10Z and 01:47:19Z, an hour after the switch, count 245 documents, the
newest of 2026-12-22 17:02Z, none since the switch; no job waiting or running and none made since; no dictation, no visit, no addendum, no signature, nothing discarded, no practice
detail and no file key. All four containers ran without a restart, each with swap.max 0 in its own cgroup.

## The revision, the declaration and the citations

- **The revision:** `4eea83461485e5487a26592362834c726244ac1f`, the merge commit of PR #1640 (2026-12-26, 23:06:45Z, of the head `63472a24370d`), its tree the one that the pull request's own runs checked out; on main at the revision, each on its first attempt: secrets-scan 52022514833, CI 52022514805 (ended 23:36:36Z) and
  cpt-studio 52022514845 (ended 23:20:20Z: 5,987 Django tests, 31 skipped, and every other step). The long run of pull request #1639 (the Discard), 52019559417, had passed at
  its second attempt: in the first, one test (`tests.test_bounded`) was red, since its own process still held memory that the tests before it had freed; that was made to happen here
  on purpose too, and the next small release cures the test. CI skips the tests that need a browser: they ran here on the same tree, 128 tests in 48 pieces, all green the first time, 1,390 page tests and the
  walk's 183 steps, and Dictation's pages and a visit's twenty walks in the engines of Firefox and WebKit too, 20 of 20 in each. The page-speed test, which CI does not
  run either, passed 18 of 18.
- **The declaration:** docs/foundation/mutations/20261227-cpt-studio-release-6-7-install.md, commit `ccb827016c28` (00:36:14Z), PR
  #1641, merged 00:41:36Z as `24fddf47323a`: committed 6 min 35 s before the act's first phase, merged 1 min 13 s before it. The four checks main requires had passed on its head `ccb827016c28` (CI 52032438540, the last of them at 00:41:16Z). The merge commit's own runs passed too: secrets-scan 52033021324 at 00:42:19Z, and CI 52033021473 at 01:01:55Z, after the act: the merge moves papers alone, and `MAIN_DIFF` read 0 before the commit, before the merge and on the merge commit.
- **The package:** its own runner - tests: 19 of 19 exited 0; checks: 2449 of 2449 passed; summary sha256 88f52056f0527673 -, its 508 breakages all caught, the rehearsal passed at the revision.
  The Discard was read by three readers told to refute it, with a skeptic each (18 points, all low, 10 repaired before the merge), the Dictation page and what goes with it
  by three more with a skeptic each (24 points, 4 medium and 20 low, 12 repaired before the merge); none was high, and the others stand among the declaration's known limits or on the list of
  the next small release (DECISIONS D1356). The package was read by two reviewers told to refute it: fourteen points, three low and eleven of words, each looked up by the lead,
  none that stopped the act; papers were corrected, no script moved. Its scripts are release 6.6's, moved by a derivation that names each change. Its whole proof ran twice: the first
  time 506 of 508 breakages were caught by their own check, and the two others were mistakes in the list of breakages itself (one was caught by the check beside the one it names, one
  changed nothing at all). Both rows put right, the package sealed again and the whole proof run again: 19 of 19 programs, 2,449 of 2,449 checks, 508 of 508 breakages. The one
  rehearsal at the revision passed, every load sample answered.

## The act, in order

| step | ended (UTC) | read |
|---|---|---|
| the reading against the Baseline | 00:42:44 | BASELINE PASS: 446 rows exactly, 40 coding rows as a finished coding moves them, 1 that may only grow, 1 that may only fall |
| preflight | 00:43:00 | exit 0 |
| image | 00:43:34 | exit 0, `sha256:99529d2b757f` |
| converter | 00:43:53 | exit 0, replaced and healthy |
| the two free token counts | 00:43:57 | `COUNTED: claude-opus-5-6 answers this key`, `COUNTED: claude-haiku-5-5 answers this key` |
| preflight again | 00:44:13 | exit 0 |
| pre-app | 00:44:25 | PRE-APP PASS: no job active, no run reserved, sending or unknown, 0 dictations on live; no migration pending; the running pair holding the key of the stored files; the library and the four agents read in the image |
| app | 00:55:24 | exit 0; one migrate, S1 00:44:51, S2 00:44:55, S3 00:44:57, S4 00:45:01, S5 00:45:10, S6 00:55:12; the old pair's drain ran to its bound, 0 connections left |
| verify | 00:55:50 | exit 0 |
| post-check | 00:56:07 | exit 0, 0 unexpected differences |
| live check | 00:56:15 | 103 of 103 |

From the image's start (00:43:03Z) to verify's end: 12 min 47 s, 601 s of them the wait for the old web's
connections, with the new pair already serving.

## Each declared line against what was read

- **Database deltas:** no row declared, and none moved but the ones set aside.
  Read once before the act: 446 rows equal exactly, 40 coding rows as a member's finished
  coding moves them, and what may move by itself: r42_security_events dictation.sweep: 55401 -> 55419; r43_bulk_rate: 0 -> 0. After it, 0 unexpected differences.
- **The key of the stored files:** release 6.2's act made it, and this one gave it to the new pair. Read by the post-check:
  app's receipt says files_key true; the web and the worker each hold it read-only at /run/cpt-studio/files-kek.env with CPT_STUDIO_FILES_KEK_FILE naming it, the converter and the database neither; no practice has a file key (nothing is sealed yet)
- **Dictation's library and agents**, read in the image before the switch: 51 groups (49 specialties, the general documents, the schedules) with 510 kinds, as release 6.6's; `claude-haiku-5-5`
  hears the kind, `claude-opus-5-6` writes, checks and corrects. Dictations on live before the switch: 0.
- **The AI provider's live key:** one free token count each of claude-opus-5-6 and claude-haiku-5-5 with the installed key, both answered at 00:43:57Z
  (`model-access-20261227T004353Z.txt`).
- **The static files:** app.js, ops_session.js, dictation.js and dictation.css move, each served by this tree's own hash; every other one is
  release 6.6's. The client build is customer-2026-12-30 on both sides, read by the live check.
- **The nine coding models**, in app's receipt, the web and the worker, each once, as release 6.6 left them:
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

windows (act, app's receipt app-20261227T005518710996Z.json: S1 2026-12-27T00:44:51Z, S3 2026-12-27T00:44:57Z, the availability record to 2026-12-27T00:55:12Z): the hour before 2026-12-26T23:44:51Z .. 2026-12-27T00:44:51Z; the new web's first hour, from S3 2026-12-27T00:44:57Z .. 2026-12-27T01:44:57Z
read whole: 3 file(s), cpt-studio-access.log, cpt-studio-access.log.1, cpt-studio-access.log.2.gz; the earliest line read 2026-12-25T00:00:50; lines without a time in the cpt_studio form (not counted): 0
== the hour before: 2026-12-26T23:44:51Z .. 2026-12-27T00:44:51Z
  cpt: 3 requests; 2xx 1, 3xx 2, 4xx 0, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    HEAD /: 2, p50 6 ms, p95 6 ms
    GET /login/: 1, p50 9 ms, p95 9 ms
  admin: 43 requests; 2xx 2, 3xx 16, 4xx 25, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET other: 25, p50 5 ms, p95 10 ms
    GET /: 14, p50 6 ms, p95 12 ms
    GET /login/: 2, p50 10 ms, p95 20 ms
    HEAD /: 2, p50 3 ms, p95 6 ms
  other: no request
== the hour after: 2026-12-27T00:44:57Z .. 2026-12-27T01:44:57Z
  cpt: 1355 requests; 2xx 1295, 3xx 8, 4xx 52, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /health/: 1250, p50 4 ms, p95 5 ms
    GET /login/: 26, p50 4 ms, p95 6 ms
    GET other: 16, p50 7 ms, p95 10 ms
    HEAD /static/*: 14, p50 2 ms, p95 3 ms
    GET /: 3, p50 7 ms, p95 86 ms
    GET /api/bulk: 3, p50 55 ms, p95 85 ms
    GET /api/encounters: 3, p50 3 ms, p95 35 ms
    GET /api/session: 3, p50 7 ms, p95 19 ms
    GET /api/dictation-passkeys: 2, p50 5 ms, p95 26 ms
    GET /api/dictation-passkeys/options: 2, p50 4 ms, p95 11 ms
    GET /api/dictation-practice-details: 2, p50 3 ms, p95 12 ms
    GET /api/dictations: 2, p50 4 ms, p95 12 ms
    GET /api/dictations/{id}/sign-options: 2, p50 4 ms, p95 12 ms
    GET /api/dictations/{id}/words: 2, p50 3 ms, p95 12 ms
    GET /api/encounters/{id}/addenda: 2, p50 3 ms, p95 9 ms
    GET /dictation: 2, p50 5 ms, p95 22 ms
    GET /dictation/: 2, p50 4 ms, p95 15 ms
    GET /ops/: 2, p50 7 ms, p95 8 ms
    GET /signed/: 2, p50 4 ms, p95 41 ms
    GET /signed/{id}/docx: 2, p50 4 ms, p95 20 ms
    GET /signed/{id}/pdf: 2, p50 4 ms, p95 16 ms
    GET /signed/{id}/text: 2, p50 3 ms, p95 12 ms
    POST /api/encounters/{id}/addenda: 2, p50 8 ms, p95 15 ms
    GET /api/billing: 1, p50 8 ms, p95 8 ms
    GET /api/billing/activity.csv: 1, p50 7 ms, p95 7 ms
    GET /ops/billing: 1, p50 8 ms, p95 8 ms
    GET /static/*: 1, p50 4 ms, p95 4 ms
    POST /api/encounters/{id}/retry: 1, p50 6 ms, p95 6 ms
    POST /login/: 1, p50 212 ms, p95 212 ms
    POST /logout/: 1, p50 12 ms, p95 12 ms
  admin: 80 requests; 2xx 20, 3xx 22, 4xx 38, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET other: 32, p50 3 ms, p95 6 ms
    GET /: 15, p50 5 ms, p95 23 ms
    GET /health/: 9, p50 4 ms, p95 6 ms
    GET /login/: 5, p50 6 ms, p95 9 ms
    GET /static/*: 5, p50 3 ms, p95 4 ms
    HEAD /: 5, p50 2 ms, p95 5 ms
    HEAD /static/*: 4, p50 2 ms, p95 2 ms
    GET /api/session: 3, p50 3 ms, p95 5 ms
    GET /ops/people: 1, p50 3 ms, p95 3 ms
    GET /ops/people/{id}/passkeys: 1, p50 2 ms, p95 2 ms
  other: no request
== 5xx, every host, every request but /health/ (9.8 as the lead's ruling R3P-1, D-R2-55: a count, never a rate)
  the new web's first hour, from S3: 0
  the hour before S1 (context only, never judged): 0
  every request to /health/ set aside, never counted here: the hour after 1259 (5xx 0), the hour before 0 (5xx 0); the availability record to 2026-12-27T00:55:12Z
no 5xx from the new web in its first hour, from S3, to any request but /health/ (the hour before 0, context only); /health/ 5xx after the availability record's end: 0: none to judge

## The cost

- **At install: nothing.** Two free token counts; no document, no dictation, nothing generated.
- **After it:** a coding costs what it did, and so does a dictated note: 3 to 16 US cents of AI in release 6.0's test, about 9 on average,
  the speech aside. A note coded again with its addendum is one coding review more; the practice is not charged for it. A recorded visit is new money: 30 to 80
  US cents before coding for one of 20 minutes, reckoned from the vendors' prices and not measured, and never more than 12 US dollars. What
  was already sent when a doctor discards one is paid for; nothing more is sent for it.
- **What was tried with the real agents:** nothing for this release: no request of coding and none of Dictation moved.
  Release 6.0's test stands with its limits (DECISIONS D1305, D1307), and what was tried of an addendum, by the declaration's ADDENDA_TESTED:
  nothing: no test has sent an addendum to the real agents yet (nothing was sent to a paid service; every request of the agents, those about an addendum among
  them, is release 6.6's to the byte (120 made-up dictations with their addenda, drawn from both releases' own trees and compared on 2026-12-26: 1,339 requests,
  1,201,898 values, nothing differs); the correcting agent's one sentence and one line that release 6.6 brought were tried by hand with fresh agents on
  2026-12-26 on 22 corrected dictation notes, none of them an addendum; the addenda themselves were tried by hand on 2026-12-25 with every other word these
  agents still get: twelve made-up ones and five planted documents, every fact right, ten of ten planted mistakes found).

## Deviations and findings

- **None from the declaration in force.** The drain ran to the installer's own bound of 600 s: no connection was left to the old web,
  and two old nginx workers were still shutting down (`bounded_out` true). The new pair served from 00:44:57Z throughout.

## Known limits

The declaration's Known limits and What is not claimed stand as written. The ones to remember first:

- **what was sent when a doctor discards one is paid for, and the company has it already**: its answer is thrown away, and an agent's free count
  of the words may still go out;
- **a visit cannot be recorded again**: what the microphone did not hear is not in the note, and the page says where, and how long wherever it can
  know;
- **no real send of a visit was made**: whether the speech service tells the voices apart, what that costs and how the live AI writes a visit's
  note are not known. What was tried was tried with stand-ins, free of charge; so the note is read against what was said before it is signed;
- **Dictation was tried in the engines of Chrome, Firefox and Safari on this server, not on a real phone or tablet**: what a call or a lock
  does in mid-sentence, and an iPhone's own questions for the microphone and the passkey, nobody has seen yet;
- **an addendum is not coded by itself**: where one changes what was done, a person has the note coded again with it. Whether the live coder
  follows an addendum has not been tried with a paid request, so the new codes are read beside the addendum before they are approved. Nobody is
  sent a message of an addendum, and a report that was downloaded before says nothing. Only the doctor who signed a document adds to it;
- **nothing checks an address, a phone or a fax**: they print as an owner of the account typed them;
- **a passkey was set up and used in Chromium with a device that the browser plays**, not yet with a person's own phone or computer;
- **the key of the stored files is held and not used**: nothing is sealed yet, and until the owner has their safe copy it is on this server alone;
- **the legal hold and a recording's key have still never been used on live**, and what a hold keeps is kept on this server alone: no copy
  of the database is made on a schedule, and none was made for this act;
- **the agents were tested on twelve whole made-up dictations** before release 6.0, read by one reader who is no doctor. In 41 of the 49
  specialties no whole note was written by the real agents; a change asked for in words, a correction inside a whole run and the check of
  a document the doctor wrote were not tried either;
- **made-up patients only**, until the items of `cpt-studio/dictation/owed.py` are done, for a visit those of its own list too, and the contracts
  with the two vendors are signed.

## The switch-back pair

Release 6.6's, `9235e9418ec5`, image `sha256:93b7725b03b4`, kept and read by the post-check. The way back is
`act_r67.sh switch-back`: `switchback_read_r67.sh` first, then a decision file, then the pair on 9150 (RUNBOOK-r67.md, item 12), with
the same nine models and the key of the stored files. It is refused while a coding answer is unknown, once a practice has a key for its
files, and while the key's own file does not stand as it was made. Nothing of the database is undone, because nothing of it was changed: visits,
passkeys, addenda, the letterhead and a note coded again with its addendum are there what they are here. What comes back is the refusal of a
Discard while a step is under way; and the row that such a Discard left here release 6.6 takes away by itself, once its send has ended and no
hold stands. That was tried on one test database with both releases' own code. Dictation Studio sends nothing until the next forward install; a
note made by release 6.7 opens there; a step whose send is out is finished first, while one still in line ends there with nothing sent, to be
asked for again after that install. A document whose check was in line is marked as not checked, and its doctor compares it themself before they
sign it. It lets a document whose coding reads have begun finish, and stops the ones queued or still in the specialty check, each to go on only
by a person's Resume. Rehearsed on the test copy, not run on live.

## What is left

- The release that switches the sealing of stored files on, once the owner has said that their safe copy of the key is kept (cpt-studio/ops/INSTALL.md, "The key of the stored files").
- The items of cpt-studio/dictation/owed.py, that release among them, before Dictation takes a real patient, and those of its list for a visit before one is recorded with a real patient; and the two contracts only the owner can sign.
- A visit's first real sends: its talk written down by the speech service with the voices told apart, and its note by the live agents. Neither has been tried, and the test waits for the owner's word.
- Dictation and a visit tried on a real phone and a real tablet: a call or a lock in mid-sentence, and an iPhone's own questions for the microphone and the passkey (DA-20).
- Pillow's advisory CVE-2026-137940 stays set aside by its id until 13.1.0 can be pinned; the older QuillMD application takes pypdf 7.2.0 or later in a change of its own.
- **The release that seals the stored files** is built, joined with this release and read; its whole proof runs once more on the joined head. It waits for the owner's checked copy of the
  key, and is merged and installed only then.
- **The next small release** holds the small repairs that this one's reviews left (branch `fix/dictation-after-67-20261226`): built, under its one review. It goes out with the
  sealing if the owner's word has come by then, else alone.
- **"Test it"**, the full test of Dictation with the live AI (59 made-up documents, about $8; three or four visits on top, about $2 to $4), waits for the owner's word. The test knows whole visits
  now (pull request #1642, tests and the harness alone). The first answer of the speech service that tells voices apart is looked at before anything else is sent.
- After the host's next daemon-reload: memory.swap.max of all four containers, read once more.

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Under `/home/claude/cpt-studio-install-20261023/`:

- `app-20261227T004432332205Z-01-migrate.log` `3b2acf488803be14`
- `app-20261227T004432332205Z-02-nginx-t.log` `984c298ec1730c67`
- `app-20261227T005518710996Z.json` `1ab29810f8f324e9`
- `converter-20261227T004350603500Z.json` `6630767f395856e9`
- `image-20261227T004303487499Z-01-docker-build.log` `a4901caac271655d`
- `image-20261227T004330119904Z.json` `ee21c50940ea58eb`
- `preflight-20261227T004249843162Z-01-nginx-t.log` `5aa93837f5df8fb3`
- `preflight-20261227T004256784257Z.json` `79060052b3990fcd`
- `preflight-20261227T004403216872Z-01-nginx-t.log` `ba299ac9d8be9aa0`
- `preflight-20261227T004409243175Z.json` `f3bfbdde55f7bb2f`
- `verify-20261227T005546512569Z.json` `e20d17e34b2048de`

Under `/home/claude/cpt-r67-act-20261226/release/act/`:

- `act-r67-preflight.log` `4eec8b296cfb0921`
- `act-r67-image.log` `77a25c077ce3ba7c`
- `act-r67-converter.log` `9ed1c598dcf5246c`
- `model-access-20261227T004353Z.txt` `363a5ee8355d4c79`
- `act-r67-preflight-before-app.log` `78841c6ea4dd2e2c`
- `pre-app-r67-4eea83461485.log` `a75944eb7469a9d9`
- `act-r67-app.log` `ecc8c82244669a92`
- `act-r67-verify.log` `83b3868dd4a9a7d6`
- `post-check-r67-20261227T005555Z.log` `7a38890405e7ad0e`
- `baseline-r67-before-preflight-20261227T004240Z.txt` `ea42cd89e016bb74`
- `baseline-r67-pre-app-20261227T004414Z.txt` `7fc927f8124df864`
- `baseline-r67-after-20261227T005556Z.txt` `a5dde8605b3370bf`
- `live-check-20261227T005610Z/summary.json` `db9c74da72e89a81`
- `ci-revision-final-20261227T004144Z.txt` `82b5c7ca4457ab8f`
- `main-diff-r67-20261227T004143Z.console` `74b7467b8620866a`

Under `/home/claude/cpt-r67-act-20261226/lead/`:

- `told/told-1.md` `7f5a4203c004915d`
- `ci/main-reading-20261226T234340Z.txt` `752ad1426d780dfe`
- `ci/pr-reading-20261227T003113Z.txt` `21a164e94e1b56c8`
- `proof/4eea83461485/result.json` `30cde9fcb0776254`

## The told messages

- **00:07:00Z** (`told/told-1.md`): stay off, and run no other installer on the server, from 00:30 UTC until told; the window 00:30 to 02:30
  UTC, the install itself about 13 minutes, done probably about 01:05 UTC; what it installs; that coding, its codes, its cost and the AI models do not change; what was tested and
  what was not; no cost at install, billing off, two free checks of the live key; made-up patients only; what a switch-back would do; nothing needed from the owner for
  this install.
- **00:57:04Z** (`told/done.md`): installed, open again, other installers may run; the switch at 4:44 pm Pacific, the site online the whole
  time, a page left open goes on; what is new; no cost; made-up patients only, no real phone tried, no visit's note by the live AI yet; what waits for the owner:
  the copy of the key, "test it", and the agreements before real patients.

The owner sent no message between them.
