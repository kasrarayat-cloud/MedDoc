# CPT Studio release 6.0 (092e31de84f3 to 019b5b58c1be): Dictation finished by agents, with a library for 49 specialties, installed live on 2026-12-24

**Outcome.** Release 6.0 was installed on 2026-12-24 in its told window (16:20 to 18:00 UTC), under one declaration and through the
ruled-act door, each phase's receipt read before the next. Dictation Studio's notes are now an agent's work from the first word to the
last check: one agent hears which document was dictated, one writes it, one that did not write it compares every line with what was
said, and one corrects what was found. December's coded path (its word rules, its fixed forms, its table reader) is gone. The library
holds 510 kinds: the ten documents doctors make most in each of 49 specialties, ten general ones and ten schedules; a table or a schedule
may stand in any of them. A doctor can always write a document themself, from the words they confirmed; every member of the practice can
download a signed note's files; and what Dictation costs stands on the operator's Spending page
(docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md, DA-1 to DA-5 and DA-7 to DA-9).

The blue/green switch went from 9151 to 9150 at 16:56:02Z (app's S3), with 1,243 samples of the site, every one 200. No coding model, prompt or request, no
migration, no reference row, no image input and no provisioning moved, as declared; the client build did, so a page left open asks once
to be reloaded. The post-check: exit 0 on every part, 0 unexpected differences. The live check: 77 of 77. Billing stayed off. Dictation is on in
all ten practices: the five that had it, and since 17:08:30Z the other five, each by its own act (DA-6; below).

The act proves which code live runs, and that its library and its agents load there. That a note says what the doctor said rests on the
test made before it, on made-up dictations, never on a real one; no dictation was made on live for this act. Nor has a person made one yet:
a read-only reading of the live database at 2026-12-24T18:43:00Z counts 0 documents made since the switch, 0 dictations and 0 jobs
active.

## The revision, the declaration and the citations

- **The revision:** `019b5b58c1becb61bb450e69b460227b19325c0a`, the merge commit of PR #1609, after PR #1608 (2026-12-24, 14:12:28Z), its tree the head `cf05f24d7c11`'s. On main at the revision, each on its first attempt: secrets-scan 51602066344, CI 51602066395 (14:35:07Z) and
  cpt-studio 51602066407 (15:47:25Z: 5,452 Django tests, 29 skipped, and every other step). The pull request's own required checks had passed
  on the same tree. CI skips the tests that need a browser: they ran here on that tree, 91 of 91 in 13 modules.
- **The declaration:** docs/foundation/mutations/20261224-cpt-studio-release-6-0-install.md, commit `23086c266633` (16:18:41Z), PR
  #1611, merged 16:47:59Z as `a8f6ae2264e6`: committed 35 min 14 s before the act's first phase, merged 5 min 56 s before it. The
  pull request's CI and secrets-scan had passed on the same tree.
- **The package:** its tests 19 of 19 (1,984 of 1,984 checks), its 302 breakages all caught, the rehearsal passed at the revision.
  Two reviewers who read a frozen copy found sixteen things, none in the application; all sixteen were put right before the package
  named its revision. The code of the two pull requests had reviewers of its own, 106 findings in all (DECISIONS D1307 to D1310).

## The act, in order

| step | ended (UTC) | read |
|---|---|---|
| the reading against the Baseline | 16:53:50 | BASELINE PASS: 427 rows exactly, 40 coding rows as a finished coding moves them, one count that only grows, one that only falls and stood |
| preflight | 16:54:06 | exit 0 |
| image | 16:54:43 | exit 0, `sha256:34ac611ed618` |
| converter | 16:55:00 | exit 0, replaced and healthy |
| the two free token counts | 16:55:04 | `COUNTED: claude-opus-5-6 answers this key`, `COUNTED: claude-haiku-5-5 answers this key` |
| preflight again | 16:55:22 | exit 0 |
| pre-app | 16:55:34 | PRE-APP PASS: no job active, no run reserved, sending or unknown, no dictation on live; the library and the four agents read in the image |
| app | 17:06:28 | exit 0; S1 16:55:56, S3 16:56:02, S4 16:56:07; the old pair's drain ended at its 600 s bound (below) |
| verify | 17:06:54 | exit 0 |
| post-check | 17:07:16 | exit 0, 0 unexpected differences |
| live check | 17:07:23 | 77 of 77 |
| Dictation in the five newer practices | 17:08:30 | five acts, each exit 0; the reading after equal to the declared one |

From the image's start (16:54:12Z) to verify's end: 12 min 42 s, 10 minutes of them the drain, with the new pair already
serving. The stay-off ran from 16:15Z to the finish message, written at 17:09:25Z: about 54 minutes.

## Each declared line against what was read

- **Database deltas:** none declared. Read once: before the act 427 rows equal exactly; the 40 coding rows are a member's finished
  coding and the one count that moved is the dictation loop's own tick. After it, 0 unexpected differences.
- **Dictation's library and agents**, read in the image before the switch: 51 groups (49 specialties, the general documents, the schedules) with 510 kinds; `claude-haiku-5-5` hears the kind,
  `claude-opus-5-6` writes, checks and corrects. Dictations on live before the switch: 0.
- **The live key:** one free token count each of claude-opus-5-6 and claude-haiku-5-5 with the installed key, both answered at 16:55:04Z
  (`model-access-20261224T165500Z.txt`). Live had never asked its key for the second.
- **The static files:** app.js, dictation.js, dictation.css and ops.css move, each served by this tree's own hash; every other one is release
  5.2's. The client build is customer-2026-12-24, and a page of release 5.2 is told to reload, read by the live check.
- **The nine coding models**, in app's receipt, the web and the worker, each once, as release 5.2 left them:
  `CPT_STUDIO_MODEL_READER`, `CPT_STUDIO_MODEL_CHECKER`, `CPT_STUDIO_MODEL_QUOTE_CHECK`, `CPT_STUDIO_MODEL_SPECIALTY`, `CPT_STUDIO_MODEL_ANESTHESIA`, `CPT_STUDIO_MODEL_ANSWERED` are `claude-opus-5-6`;
  `CPT_STUDIO_CODER_MODEL`, `CPT_STUDIO_MODEL_ANSWER`, `CPT_STUDIO_MODEL_DATE` are `claude-fable-5-2`.
- **The no-swap limit:** memory in bytes: the web 1,073,741,824, the worker 2,684,354,560, the converter 1,610,612,736; swap.max 0 in each one's
  own cgroup and MemorySwapMax=1 in each unit, read by the post-check (its log is listed below). That they outlive a real daemon-reload
  is still to be seen at the host's next one.
- **Declared unmoved:** the seven feature settings; 8 documents at once and the 25-dollar ceiling; the worker's 2,560 MB; billing off;
  Dictation's settings and modes; every workspace's switch row; the clinical counts; the database container; the ingress (quillmd-cpt
  the revision's stage for 9150) and the co-tenants.

## The second act: Dictation in the five newer practices

Declared in the same commit (docs/foundation/mutations/20261224-cpt-studio-dictation-access-five-practices.md) and run through the same
door from 17:07:34Z to 17:08:30Z, after the post-check and the live check had passed: West Medical, NeuroSpine, Gastroenterology
Associates of Beverly Hills, Ophthalmology and Anesthesia. Each run wrote one append-only row and one security event. The reading after
equals the declared one: ten practices on, 5 rows to 10, 5 events to 10; no container, setting, document or member moved.

## The documents coded before the install

245 uploads, 156 of them coded, in 196 coding rounds; 30 rounds hold a page check (app's receipt and pre-app's reading).

Their codes, statuses, answers, page checks and decisions did not move, and nothing was sent again.

## The access report (S3 + 1 h)

windows (act, app's receipt app-20261224T170625109843Z.json: S1 2026-12-24T16:55:56Z, S3 2026-12-24T16:56:02Z, the availability record to 2026-12-24T17:06:18Z): the hour before 2026-12-24T15:55:56Z .. 2026-12-24T16:55:56Z; the new web's first hour, from S3 2026-12-24T16:56:02Z .. 2026-12-24T17:56:02Z
read whole: 2 file(s), cpt-studio-access.log, cpt-studio-access.log.1; the earliest line read 2026-12-23T00:05:01; lines without a time in the cpt_studio form (not counted): 0
== the hour before: 2026-12-24T15:55:56Z .. 2026-12-24T16:55:56Z
  cpt: 6 requests; 2xx 3, 3xx 2, 4xx 1, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /login/: 3, p50 9 ms, p95 13 ms
    HEAD /: 2, p50 5 ms, p95 6 ms
    GET other: 1, p50 10 ms, p95 10 ms
  admin: 18 requests; 2xx 0, 3xx 17, 4xx 1, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /: 12, p50 4 ms, p95 6 ms
    HEAD /: 5, p50 5 ms, p95 7 ms
    GET other: 1, p50 6 ms, p95 6 ms
  other: no request
== the hour after: 2026-12-24T16:56:02Z .. 2026-12-24T17:56:02Z
  cpt: 1290 requests; 2xx 1263, 3xx 3, 4xx 24, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /health/: 1243, p50 4 ms, p95 5 ms
    HEAD /static/*: 11, p50 2 ms, p95 3 ms
    GET /login/: 6, p50 4 ms, p95 11 ms
    GET other: 6, p50 4 ms, p95 11 ms
    GET /api/bulk: 3, p50 53 ms, p95 101 ms
    GET /api/session: 3, p50 7 ms, p95 23 ms
    GET /dictation/: 3, p50 4 ms, p95 13 ms
    GET /: 2, p50 6 ms, p95 39 ms
    GET /api/dictations: 2, p50 9 ms, p95 52 ms
    GET /dictation: 2, p50 3 ms, p95 33 ms
    GET /ops/: 2, p50 9 ms, p95 12 ms
    GET /api/billing: 1, p50 10 ms, p95 10 ms
    GET /api/billing/activity.csv: 1, p50 10 ms, p95 10 ms
    GET /api/encounters: 1, p50 3 ms, p95 3 ms
    GET /ops/billing: 1, p50 10 ms, p95 10 ms
    GET /static/*: 1, p50 4 ms, p95 4 ms
    POST /login/: 1, p50 235 ms, p95 235 ms
    POST /logout/: 1, p50 14 ms, p95 14 ms
  admin: 59 requests; 2xx 19, 3xx 23, 4xx 17, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /: 16, p50 4 ms, p95 8 ms
    GET other: 12, p50 4 ms, p95 6 ms
    GET /health/: 9, p50 4 ms, p95 13 ms
    HEAD /: 6, p50 3 ms, p95 10 ms
    GET /login/: 4, p50 9 ms, p95 13 ms
    GET /static/*: 4, p50 3 ms, p95 3 ms
    HEAD /static/*: 4, p50 3 ms, p95 3 ms
    GET /api/session: 3, p50 5 ms, p95 14 ms
    GET /ops/people: 1, p50 4 ms, p95 4 ms
  other: no request
== 5xx, every host, every request but /health/ (9.8 as the lead's ruling R3P-1, D-R2-55: a count, never a rate)
  the new web's first hour, from S3: 0
  the hour before S1 (context only, never judged): 0
  every request to /health/ set aside, never counted here: the hour after 1252 (5xx 0), the hour before 0 (5xx 0); the availability record to 2026-12-24T17:06:18Z
no 5xx from the new web in its first hour, from S3, to any request but /health/ (the hour before 0, context only); /health/ 5xx after the availability record's end: 0: none to judge

## The cost

- **At install: nothing.** Two free token counts; no document, no dictation, nothing generated.
- **After it:** a coding costs what it did. A dictated note cost 3 to 16 US cents of AI in the test, about 9 on average, the speech aside.
- **The paid test:** 1.83 US dollars, on made-up dictations, every answer read by hand (DECISIONS D1305, D1307). It went about 2 cents over
  what was left for tests, and no paid test follows without the owner's word.

## Deviations and findings

- **None from the declaration in force.** The drain ran to the installer's own bound of 600 s: no connection was left to the old web,
  and two old nginx workers were still shutting down (`bounded_out` true). The new pair served from 16:56:02Z throughout.
- **One stop of the lead's own tools before the declaration:** at 16:15:40Z the final check stopped on a citation value not yet written.
  It was written from the readings kept and the check run again whole (passed 16:18:23Z). The next package writes the value with the readings.

## Known limits

The declaration's Known limits and What is not claimed stand as written. The ones to remember first:

- **the agents were tested on twelve whole made-up dictations**, read by one reader who is no doctor. They cover 8 specialties: in the
  other 41 no whole note was written by the real agents, and a change asked for in words was not tried either;
- **an agent can be wrong, and code does not judge what it wrote** (DA-5): a second agent does, and the doctor reads and signs;
- **made-up patients only**, until the ten items of `cpt-studio/dictation/owed.py` are done and the contracts with the two vendors
  are signed;
- a note whose text would need more than 24,000 tokens, about 2,250 dictated words, ends "too long" and is dictated in two parts;
- release 5.2's limits on how documents are coded still stand.

## The switch-back pair

Release 5.2's, `092e31de84f3`, image `sha256:a20be4f65154`, kept and read by the post-check. The way back is
`act_r60.sh switch-back`: `switchback_read_r60.sh` first, then a decision file, then the pair on 9151 (RUNBOOK-r60.md, item 12), with
the same nine models. Under it Dictation Studio shows December's page and sends nothing; a note made by release 6.0 cannot be opened
there, and a signed one keeps its files; a check or a correction still queued or running at the switch leaves its dictation being written
for good, so the read waits until there is none. It lets a document whose coding reads have begun finish, and stops the ones queued or
still in the specialty check, each to go on only by a person's Resume. Rehearsed on the test copy, not run on live.

## What is left

- The ten items of cpt-studio/dictation/owed.py, before Dictation takes a real patient; and the two contracts only the owner can sign.
- One whole note with the real agents in each of the 41 specialties that had none, about 4 US dollars: the owner's to say.
- Pillow's advisory CVE-2026-137940 stays set aside by its id until 13.1.0 can be pinned; the older QuillMD application takes pypdf 7.2.0 or later in a change of its own.
- After the host's next daemon-reload: memory.swap.max of all four containers, read once more.
- The next release (6.1): the signed documents of every kind for the practice's members, a leaving practice's whole export, a hold on
  records under a legal claim, and a key of its own for each recording. After it a passkey at every signature.

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Under `/home/claude/cpt-studio-install-20261023/`:

- `app-20261224T165541193325Z-01-migrate.log` `3b2acf488803be14`
- `app-20261224T165541193325Z-02-nginx-t.log` `6895635fc5bf8386`
- `app-20261224T170625109843Z.json` `fa44bf69f35a049c`
- `converter-20261224T165457979325Z.json` `85c7147db4b9f337`
- `image-20261224T165412634264Z-01-docker-build.log` `0d19a5dc6b8173e7`
- `image-20261224T165438511655Z.json` `6236ce4a8b402eb9`
- `manage-20261224T170734583066Z-01-dictation-access.log` `dd38ff5cd484ceec`
- `manage-20261224T170742146927Z.json` `8fb2ffce4f193365`
- `manage-20261224T170745881442Z-01-dictation-access.log` `e7978dbfad9d1eda`
- `manage-20261224T170753037306Z.json` `2fc3bd25d5a49f09`
- `manage-20261224T170757175923Z-01-dictation-access.log` `b8a3a383954bc04c`
- `manage-20261224T170804762746Z.json` `e2a6741c0ff36136`
- `manage-20261224T170808520561Z-01-dictation-access.log` `b2fdd9bea4759cc2`
- `manage-20261224T170816275935Z.json` `996bca6bc833a477`
- `manage-20261224T170819840762Z-01-dictation-access.log` `c0eaf8be6db8e3bb`
- `manage-20261224T170827220287Z.json` `558a10ae9bcd7e6a`
- `preflight-20261224T165355374942Z-01-nginx-t.log` `6b343ae473c2b8eb`
- `preflight-20261224T165401882297Z.json` `66b544f5277738d4`
- `preflight-20261224T165511746738Z-01-nginx-t.log` `da4e003a77123665`
- `preflight-20261224T165518029548Z.json` `63806e1c84744f05`
- `verify-20261224T170650317822Z.json` `9f3fb8fa2d251ed0`

Under `/home/claude/cpt-r60-act-20261224/release/act/`:

- `act-r60-preflight.log` `31bd5dfc5d219ae5`
- `act-r60-image.log` `60e615be3194ac32`
- `act-r60-converter.log` `6a3eeac5672b6789`
- `model-access-20261224T165500Z.txt` `9de4ef2c3c3c9aa4`
- `act-r60-preflight-before-app.log` `810dd883fbf688e5`
- `pre-app-r60-019b5b58c1be.log` `6de610955718ed5a`
- `act-r60-app.log` `47561ea18b76f73e`
- `act-r60-verify.log` `f4231b540ba6f6e2`
- `post-check-r60-20261224T170706Z.log` `2ece29709b3f906c`
- `baseline-r60-before-preflight-20261224T165347Z.txt` `b818998f11a3e004`
- `baseline-r60-pre-app-20261224T165522Z.txt` `8b9e4bfd9d258f8d`
- `baseline-r60-after-20261224T170707Z.txt` `2acc6bf7c9c02fa0`
- `ci-revision-final-20261224T164809Z.txt` `2d211b35b70ff327`
- `main-diff-r60-20261224T161713Z.console` `54da148132ae39e8`
- `live-check-20261224T170720Z/summary.json` `fa8df1f1740e1c19`
- `access-act-20261224T175740Z.log` `1f28112dc2329467`

Under `/home/claude/cpt-r60-act-20261224/lead/`:

- `told/told-1.md` `9ba3f03080cab245`
- `told/told-2.md` `925bcb9d9c746577`
- `ci/main-reading-20261224T154806Z.txt` `9b75cd52a1bf0a28`
- `ci/pr-reading-20261224T155516Z.txt` `4706e40aec1aa066`
- `proof/019b5b58c1be/result.json` `8259e68127806c1f`
- `access5/run/before-20261224T170726Z.txt` `4f3983e905d01838`
- `access5/run/expected-20261224T170726Z.txt` `27282dd8a2c6d66c`
- `access5/run/after-20261224T170830Z.txt` `48f6088c20d52cce`
- `access5/run/compare-20261224T170830Z.txt` `d458f395000b95e2`

## The told messages

- **15:56:15Z** (`told/told-1.md`): stay off, and run no other installer on the server, from 16:15 UTC until told; the window 16:20 to 18:00
  UTC; what it installs, for whom, what was tested and what was not; what a dictation costs; no AI cost at install, billing off, two free
  checks of the live key; what a switch-back would do; nothing needed from the owner.
- **17:09:25Z** (`told/told-2.md`): installed, open again, other installers may run; all ten accounts have Dictation; how to try it; what
  was not tested with the real AI, and what a test of it costs; made-up patients only, and what that waits for on each side; the first
  hour's error log is read after 17:57 UTC.

The owner sent no message between the two.
