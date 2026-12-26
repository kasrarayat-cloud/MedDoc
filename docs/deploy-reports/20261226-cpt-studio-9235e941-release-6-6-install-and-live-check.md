# CPT Studio release 6.6 (aa67d060f27e to 9235e9418ec5): a whole visit recorded, and its note written from what was said, installed live on 2026-12-26

**Outcome.** Release 6.6 was installed on 2026-12-26 in its told window (17:00 to 18:40 UTC), under one declaration and through the
ruled-act door, each phase's receipt read before the next. Until now a doctor said a visit once more after it was over, into the dictation. Now
the Dictation page has a second button, "Record a visit". It shows the doctor what to say to everyone in the room, and one box that is empty at
every visit: without it nothing is recorded, sent or signed. A visit records for up to 60 minutes until Pause or Finish. Its sound is written
down with the voices told apart, and the same four agents write and check the note from the whole talk, with instructions for a visit alone.
Nobody confirms an hour of talk: beside the note the page shows, under each line, what was said and by which voice, and plays it. The doctor
corrects and signs the note as they do a dictated one, and only the signed text goes to coding. Of a dictation's requests the correction's alone
moved: it is given what the note names as not said (docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md, DA-21).

The blue/green switch went from 9151 to 9150 at 17:16:38Z (app's S3), with 1,242 samples of the site, every one 200. One migration ran in app, dictation.0012_visit: four
columns and no table, its six rows declared and read as declared. No coding model, prompt or request, no reference row, no image input and no
provisioning moved, as declared; one address is new, of the installer one word and one sentence that it tells at `app`, and no audit event;
Dictation has two settings more, for a visit alone, and two figures of it moved. The client build moved, so a page left open asks once to be reloaded. The post-check:
exit 0 on every part, 0 unexpected differences. The live check: 103 of 103. Billing stayed off. Dictation is on in all ten practices, as before.

The act proves which code live runs, that the migration ran whole, that the new address answers whoever is signed out, and the automated
account, as an unknown one does, that Dictation's library and its agents load there, that the web and the worker read the settings of a visit as
declared, and that the two alone are given the file of the key of the stored files. For it no dictation was made on live, no visit recorded, no
addendum signed and no report drawn: what stands for those is the tests and the rehearsal. Nor has a person made one yet: a read-only reading of the live database at 18:17:24Z, an hour after the switch, counts 245 documents, the
newest of 2026-12-22 17:02Z, none since the switch; no job waiting or running and none made since, no report made; no dictation, no visit, no addendum, no signature, no
practice detail and no file key. All four containers ran without a restart, each with swap.max 0 in its own cgroup.

## The revision, the declaration and the citations

- **The revision:** `9235e9418ec545da67b37bd51e226f23935ccb5d`, the merge commit of PR #1635 (2026-12-26, 15:54:14Z), its tree the head `b3ece45def3b`'s; on main at the revision, each on its first attempt: secrets-scan 51971276177, CI 51971276168 and
  cpt-studio 51971276166 (ended 16:09:54Z: 5,968 Django tests, 32 skipped, and every other step). The pull request's own long run 51965489875 had passed on
  the same tree at its second attempt: in the first, one of its seven parts stood still in an old test and the lead stopped it ("Deviations and findings", below). CI skips
  the tests that need a browser: they ran here on the same application, 128 tests in 48 pieces (46 green the first time, two alone afterwards, each explained
  in the declaration), 1,376 page tests and the walk's 183 steps, and Dictation's pages and a visit's twenty walks in the engines of Firefox and WebKit too: all
  green but one walk in Firefox, which read the page's three warning tones before the browser could sound them; corrected, the walk is green in all three. The page-speed
  test, which CI does not run either, passed 18 of 18.
- **The declaration:** docs/foundation/mutations/20261226-cpt-studio-release-6-6-install.md, commit `d746f45ec455` (17:08:02Z), PR
  #1636, merged 17:13:09Z as `bdf973caeed3`: committed 6 min 23 s before the act's first phase, merged 1 min 16 s before it. The four checks main requires had passed on its head `d746f45ec455` (CI 51980201384, the last of them at 17:12:42Z). The merge commit's own runs passed too: secrets-scan 51980806458 at 17:13:53Z, and CI 51980806303 at 17:35:30Z, after the act: the merge moves papers alone, and `MAIN_DIFF` read 0 before the commit, before the merge and on the merge commit.
- **The package:** its own runner - tests: 19 of 19 exited 0; checks: 2503 of 2503 passed; summary sha256 03b59a92eb18b902 -, its 510 breakages all caught, the rehearsal passed at the revision.
  The plan was read by six critics before a line was built, each followed by a skeptic (130 objections, 86 held as raised, 44 in a weaker
  form). The built code was read by two reviewers and a skeptic for each of its five parts, by eight reviewers with a lens each for the whole, and by two
  more for the newest repairs: 166 findings stood, 2 high, 39 medium, 125 low; 159 are repaired, 7 are known limits of the declaration (DECISIONS D1335 to D1353). The
  package had no reviewer of its own this time: three helpers wrote it, each held to the other two's files; the lead read its declaration and its runbook whole. Its scripts are
  release 6.5's, moved by a derivation that names each change. In its own proof every breakage, 510 of 510, was caught by its own check, none cut off. Of its two rehearsals at the revision the first stopped on one request without an answer, which the reload of the web server
  had lost (tried alone: 4 of 21,310 requests beside 207 reloads, none of 4,461 without); the second passed.

## The act, in order

| step | ended (UTC) | read |
|---|---|---|
| the reading against the Baseline | 17:14:20 | BASELINE PASS: 446 rows exactly, 40 coding rows as a finished coding moves them, 1 that may only grow, 1 that may only fall |
| preflight | 17:14:36 | exit 0 |
| image | 17:15:14 | exit 0, `sha256:93b7725b03b4` |
| converter | 17:15:31 | exit 0, replaced and healthy |
| the two free token counts | 17:15:37 | `COUNTED: claude-opus-5-6 answers this key`, `COUNTED: claude-haiku-5-5 answers this key` |
| preflight again | 17:15:54 | exit 0 |
| pre-app | 17:16:06 | PRE-APP PASS: no job active, no run reserved, sending or unknown, 0 dictations on live; one migration pending, dictation.0012_visit, its four columns absent; the running pair holding the key of the stored files; the library and the four agents read in the image |
| app | 17:27:05 | exit 0; one migrate, S1 17:16:33, S2 17:16:37, S3 17:16:38, S4 17:16:43, S5 17:16:52, S6 17:26:54; the old pair's drain ran to its bound, 0 connections left |
| verify | 17:27:35 | exit 0 |
| post-check | 17:27:46 | exit 0, 0 unexpected differences |
| live check | 17:27:53 | 103 of 103 |

From the image's start (17:14:42Z) to verify's end: 12 min 53 s, 601 s of them the wait for the old web's
connections, with the new pair already serving.

## Each declared line against what was read

- **Database deltas:** six rows declared, all of them the one migration's, each read after app as declared; no other moved but the ones set aside.
  Read once before the act: 446 rows equal exactly, 40 coding rows as a member's finished
  coding moves them, and what may move by itself: r42_security_events dictation.sweep: 54508 -> 54525; r43_bulk_rate: 0 -> 0. After it, 0 unexpected differences.
- **The key of the stored files:** release 6.2's act made it, and this one gave it to the new pair. Read by the post-check:
  app's receipt says files_key true; the web and the worker each hold it read-only at /run/cpt-studio/files-kek.env with CPT_STUDIO_FILES_KEK_FILE naming it, the converter and the database neither; no practice has a file key (nothing is sealed yet)
- **Dictation's library and agents**, read in the image before the switch: 51 groups (49 specialties, the general documents, the schedules) with 510 kinds, as release 6.5's; `claude-haiku-5-5`
  hears the kind, `claude-opus-5-6` writes, checks and corrects. Dictations on live before the switch: 0.
- **The AI provider's live key:** one free token count each of claude-opus-5-6 and claude-haiku-5-5 with the installed key, both answered at 17:15:37Z
  (`model-access-20261226T171533Z.txt`).
- **The static files:** app.js, dictation.js, dictation.css and dictation-worklet.js move, each served by this tree's own hash; every other one is
  release 6.5's. The client build is customer-2026-12-30, and a page of release 6.5 is told to reload, read by the live check.
- **The nine coding models**, in app's receipt, the web and the worker, each once, as release 6.5 left them:
  `CPT_STUDIO_MODEL_READER`, `CPT_STUDIO_MODEL_CHECKER`, `CPT_STUDIO_MODEL_QUOTE_CHECK`, `CPT_STUDIO_MODEL_SPECIALTY`, `CPT_STUDIO_MODEL_ANESTHESIA`, `CPT_STUDIO_MODEL_ANSWERED` are `claude-opus-5-6`;
  `CPT_STUDIO_CODER_MODEL`, `CPT_STUDIO_MODEL_ANSWER`, `CPT_STUDIO_MODEL_DATE` are `claude-fable-5-2`.
- **The no-swap limit:** web 1,073,741,824, worker 2,684,354,560 and converter 1,610,612,736 bytes, each with swap.max 0 in its own cgroup and
  `MemorySwapMax=1` in its systemd unit, which outlives a daemon-reload: read by the post-check.
- **Declared unmoved:** the seven feature settings; 8 documents at once and the 25-dollar ceiling; the worker's 2,560 MB; billing off;
  Dictation's modes and every setting but the ones named above; every workspace's switch row; the clinical counts; the database container; the ingress (quillmd-cpt
  the revision's stage for 9150) and the co-tenants.

## The documents coded before the install

245 uploads, 156 of them coded, in 196 coding rounds; 30 rounds hold a page check (the reading app ran on).

Their codes, statuses, answers, page checks and decisions did not move, and nothing was sent again.

## The access report (S3 + 1 h)

windows (act, app's receipt app-20261226T172701061005Z.json: S1 2026-12-26T17:16:33Z, S3 2026-12-26T17:16:38Z, the availability record to 2026-12-26T17:26:54Z): the hour before 2026-12-26T16:16:33Z .. 2026-12-26T17:16:33Z; the new web's first hour, from S3 2026-12-26T17:16:38Z .. 2026-12-26T18:16:38Z
read whole: 2 file(s), cpt-studio-access.log, cpt-studio-access.log.1; the earliest line read 2026-12-25T00:00:50; lines without a time in the cpt_studio form (not counted): 0
== the hour before: 2026-12-26T16:16:33Z .. 2026-12-26T17:16:33Z
  cpt: 677 requests; 2xx 3, 3xx 3, 4xx 671, 5xx 0; 429 354, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET other: 671, p50 0 ms, p95 9 ms
    GET /login/: 2, p50 8 ms, p95 8 ms
    HEAD /: 2, p50 4 ms, p95 9 ms
    GET /: 1, p50 8 ms, p95 8 ms
    GET /static/*: 1, p50 13 ms, p95 13 ms
  admin: 15 requests; 2xx 0, 3xx 15, 4xx 0, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /: 12, p50 6 ms, p95 8 ms
    HEAD /: 3, p50 5 ms, p95 7 ms
  other: no request
== the hour after: 2026-12-26T17:16:38Z .. 2026-12-26T18:16:38Z
  cpt: 1330 requests; 2xx 1270, 3xx 8, 4xx 52, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /health/: 1245, p50 4 ms, p95 5 ms
    GET other: 16, p50 5 ms, p95 10 ms
    HEAD /static/*: 14, p50 2 ms, p95 4 ms
    GET /login/: 6, p50 7 ms, p95 8 ms
    GET /: 3, p50 9 ms, p95 36 ms
    GET /api/bulk: 3, p50 52 ms, p95 89 ms
    GET /api/encounters: 3, p50 2 ms, p95 41 ms
    GET /api/session: 3, p50 24 ms, p95 65 ms
    GET /api/dictation-passkeys: 2, p50 4 ms, p95 13 ms
    GET /api/dictation-passkeys/options: 2, p50 4 ms, p95 12 ms
    GET /api/dictation-practice-details: 2, p50 3 ms, p95 13 ms
    GET /api/dictations: 2, p50 3 ms, p95 20 ms
    GET /api/dictations/{id}/sign-options: 2, p50 3 ms, p95 11 ms
    GET /api/dictations/{id}/words: 2, p50 3 ms, p95 11 ms
    GET /api/encounters/{id}/addenda: 2, p50 3 ms, p95 8 ms
    GET /dictation: 2, p50 4 ms, p95 9 ms
    GET /dictation/: 2, p50 4 ms, p95 31 ms
    GET /ops/: 2, p50 4 ms, p95 8 ms
    GET /signed/: 2, p50 3 ms, p95 35 ms
    GET /signed/{id}/docx: 2, p50 3 ms, p95 17 ms
    GET /signed/{id}/pdf: 2, p50 3 ms, p95 11 ms
    GET /signed/{id}/text: 2, p50 4 ms, p95 12 ms
    POST /api/encounters/{id}/addenda: 2, p50 6 ms, p95 11 ms
    GET /api/billing: 1, p50 7 ms, p95 7 ms
    GET /api/billing/activity.csv: 1, p50 8 ms, p95 8 ms
    GET /ops/billing: 1, p50 7 ms, p95 7 ms
    GET /static/*: 1, p50 4 ms, p95 4 ms
    POST /api/encounters/{id}/retry: 1, p50 4 ms, p95 4 ms
    POST /login/: 1, p50 172 ms, p95 172 ms
    POST /logout/: 1, p50 15 ms, p95 15 ms
  admin: 46 requests; 2xx 18, 3xx 23, 4xx 5, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /: 15, p50 5 ms, p95 9 ms
    GET /health/: 9, p50 4 ms, p95 6 ms
    HEAD /: 6, p50 2 ms, p95 4 ms
    GET /static/*: 4, p50 2 ms, p95 4 ms
    HEAD /static/*: 4, p50 2 ms, p95 4 ms
    GET /api/session: 3, p50 7 ms, p95 7 ms
    GET /login/: 3, p50 6 ms, p95 9 ms
    GET /ops/people: 1, p50 3 ms, p95 3 ms
    GET /ops/people/{id}/passkeys: 1, p50 3 ms, p95 3 ms
  other: no request
== 5xx, every host, every request but /health/ (9.8 as the lead's ruling R3P-1, D-R2-55: a count, never a rate)
  the new web's first hour, from S3: 0
  the hour before S1 (context only, never judged): 0
  every request to /health/ set aside, never counted here: the hour after 1254 (5xx 0), the hour before 0 (5xx 0); the availability record to 2026-12-26T17:26:54Z
no 5xx from the new web in its first hour, from S3, to any request but /health/ (the hour before 0, context only); /health/ 5xx after the availability record's end: 0: none to judge

## The cost

- **At install: nothing.** Two free token counts; no document, no dictation, nothing generated.
- **After it:** a coding costs what it did, and so does a dictated note: 3 to 16 US cents of AI in release 6.0's test, about 9 on average,
  the speech aside. A note coded again with its addendum is one coding review more; the practice is not charged for it. A recorded visit is new money: 30 to 80
  US cents before coding for one of 20 minutes, reckoned from the vendors' prices and not measured, and never more than 12 US dollars.
- **What was tried with the real agents:** no request of coding moved, and of a dictation's the correction's alone. A visit's own are new. No
  paid request was made with any of them, neither to the speech service nor to the agents; what was tried with stand-ins stands in the
  declaration's Known limits.
  Release 6.0's test stands with its limits (DECISIONS D1305, D1307), and what was tried of an addendum, by the declaration's ADDENDA_TESTED:
  nothing: no test has sent an addendum to the real agents yet (nothing was sent to a paid service; the requests about an addendum are release 6.5's to the byte (120 made-up dictations with their addenda, asked of both releases and compared request by request), but for the correcting agent's one sentence and one line more, which name what the document says was not said; that sentence was tried by hand with fresh agents on 2026-12-26 on 22 corrected dictation notes, none of them an addendum; the addenda themselves were tried by hand on 2026-12-25 with every other word these agents still get: twelve made-up ones and five planted documents, every fact right, ten of ten planted mistakes found).

## Deviations and findings

- **None from the declaration in force.** The drain ran to the installer's own bound of 600 s: no connection was left to the old web,
  and one old nginx worker was still shutting down (`bounded_out` true). The new pair served from 17:16:38Z throughout.
- **One sentence of the declaration's CI_CITATION says too much.** It tells of a test of the list of documents (`DictatedListStatementTests`) that stood still in
  the pull request's long run when the database's own clean-up passed in the middle of its open transaction, and then that a second trial run stopped three tests of the
  class that follows it and that "the repair of both follows". Measured after the act, those three have no fault: the test framework's own end check over
  that class's 20,000 documents takes 5 to 10 seconds with or without such a clean-up, and the trial's own limit was five. So one class is repaired, and with it a
  second that the same thing only slowed (pull request #1637, tests alone). With such a clean-up passing once a second from beginning to end the whole suite, 5,968 tests in
  254 modules, then passed. Neither can happen on live, whose rows are committed one by one.
- **In the hour before the switch** a stranger's scanner asked cpt.quillmd.com for 670 files that do not exist (.aws, .git, config files and the like), all within the minute
  16:22 UTC: 316 were answered 404 and 354 by the site's own limit, 429. The account of the first hour shows them under "the hour before".

## Known limits

The declaration's Known limits and What is not claimed stand as written. The ones to remember first:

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

Release 6.5's, `aa67d060f27e`, image `sha256:42b58a3a341e`, kept and read by the post-check. The way back is
`act_r66.sh switch-back`: `switchback_read_r66.sh` first, then a decision file, then the pair on 9151 (RUNBOOK-r66.md, item 12), with
the same nine models and the key of the stored files. It is refused while a coding answer is unknown, once a practice has a key for its
files, and while the key's own file does not stand as it was made. Nothing of the database is undone: the four columns stay, and release 6.5
writes its rows beside them. Passkeys, addenda, the letterhead and a note coded again with its addendum are there what they are here. What that
release does not know is a visit. One that was recorded stays stored, its recording, what was said and its note, and stands there as a dictation:
one still being recorded cannot go on; one whose note was not written yet waits for the next forward install; a written note is corrected by hand
and signed there, but nothing of what was said is shown behind its lines. So the switch-back is made, where it can wait, while nobody is
recording. Dictation Studio sends nothing until the next forward install; a note made by release 6.6 opens there; a step whose send is out is
finished first, while one still in line ends there with nothing sent, to be asked for again after that install. A document whose check was in
line is marked as not checked, and its doctor compares it themself before they sign it. It lets a document whose coding reads have begun
finish, and stops the ones queued or still in the specialty check, each to go on only by a person's Resume. Rehearsed on the test copy, not
run on live.

## What is left

- The release that switches the sealing of stored files on, once the owner has said that their safe copy of the key is kept (cpt-studio/ops/INSTALL.md, "The key of the stored files").
- The items of cpt-studio/dictation/owed.py, that release among them, before Dictation takes a real patient, and those of its list for a visit before one is recorded with a real patient; and the two contracts only the owner can sign.
- A visit's first real sends: its talk written down by the speech service with the voices told apart, and its note by the live agents. Neither has been tried, and the test waits for the owner's word.
- Dictation and a visit tried on a real phone and a real tablet: a call or a lock in mid-sentence, and an iPhone's own questions for the microphone and the passkey (DA-20).
- Pillow's advisory CVE-2026-137940 stays set aside by its id until 13.1.0 can be pinned; the older QuillMD application takes pypdf 7.2.0 or later in a change of its own.
- **The release that seals the stored files** is built and waits for the owner's checked copy of the key; it is joined with this release first (a visit's pieces
  stay for months: they have to be sealed and counted too), and one fresh review of the joined change comes before it is merged.
- **"Test it"**, the full test of Dictation with the live AI (59 made-up documents, about $8; three or four visits on top, about $2 to $4), waits for the owner's word. The first
  answer of the speech service that tells voices apart is looked at before anything else is sent.
- After the host's next daemon-reload: memory.swap.max of all four containers, read once more.

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Under `/home/claude/cpt-studio-install-20261023/`:

- `app-20261226T171613307484Z-01-migrate.log` `2e85ec69d081ee3d`
- `app-20261226T171613307484Z-02-nginx-t.log` `0799934b66414042`
- `app-20261226T172701061005Z.json` `4a29b31ad8277368`
- `converter-20261226T171528926818Z.json` `d7aabf6bfa8e4927`
- `image-20261226T171443398624Z-01-docker-build.log` `5ec0f7d395fe2cb6`
- `image-20261226T171509753068Z.json` `a2111bc1e1dbed5a`
- `preflight-20261226T171426270262Z-01-nginx-t.log` `e96ea04b04293a0f`
- `preflight-20261226T171432710765Z.json` `9bb7c05ca86e2733`
- `preflight-20261226T171543801107Z-01-nginx-t.log` `95cd93e57ffcdbf0`
- `preflight-20261226T171549992215Z.json` `97f69973c603589e`
- `verify-20261226T172730734541Z.json` `b750be679a106dc0`

Under `/home/claude/cpt-r66-act-20261226/release/act/`:

- `act-r66-preflight.log` `2002a2a7acff3d2c`
- `act-r66-image.log` `4bb4b80e66c47b55`
- `act-r66-converter.log` `8ab8d96dadd6783b`
- `model-access-20261226T171533Z.txt` `a4563c311a1028a7`
- `act-r66-preflight-before-app.log` `fbf70708b007cdeb`
- `pre-app-r66-9235e9418ec5.log` `be7b9357b849e727`
- `act-r66-app.log` `bed2378b1b68a2cd`
- `act-r66-verify.log` `2895c82c0e413e08`
- `post-check-r66-20261226T172735Z.log` `9d3963f98ef12900`
- `baseline-r66-before-preflight-20261226T171417Z.txt` `1d867f629eb32745`
- `baseline-r66-pre-app-20261226T171554Z.txt` `5090db3977c01470`
- `baseline-r66-after-20261226T172736Z.txt` `e4ea79523db5a400`
- `live-check-20261226T172749Z/summary.json` `76cb2d9601a534ef`
- `ci-revision-final-20261226T171323Z.txt` `6b909076c60dfbe9`
- `main-diff-r66-20261226T171317Z.console` `8cdc9f8350a0cb5a`

Under `/home/claude/cpt-r66-act-20261226/lead/`:

- `told/told-1.md` `141aec13a116540e`
- `ci/main-reading-20261226T163536Z.txt` `4331c3ddf70984ea`
- `ci/pr-reading-20261226T163752Z.txt` `85f2d8c044da407b`
- `proof/9235e9418ec5/result.json` `ae3fb193285235ec`

## The told messages

- **16:40:19Z** (`told/told-1.md`): stay off, and run no other installer on the server, from 17:00 UTC until told; the window 17:00 to 18:40
  UTC, the install itself about 13 minutes, done probably about 17:40 UTC; what it installs, for whom, what a visit costs by reckoning, its limits, what was tested and what was
  not; that the AI reads the written-down talk and three misheard words of one trial stand in its note as if they were true; no AI cost at install, billing off, two free
  checks of the live key; made-up patients only; what a switch-back would do; nothing needed from the owner for this install.
- **17:28:14Z** (`told/done.md`): installed, open again, other installers may run; the switch at 9:16 am Pacific, the site online the whole
  time; how to try a visit, about a made-up patient; what it costs; read every line before signing, for the live AI has written no visit's note yet; what waits for the owner:
  the copy of the key, "test it", and the agreements before real patients.

The owner sent no message between them.
