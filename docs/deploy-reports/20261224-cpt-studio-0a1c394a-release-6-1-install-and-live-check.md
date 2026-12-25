# CPT Studio release 6.1 (019b5b58c1be to 0a1c394a7e1d): a practice's signed documents and its legal hold, installed live on 2026-12-24

**Outcome.** Release 6.1 was installed on 2026-12-24 in its told window (22:20 to 00:20 UTC), under one declaration and through the
ruled-act door, each phase's receipt read before the next. It settles four of the ten things that stood between Dictation and a real
patient, and builds two more as far as this server allows. The four: what a practice's doctors signed and no coded document holds - a
letter, a schedule, one of eleven other kinds that are never coded, a note whose coding waits - now opens for every member under "Signed
documents", as PDF and Word; a practice whose records must be kept for a court can be held, and nothing of it is deleted while the hold
stands (none is held); a leaving practice's export holds its signed dictations; and it is decided, with the reason, that a recording is
not scanned for malware. The two: a recording can have a key of its own, which sleeps until stored files are sealed; and a real
patient's recording is sent only with the vendor asked to keep nothing. Besides, the Dictation page says why a check or a change was not
made, where the reason is one the doctor can use (docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md, DA-10 to DA-15).

The blue/green switch went from 9150 to 9151 at 22:42:59Z (app's S3), with 1,244 samples of the site, every one 200. Two migrations ran, each one new table that no
row was written into. No coding model, prompt or request, no sentence an agent is told, no reference row, no image input and no
provisioning moved, as declared; the client build did, so a page left open asks once to be reloaded. The post-check: exit 0 on every part, 0 unexpected differences.
The live check: 82 of 82. Billing stayed off. Dictation is on in all ten practices, as before.

The act proves which code live runs, that its two tables are there and empty, and that Dictation's library and its agents load there. No
dictation was made on live for it, no signed document opened and no hold set: what stands for those is the tests, the look at the page by
hand and the rehearsal. Nor has a person made one yet: a read-only reading of the live database at 23:43:30Z
counts 0 documents made since the switch, 0 dictations and 0 jobs active.

## The revision, the declaration and the citations

- **The revision:** `0a1c394a7e1d20c831ad882e4bfd99b8fa384e09`, the merge commit of PR #1610 (2026-12-24, 19:04:45Z), its tree the head `084dbf2feecb`'s. On main at the revision, each on its first attempt: secrets-scan 51649426951 (19:05:29Z), CI 51649426809 (19:26:44Z) and
  cpt-studio 51649426838 (20:25:38Z: 5,497 Django tests, 29 skipped, and every other step). The pull request's own required checks had passed
  on the same tree. CI skips the tests that need a browser: they ran here on that tree, 91 of 91 in 13 modules.
- **The declaration:** docs/foundation/mutations/20261224-cpt-studio-release-6-1-install.md, commit `7590b1d0e45c` (22:17:15Z), PR
  #1614, merged 22:40:07Z as `f6445b1bf457`: committed 23 min 19 s before the act's first phase, merged 27 s before it. The
  pull request's CI 51676909038 and secrets-scan 51676909033 had passed on the same tree.
- **The package:** its tests 19 of 19 (2,114 of 2,114 checks), its 347 breakages all caught, the rehearsal passed at the revision. One of the
  19, `repoint_apply`, ran into its own time limit in the first pass, while every other part of the proof ran beside it; the whole runner was run
  again alone and passed.
  Two reviewers who read a frozen copy found twenty-one things, none in the application and none about what a script decides;
  all were put right before the package named its revision. The pull request had reviewers of its own: fourteen findings, then fifteen on the
  repairs, all true; two stay as known limits (DECISIONS D1312).

## The act, in order

| step | ended (UTC) | read |
|---|---|---|
| the reading against the Baseline | 22:40:32 | BASELINE PASS: 436 rows exactly, 40 coding rows as a finished coding moves them, one count that only grows, one that only falls and stood |
| preflight | 22:40:45 | exit 0 |
| image | 22:41:34 | exit 0, `sha256:9efe5a37ef08` |
| converter | 22:41:51 | exit 0, replaced and healthy |
| the two free token counts | 22:41:59 | `COUNTED: claude-opus-5-6 answers this key`, `COUNTED: claude-haiku-5-5 answers this key` |
| preflight again | 22:42:16 | exit 0 |
| pre-app | 22:42:28 | PRE-APP PASS: no job active, no run reserved, sending or unknown, no dictation on live; exactly the two migrations pending, their tables absent; the library and the four agents read in the image |
| app | 22:53:23 | exit 0; one migrate, S1 22:42:53, S2 22:42:57, S3 22:42:59, S4 22:43:03, S5 22:43:13, S6 22:53:15; the old pair's drain ended at its 600 s bound (below) |
| verify | 22:53:48 | exit 0 |
| post-check | 23:03:39 | exit 0, 0 unexpected differences |
| live check | 23:03:47 | 82 of 82 |

From the image's start (22:41:02Z) to verify's end: 12 min 46 s, 10 minutes of them the drain, with the new pair already
serving. The stay-off was told from 22:10Z and ended with the finish message of 23:04:09Z.

## Each declared line against what was read

- **Database deltas:** eleven rows declared, what the two migrations move and nothing else: `studio_migrations` 32 to 33; `studio_migration_last` 0032_codinground_page_facts to 0033_legal_hold; `r42_migrations dictation` 7 to 8; `r42_migration_last dictation` 0007_choose_mode to 0008_recording_key; `r42_content_types dictation` 1 more; `r42_permissions dictation` 4 more;
  `r42_indexes dictation` 2 more; `r61_table studio_legalhold` absent to 0; `r61_table dictation_recordingkey` absent to 0; `r61_content_types studio` 1 more; `r61_permissions studio` 4 more. Read once: before the act 436 rows equal exactly; the 40 coding rows are a member's finished
  coding and the one count that moved is the dictation loop's own tick. After it, 0 unexpected differences.
- **Dictation's library and agents**, read in the image before the switch: 51 groups (49 specialties, the general documents, the schedules) with 510 kinds, as release 6.0's; `claude-haiku-5-5`
  hears the kind, `claude-opus-5-6` writes, checks and corrects. Dictations on live before the switch: 0.
- **The live key:** one free token count each of claude-opus-5-6 and claude-haiku-5-5 with the installed key, both answered at 22:41:59Z
  (`model-access-20261224T224154Z.txt`).
- **The static files:** app.js, dictation.js, dictation.css and ops_session.js move, each served by this tree's own hash; every other one is
  release 6.0's. The client build is customer-2026-12-25, and a page of release 6.0 is told to reload, read by the live check.
- **The nine coding models**, in app's receipt, the web and the worker, each once, as release 6.0 left them:
  `CPT_STUDIO_MODEL_READER`, `CPT_STUDIO_MODEL_CHECKER`, `CPT_STUDIO_MODEL_QUOTE_CHECK`, `CPT_STUDIO_MODEL_SPECIALTY`, `CPT_STUDIO_MODEL_ANESTHESIA`, `CPT_STUDIO_MODEL_ANSWERED` are `claude-opus-5-6`;
  `CPT_STUDIO_CODER_MODEL`, `CPT_STUDIO_MODEL_ANSWER`, `CPT_STUDIO_MODEL_DATE` are `claude-fable-5-2`.
- **The no-swap limit:** web 1,073,741,824, worker 2,684,354,560 and converter 1,610,612,736 bytes, each with swap.max 0 in its own cgroup and
  `MemorySwapMax=1` in its systemd unit, which outlives a daemon-reload: read by the post-check.
- **Declared unmoved:** the seven feature settings; 8 documents at once and the 25-dollar ceiling; the worker's 2,560 MB; billing off;
  Dictation's settings and modes; every workspace's switch row; the clinical counts; the database container; the ingress (quillmd-cpt
  the revision's stage for 9151) and the co-tenants.

## The documents coded before the install

245 uploads, 156 of them coded, in 196 coding rounds; 30 rounds hold a page check (app's receipt and pre-app's reading).

Their codes, statuses, answers, page checks and decisions did not move, and nothing was sent again.

## The access report (S3 + 1 h)

windows (act, app's receipt app-20261224T225321615147Z.json: S1 2026-12-24T22:42:53Z, S3 2026-12-24T22:42:59Z, the availability record to 2026-12-24T22:53:15Z): the hour before 2026-12-24T21:42:53Z .. 2026-12-24T22:42:53Z; the new web's first hour, from S3 2026-12-24T22:42:59Z .. 2026-12-24T23:42:59Z
read whole: 2 file(s), cpt-studio-access.log, cpt-studio-access.log.1; the earliest line read 2026-12-23T00:05:01; lines without a time in the cpt_studio form (not counted): 0
== the hour before: 2026-12-24T21:42:53Z .. 2026-12-24T22:42:53Z
  cpt: 58 requests; 2xx 20, 3xx 6, 4xx 32, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET other: 28, p50 3 ms, p95 5 ms
    GET /static/*: 16, p50 3 ms, p95 4 ms
    GET /login/: 8, p50 4 ms, p95 6 ms
    GET /: 4, p50 3 ms, p95 5 ms
    HEAD /: 2, p50 5 ms, p95 5 ms
  admin: 69 requests; 2xx 11, 3xx 18, 4xx 40, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET other: 40, p50 3 ms, p95 5 ms
    GET /: 16, p50 4 ms, p95 10 ms
    GET /login/: 7, p50 6 ms, p95 10 ms
    GET /static/*: 4, p50 2 ms, p95 3 ms
    HEAD /: 2, p50 3 ms, p95 4 ms
  other: no request
== the hour after: 2026-12-24T22:42:59Z .. 2026-12-24T23:42:59Z
  cpt: 1297 requests; 2xx 1271, 3xx 3, 4xx 23, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /health/: 1250, p50 4 ms, p95 5 ms
    HEAD /static/*: 12, p50 2 ms, p95 3 ms
    GET other: 6, p50 4 ms, p95 9 ms
    GET /login/: 5, p50 8 ms, p95 14 ms
    GET /api/bulk: 3, p50 37 ms, p95 57 ms
    GET /api/session: 3, p50 18 ms, p95 25 ms
    GET /api/dictations: 2, p50 3 ms, p95 12 ms
    GET /dictation: 2, p50 4 ms, p95 8 ms
    GET /dictation/: 2, p50 3 ms, p95 11 ms
    GET /ops/: 2, p50 7 ms, p95 26 ms
    GET /signed/: 2, p50 3 ms, p95 28 ms
    GET /: 1, p50 58 ms, p95 58 ms
    GET /api/billing: 1, p50 9 ms, p95 9 ms
    GET /api/billing/activity.csv: 1, p50 10 ms, p95 10 ms
    GET /api/encounters: 1, p50 2 ms, p95 2 ms
    GET /ops/billing: 1, p50 26 ms, p95 26 ms
    GET /static/*: 1, p50 3 ms, p95 3 ms
    POST /login/: 1, p50 173 ms, p95 173 ms
    POST /logout/: 1, p50 22 ms, p95 22 ms
  admin: 47 requests; 2xx 18, 3xx 24, 4xx 5, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /: 15, p50 4 ms, p95 17 ms
    GET /health/: 9, p50 4 ms, p95 10 ms
    HEAD /: 8, p50 3 ms, p95 6 ms
    GET /static/*: 4, p50 3 ms, p95 4 ms
    HEAD /static/*: 4, p50 2 ms, p95 3 ms
    GET /api/session: 3, p50 8 ms, p95 9 ms
    GET /login/: 3, p50 6 ms, p95 9 ms
    GET /ops/people: 1, p50 3 ms, p95 3 ms
  other: no request
== 5xx, every host, every request but /health/ (9.8 as the lead's ruling R3P-1, D-R2-55: a count, never a rate)
  the new web's first hour, from S3: 0
  the hour before S1 (context only, never judged): 0
  every request to /health/ set aside, never counted here: the hour after 1259 (5xx 0), the hour before 0 (5xx 0); the availability record to 2026-12-24T22:53:15Z
no 5xx from the new web in its first hour, from S3, to any request but /health/ (the hour before 0, context only); /health/ 5xx after the availability record's end: 0: none to judge

## The cost

- **At install: nothing.** Two free token counts; no document, no dictation, nothing generated.
- **After it:** a coding costs what it did, and so does a dictated note: 3 to 16 US cents of AI in release 6.0's test, about 9 on average,
  the speech aside.
- **No paid test was made for this release:** no request of coding moved and no sentence an agent is told, so release 6.0's test stands with
  its limits (DECISIONS D1305, D1307).

## Deviations and findings

- **None from the declaration in force.** The drain ran to the installer's own bound of 600 s: no connection was left to the old web,
  and two old nginx workers were still shutting down (`bounded_out` true). The new pair served from 22:42:59Z throughout.
- **One stop of the lead's own tools before the declaration, for a mistake of the lead's:** the first told message said the install takes about
  2 minutes, the rehearsal's figure; release 6.0's had taken 13 on live, for its drain. The final check of 22:10Z refused the text, the
  owner was told the right figure (about 15 minutes) before the window opened, and the check run again whole passed at 22:17:06Z. The
  next package takes the larger of the two figures by itself.

## Known limits

The declaration's Known limits and What is not claimed stand as written. The ones to remember first:

- **the legal hold and a recording's key have never been used on live**: what stands for them is the tests and the rehearsal. A hold does not
  call back a recording that was already sent to the speech vendor, and what it keeps is kept on this server alone: no copy of the database
  is made on a schedule, and none was made for this act;
- **a held practice closes the way back**: while a hold stands no earlier release may serve, and a fault is put right by a forward install;
- **no browser test opens the page of signed documents**: it was looked at by hand in Chromium, on made-up documents;
- **the agents were tested on twelve whole made-up dictations** before release 6.0, read by one reader who is no doctor. In 41 of the 49
  specialties no whole note was written by the real agents; a change asked for in words, a correction inside a whole run and the check of
  a document the doctor wrote were not tried either;
- **made-up patients only**, until the six items of `cpt-studio/dictation/owed.py` are done and the contracts with the two vendors
  are signed;
- release 6.0's other limits still stand, but for the two that this release ends: a change that was not made is named, and kept in
  its box in the window where it was asked.

## The switch-back pair

Release 6.0's, `019b5b58c1be`, image `sha256:34ac611ed618`, kept and read by the post-check. The way back is
`act_r61.sh switch-back`: `switchback_read_r61.sh` first, then a decision file, then the pair on 9150 (RUNBOOK-r61.md, item 12), with
the same nine models. It is refused while a practice is under a legal hold, which release 6.0 does not read, and where a recording has a
key of its own. Under it Dictation Studio sends nothing until a forward install. A note made by release 6.1 opens there; the page of signed
documents is gone, so a letter opens for its own doctor alone again; and a step whose send is out is finished first, while one still in line
ends there with nothing sent, to be asked for again after a forward install. A document whose check was in line is marked as not checked, and
its doctor compares it themself before they sign it. It lets a document whose coding reads have begun finish, and stops the ones queued or
still in the specialty check, each to go on only by a person's Resume. Rehearsed on the test copy, not run on live.

## What is left

- The six items of cpt-studio/dictation/owed.py, before Dictation takes a real patient; and the two contracts only the owner can sign.
- One whole note with the real agents in each of the 41 specialties that had none, about 4 US dollars: the owner's to say.
- Pillow's advisory CVE-2026-137940 stays set aside by its id until 13.1.0 can be pinned; the older QuillMD application takes pypdf 7.2.0 or later in a change of its own.
- After the host's next daemon-reload: memory.swap.max of all four containers, read once more.
- The next release (6.2): a doctor's passkey at every signature, and the sealing of stored files with its switch off. The sealing is turned on by
  a later one, after the owner has a safe copy of its key.

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Under `/home/claude/cpt-studio-install-20261023/`:

- `app-20261224T224236989182Z-01-migrate.log` `fc089dd845495c04`
- `app-20261224T224236989182Z-02-nginx-t.log` `4ed61a0ca68c9ccf`
- `app-20261224T225321615147Z.json` `53a17ac444bcbf53`
- `converter-20261224T224149263576Z.json` `66bc977c8edf576d`
- `image-20261224T224103314199Z-01-docker-build.log` `25a263944eb69a37`
- `image-20261224T224130007405Z.json` `ac1fc09d7eca297a`
- `preflight-20261224T224035091006Z-01-nginx-t.log` `65f2f93b6a96af4a`
- `preflight-20261224T224041558303Z.json` `84110dadcc4e257c`
- `preflight-20261224T224206158411Z-01-nginx-t.log` `45ce9ca22c01937a`
- `preflight-20261224T224212316917Z.json` `5dcd43d057aa1b7f`
- `verify-20261224T225344665395Z.json` `2a9505aa45cd49ad`

Under `/home/claude/cpt-r61-act-20261224/release/act/`:

- `act-r61-preflight.log` `9d8f42c360131298`
- `act-r61-image.log` `883b319fb8b3e0f7`
- `act-r61-converter.log` `25cba7fea841402e`
- `model-access-20261224T224154Z.txt` `6ea3adc044dac853`
- `act-r61-preflight-before-app.log` `356c81453de05b2f`
- `pre-app-r61-0a1c394a7e1d.log` `d33c10da69bf37b1`
- `act-r61-app.log` `cab82e410d41cbfa`
- `act-r61-verify.log` `b763e7c9d5668bad`
- `post-check-r61-20261224T230329Z.log` `f7e7737a58c870fb`
- `baseline-r61-before-preflight-20261224T224029Z.txt` `c1c5e596478b5853`
- `baseline-r61-pre-app-20261224T224217Z.txt` `bff7b223c1a3599b`
- `baseline-r61-after-20261224T230330Z.txt` `66578400967723a1`
- `ci-revision-final-20261224T224015Z.txt` `5186b22c870679ac`
- `main-diff-r61-20261224T224009Z.console` `3d0be25a4123b9ed`
- `live-check-20261224T230344Z/summary.json` `12bf948991dd29c3`
- `access-act-20261224T234309Z.log` `4138c5dd4c8189ff`

Under `/home/claude/cpt-r61-act-20261224/lead/`:

- `told/told-1.md` `b28a69aaab8b4a69`
- `told/told-2.md` `63b291243cfc54e9`
- `told/told-3.md` `31afae2e563d7233`
- `ci/main-reading-20261224T211429Z.txt` `ca30fabc59f2e332`
- `ci/pr-reading-20261224T211423Z.txt` `315f544e92532da6`
- `proof/0a1c394a7e1d/result.json` `6849c9cc6d5b5d70`

## The told messages

- **21:41:44Z** (`told/told-1.md`): stay off, and run no other installer on the server, from 22:10 UTC until told; the window 22:20 to 00:20
  UTC; what it installs, for whom, what was tested and what was not; one window per dictated document; no AI cost at install, billing
  off, two free checks of the live key; what a switch-back would do; nothing needed from the owner.
- **22:12Z** (`told/told-2.md`): a correction: the install itself takes about 15 minutes, not 2; stay off from 22:15 UTC until told.
- **23:04:09Z** (`told/told-3.md`): installed, open again, other installers may run; what is new for every practice; it cost nothing; what the
  next version holds and that the key of the sealing will need a safe copy; made-up patients only, and what that waits for.

The owner sent no message between them.
