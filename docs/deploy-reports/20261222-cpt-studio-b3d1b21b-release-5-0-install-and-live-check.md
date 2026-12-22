# CPT Studio release 5.0 (0ed1c68c16aa to b3d1b21b71e4): Claude Opus 5.6 takes the specialty check, anesthesia and the rounds made after an answer, installed live on 2026-12-22

**Outcome.** Release 5.0 was installed on 2026-12-22 in its told window (11:00 to 13:00 UTC), under one declaration and through the
ruled-act door, each phase's receipt read before the next. It moves 3 settings from `claude-fable-5-2` to
`claude-opus-5-6`: `CPT_STUDIO_MODEL_SPECIALTY`, `CPT_STUDIO_MODEL_ANESTHESIA`, `CPT_STUDIO_MODEL_ANSWERED`. The bulk upload's date reads, the document search and
Dictation stay on Claude Fable 5.2, because no paid test has shown them on Opus 5.6 (docs/foundation/rulings/2026-12-21-cpt-studio-opus-5-6.md,
R50-1 to R50-3).

The blue/green switch went from 9150 to 9151 at 11:24:14Z (app's S3), with 303 samples of the site, every one 200. No migration, no reference data, no
provisioning, as declared. The post-check: exit 0 on every part, 0 unexpected differences. The live check: 76 of 76. Billing stayed off, Dictation as
release 4.9 left it.

The act proves which model each send is told to use, in app's receipt and in both containers. It does not prove what the
model answers there: the paid runs were made on test copies. Nobody uploaded a document in the first hour, so no document had yet been coded by this release on live when this report was written.

## The revision, the declaration and the citations

- **The revision:** `b3d1b21b71e4e55db1c7a614e09a14a6e685d77e`, PR #1598's merge commit (09:02:35Z; it corrected the gate's own list of tests after release 5.0's PR #1597 had merged: D1282), its tree the head `7f2009ae9a7b`'s. On main at the revision, each on its first attempt: secrets-scan 51017301599,
  CI 51017301407 (09:31:21Z) and cpt-studio 51017301568 (10:25:31Z: 6,519 Django tests, 30 skipped). The pull request's own
  cpt-studio run 51011788233 failed after the merge, on one billing test that depends on the order the database returns rows
  in; the cause was shown before the act and is in the declaration's CI_CITATION (D1287, D1288).
- **The declaration:** docs/foundation/mutations/20261222-cpt-studio-release-5-0-install.md, commit `6afaa98ff5f6` (10:48:01Z), PR
  #1599, merged 11:17:45Z as `4cc60220c9e0`: committed 34 min before the act's first phase, merged 4 min 34 s before it. The
  pull request's CI and secrets-scan had passed on the same tree; main's own CI on the merge passed at 11:49:12Z, after the
  act, as declared.
- **The package:** 59 files, each equal to its recorded hash; its tests 19 of 19 (1,736 of 1,736 checks), its 195 breakages all
  caught, the rehearsal passed, all at the revision (D1286). Two reviewers who did not build it found 22 points, none that
  stops the install or loses anything; each was answered before the package named its revision (D1283).

## The act, in order

| step | ended (UTC) | read |
|---|---|---|
| the reading against the Baseline | 11:22:12 | BASELINE PASS: 425 rows exactly, 40 coding rows as a finished coding moves them, one count that only grows |
| preflight | 11:22:30 | exit 0 |
| image | 11:23:05 | exit 0, `sha256:ff80826c4758` |
| converter | 11:23:21 | exit 0, replaced and healthy |
| the free token count | 11:23:24 | `COUNTED: claude-opus-5-6 answers this key` |
| preflight again | 11:23:41 | exit 0 |
| pre-app | 11:23:46 | PRE-APP PASS: no job active, no run reserved, sending or unknown |
| app | 11:26:48 | exit 0; S1 11:24:07, S3 11:24:14, S4 11:24:18; the old pair drained in 130.2 s |
| verify | 11:27:11 | exit 0 |
| post-check | 11:37:05 | exit 0, 0 unexpected differences |
| live check | 11:37:10 | 76 of 76 |

From the image's start (11:22:34Z) to verify's end: 4 min 37 s. The stay-off ran from 10:47Z to the finish message at
11:39:17Z: 52 minutes.

## Each declared line against what was read

- **Database deltas:** none declared. Read none: before the act 425 rows equal
  exactly; the 40 coding rows and the one count that moved are a member's finished coding and the dictation loop's own tick.
  After it, 0 unexpected differences.
- **The nine coding models**, in app's receipt, the web and the worker, each once: `CPT_STUDIO_MODEL_READER`, `CPT_STUDIO_MODEL_CHECKER`, `CPT_STUDIO_MODEL_QUOTE_CHECK`, `CPT_STUDIO_MODEL_SPECIALTY`, `CPT_STUDIO_MODEL_ANESTHESIA`, `CPT_STUDIO_MODEL_ANSWERED` are
  `claude-opus-5-6`; `CPT_STUDIO_CODER_MODEL`, `CPT_STUDIO_MODEL_ANSWER`, `CPT_STUDIO_MODEL_DATE` are `claude-fable-5-2`.
- **Declared unmoved:** the seven feature settings; 8 documents at once and the 25-dollar ceiling; the worker's 2,560 MB with no
  swap; billing off; Dictation's settings and modes; every workspace's switch row; the clinical counts; the database container; the
  ingress (quillmd-cpt the revision's stage for 9151) and the co-tenants.

## The access report (S3 + 1 h)

The package's access report ran at 12:24:58Z, exit 0 (`lead/window/access-report.txt`, sha256 `5ddb59be06e97b66`). A run at 12:24:41Z
had refused, exit 2, because the lead's command did not name the revision. It read both access log files whole, with no line lacking
a time. Its windows come from app's own receipt:

- **the hour before S1** (10:24:07Z to 11:24:07Z): cpt 3 requests, admin 14, 5xx 0 (context only, never judged);
- **the new web's first hour from S3** (11:24:14Z to 12:24:14Z): cpt 344 requests (2xx 317, 3xx 4, 4xx 23, 5xx 0) and
  admin 44 (2xx 18, 3xx 21, 4xx 5, 5xx 0); no 429 and no 503. The live check ran inside this hour and makes refused requests
  on purpose; the 4xx were counted, not read one by one. The 311 requests to /health/ (5xx 0) are set aside.

**The verdict: no 5xx from the new web in its first hour, and no /health/ 5xx after the availability record's end.** Nobody
uploaded or opened a document in that hour (0 document views), so it says nothing about a document coded by this release.

## The cost

- **At install: nothing.** One free token count; no document, nothing generated.
- **The paid checks that carried the change:** $10.61 by the test bench's prices, for four checks: the specialty check on ten
  documents ($0.84), six anesthesia records ($5.00, about $12 on Claude Fable 5.2), three answered rounds ($2.07) and the
  family check, four answered rounds ($2.69). All passed, two of the anesthesia records by the lead's reading of a rule older
  than the test. Two very poor scans were read too, both right ($0.64). One run each.

## Deviations and findings

- **None in the act.** Nothing departed from the declaration.
- **The revision moved once before the declaration.** Release 5.0's own pull request, #1597, merged on the required checks and
  its long run then failed: the gate's list named five tests by their old names. #1598 corrected the list and became the
  revision (D1282). A script now reads that list before a push.
- **The told window was wider than the act needed** (two hours for about 15 minutes), in case a check had to run again.

## Known limits

The declaration's Known limits and What is not claimed stand as written. The ones to remember first:

- every paid check was one run of each made-up document, and no real doctor's document was among them;
- the Billing page's 30-day average holds both models' documents for a month;
- a switch-back gives release 4.9's web and worker release 4.9's own nine models, but its one-shot commands this release's.

## The switch-back pair

Release 4.9's, `0ed1c68c16aa`, image `sha256:3f560317cfb3`, kept and read by the post-check. The way back is
`act_r50.sh switch-back`: `switchback_read_r50.sh` first, then a decision file, then the pair on 9150 (RUNBOOK-r50.md, item
12), with release 4.9's own nine models (D1273). It stops every document in line, each to go on only by a person's Resume; a
document stopped in the middle of its specialty check has that check made, and paid for, again. Rehearsed on the test copy, not
run on live.

## What is left

- Release 5.1, the scan fix: pull request #1600.
- The owner's review of the second spine document, with its two open questions: its second pass runs on Claude Opus 5.6.
- The bulk upload's date reads and the document search stay on Claude Fable 5.2 until a paid test shows them on Opus 5.6.
- Pillow's advisory CVE-2026-137940 stays set aside by its id until 13.1.0 can be pinned.

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Under `/home/claude/cpt-studio-install-20261023/`:

- `app-20261222T112352500148Z-01-migrate.log` `3b2acf488803be14`
- `app-20261222T112352500148Z-02-nginx-t.log` `fc1c0441ec6bd9c5`
- `app-20261222T112645351051Z.json` `14a2f296d70a6b72`
- `converter-20261222T112318351652Z.json` `cf6486e4b16c83bb`
- `image-20261222T112234929679Z-01-docker-build.log` `8e2614135af2d9a8`
- `image-20261222T112259862957Z.json` `cb288e45a1d5a309`
- `preflight-20261222T112219564568Z-01-nginx-t.log` `3bdc87d5f4f05326`
- `preflight-20261222T112225283710Z.json` `55a93c8353199293`
- `preflight-20261222T112330590692Z-01-nginx-t.log` `943fa782403cbf1e`
- `preflight-20261222T112336255075Z.json` `821c68baf621d7a6`
- `verify-20261222T112707112984Z.json` `73da8e4e129e9aba`

Under `/home/claude/cpt-r50-act-20261222/release/act/`:

- `act-r50-preflight.log` `790dd664f85c5eb2`
- `act-r50-image.log` `ccef70c2d875fcce`
- `act-r50-converter.log` `6b9effb6e3cccb29`
- `model-access-20261222T112321Z.txt` `ce43b1e402ee8c34`
- `act-r50-preflight-before-app.log` `1d5d2e0f0612384d`
- `pre-app-r50-b3d1b21b71e4.log` `cf0cda6482d4b7bd`
- `act-r50-app.log` `ada721ad776b72f0`
- `act-r50-verify.log` `177dea041d81f348`
- `post-check-r50-20261222T113658Z.log` `8fbd9b92c342ca89`
- `baseline-r50-before-preflight-20261222T112212Z.txt` `b432aaeecb3978c3`
- `baseline-r50-pre-app-20261222T112341Z.txt` `8c5f67077dbd94e3`
- `baseline-r50-after-20261222T113659Z.txt` `cbeb6b4cdc067b33`
- `ci-revision-final-20261222T111758Z.txt` `f0004e351b96c525`
- `main-diff-r50-20261222T111727Z.console` `f20f3757257b6376`
- `main-diff-r50-20261222T111751Z.console` `738cf4a187b9806d`
- `live-check-20261222T113708Z/summary.json` `2bd34d60d5ee9529`

Under `/home/claude/cpt-r50-act-20261222/lead/`:

- `told/told-1.md` `520962c49f416a59`
- `told/told-2.md` `67fb3db7380832df`
- `window/step-post.txt` `aaaac4fe064cb54f`
- `window/step-live.txt` `7871293df3285e9e`
- `window/access-report.txt` `5ddb59be06e97b66`
- `ci/main-reading-20261222T102708Z.txt` `99448e864e91d6d7`
- `ci/cause-50996463067-attempt-1.txt` `653e4d704470e6b9`
- `ci/cause-51011788233-attempt-1.txt` `b576a3e7bab5a5f0`

## The told messages

- **10:30:07Z** (`told/told-1.md`): the window 11:00 to 13:00 UTC; stay off from 10:47 UTC until told; what moves and what stays;
  the tests' results and their limits; one free check of the key; what a switch-back would do.
- **11:39:17Z** (`told/told-2.md`): installed, open again, no reload; the second spine document can be answered; the first
  hour's error log is read after 12:24 UTC, and a message follows only if it shows a problem.

The owner sent no message between the two.
