# CPT Studio release 4.9 (2bd81d4e443f to 0ed1c68c16aa): Claude Opus 5.6 takes the coding of a document's own round, installed live on 2026-12-22 - no row moved, the post-check exact, the live check 76 of 76 and the first hour

**Outcome.** Release 4.9 was installed on 2026-12-22 in its told window (05:00 to 06:30 UTC), under one declaration and
through the ruled-act door, each phase's receipt read before the next. It changes one thing, on the owner's order of
2026-12-21: the reader, the independent checker and the quote check of a document's **own** round are sent to
`claude-opus-5-6` in place of `claude-fable-5-2`. The specialty check, anesthesia, a round made after an answer or a
corrected date (its reader and checker), the date reads, the document search and Dictation stay on Fable 5.2, because no
paid test has shown them on Opus 5.6 (docs/foundation/rulings/2026-12-21-cpt-studio-opus-5-6.md, R49-1 to R49-5).

The blue/green switch went from 9151 to 9150 at 05:02:03Z (app's S3), with 302 samples of the site, every one 200. No
migration, no reference data, no provisioning, as declared. The post-check ended exit 0 with 0 unexpected differences, the
live check 76 of 76. Billing stayed off, Dictation as release 4.8 left it.

**No document had been coded by Claude Opus 5.6 on live when this act ended.** The act proves which model each send is told
to use, in app's receipt and in both containers. It does not prove what the model answers there: the paid runs were made on
test copies. The owner was told so.

## The revision, the declaration and the citations

- **The revision:** `0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643`, PR #1594's merge commit (02:43:24Z), its tree the head
  `b016dcec5`'s. On main: secrets-scan 50956563067 and cpt-studio 50956563144 (02:43:27Z to 04:30:42Z) success on the first
  attempt; CI 50956563072 success on its **second**. Attempt 1 failed one step, a form test of QuillMD's that waits a fixed
  20 ms (rebuild/ops/test_submission_recovery.cjs line 34). Its cause was shown before the job was run again, and is written
  in the declaration's CI_CITATION and in `lead/ci/cause-50956563072-attempt-1.txt`.
- **The declaration:** docs/foundation/mutations/20261222-cpt-studio-release-4-9-install.md, commit `24752dece89a`
  (04:30:53Z), PR #1595, merged 04:51:51Z as `c3d50d5fc317`, 8 min 10 s before the act's first step. Main's own CI and
  secrets-scan on that merge passed at 05:15:03Z, after the act: the act waited for the pull request's checks on the same
  tree, as declared (D1263).
- **The package:** 68 files, each equal to its recorded hash; its tests 19 of 19, its 183 breakages all caught, the rehearsal
  passed, all at the revision (D1266, D1267).

## The act, in order

| step | ended (UTC) | read |
|---|---|---|
| the reading against the Baseline | 05:00:04 | BASELINE PASS: 422 rows exactly, nothing moved since 04:30:17Z |
| preflight | 05:00:19 | exit 0 |
| image | 05:00:55 | exit 0, `sha256:3f560317cfb3` |
| converter | 05:01:10 | exit 0, replaced and healthy |
| the free token count | 05:01:16 | `COUNTED: claude-opus-5-6 answers this key` |
| preflight again | 05:01:31 | exit 0 |
| pre-app | 05:01:36 | PRE-APP PASS: no job active, no run reserved, sending or unknown |
| app | 05:04:37 | exit 0; S1 05:01:57, S3 05:02:03, S4 05:02:07; the old pair drained in 130.5 s |
| verify | 05:04:54 | exit 0 |
| post-check | 05:12:16 | exit 0, 0 unexpected differences |
| live check | 05:12:21 | 76 of 76 |

From the image's start (05:00:24Z) to verify's end: 4 min 30 s. The stay-off ran from 04:30Z to the finish message at
05:13:06Z: 43 minutes.

## Each declared line against what was read

- **Database deltas:** none declared, none read. Both comparisons, before app and after it, found every row equal but the
  set-aside ones.
- **The nine coding models**, in app's receipt, the web and the worker, each once: `CPT_STUDIO_MODEL_READER`,
  `CPT_STUDIO_MODEL_CHECKER` and `CPT_STUDIO_MODEL_QUOTE_CHECK` are `claude-opus-5-6`; `CPT_STUDIO_CODER_MODEL`,
  `CPT_STUDIO_MODEL_SPECIALTY`, `CPT_STUDIO_MODEL_ANSWER`, `CPT_STUDIO_MODEL_DATE`, `CPT_STUDIO_MODEL_ANESTHESIA` and
  `CPT_STUDIO_MODEL_ANSWERED` are `claude-fable-5-2`.
- **Unmoved, as declared:** the seven feature settings; 8 documents at once and the 25-dollar ceiling; the worker's 2,560 MB
  with no swap; billing off; Dictation's settings and modes; every workspace's switch row; the clinical counts; the database
  container; the ingress (quillmd-cpt the revision's stage for 9150) and the co-tenants.
- **The new pair** ran its first ten minutes with no restart and nothing killed for memory.

## The access report (S3 + 1 h)

The package's access report ran at 06:02:16Z, exit 0 (`lead/report/access-act.txt`, sha256 `8b2e8f9281a1a4c5`). It read both access log
files whole, with no line lacking a time. Its windows come from app's own receipt:

- **the hour before S1** (04:01:57Z to 05:01:57Z): cpt 8 requests, admin 14, 5xx 0 (context only, never judged);
- **the new web's first hour from S3** (05:02:03Z to 06:02:03Z): cpt 360 requests (2xx 324, 3xx 4, 4xx 32, 5xx 0) and
  admin 50 (2xx 21, 3xx 22, 4xx 7, 5xx 0); no 429 and no 503. The live check ran inside this hour and makes refused requests
  on purpose; the 4xx were counted, not read one by one. The 312 requests to /health/ (5xx 0) are set aside.

**The verdict: no 5xx from the new web in its first hour, and no /health/ 5xx after the availability record's end.** Nobody
uploaded or opened a document in that hour (0 document views), so it says nothing about a document coded by Claude Opus 5.6.

## The cost

- **At install: nothing.** One free token count; no document, nothing generated.
- **The paid test that carried the change** (D1257 to D1260): $13.09 for 47 runs. On the 25 hard documents Claude Opus 5.6 had
  20 right, 4 held for a person and 1 wrong code; Claude Fable 5.2 21, 3 and 1. The other 21 it was sent (12 easier ones,
  7 eye documents, 2 tall photos) were all exact. About $0.43 a hard document against $0.96. The count hangs on one disputed
  document (D1260 point 2), and one document of difference is chance: the owner was told "as accurate", never "better".

## Deviations and findings

- **None in the act.** Nothing departed from the declaration.
- **A practice run wrote the real told message's file** at 03:12:53Z, because its path swap matched nothing. It was moved
  aside unsent, and the message sent at 03:56:19Z is the one the declaration cites.
- **A dependency advisory was published while the release's test ran** (CVE-2026-137940, Pillow's ImageMath, which nothing
  here imports). It is set aside by its id in both audits until Pillow 13.1.0 is pinned (D1266).
- **The told window was wider than the act needed** (90 minutes for about 6), in case a check had to run again.

## Known limits

The declaration's Known limits and What is not claimed stand as written. The ones to remember first:

- a document that gets a question or a corrected date is coded by both models in turn;
- the Billing page's 30-day average holds documents of both models until 2027-01-21 at the latest;
- one Claude Fable 5.2 read in an answered round reserves up to 14% more than in release 4.8;
- no real doctor's document was paid-checked.

## The switch-back pair

Release 4.8's, `2bd81d4e443f`, image `sha256:1dd4928a495b`, kept and read by the post-check. The way back is
`act_r49.sh switch-back`: `switchback_read_r49.sh` first, then a decision file, then the pair on 9151 (RUNBOOK-r49.md, item
12). It stops every document in line, each to go on only by a person's Resume; every round is then coded on Claude Fable 5.2,
and what Claude Opus 5.6 coded keeps its codes and shows at twice its real cost. Rehearsed on the test copy, not run on live.

## What is left

- The anesthesia owner's first sign-in, by 2026-12-24T12:39:39Z (release 4.8's).
- The follow-up branch (D1265's seven minor findings, the repair of the 20 ms test, and the eleven findings of its own
  refutation, D1269): its own pull request, live only with a later release.
- The next models to move, each only on a paid test of its own. The specialty check passed in a run started at
  05:22Z the same day: Claude Opus 5.6 stopped 10 of 10 made-up documents of another practice's specialty (D1269). Anesthesia and answered rounds were
  under test when this report was written (D1270, D1271). None of them is live.

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Under `/home/claude/cpt-studio-install-20261023/`:

- `app-20261222T050141763399Z-01-migrate.log` `3b2acf488803be14`
- `app-20261222T050141763399Z-02-nginx-t.log` `b6e30b05da90bf0a`
- `app-20261222T050434048781Z.json` `a3944efcbae3ecf1`
- `converter-20261222T050107670042Z.json` `5b08d117aeebfd90`
- `image-20261222T050024502394Z-01-docker-build.log` `ca4a22e67c0b9034`
- `image-20261222T050050365830Z.json` `a1046bf9612c3772`
- `preflight-20261222T050009196346Z-01-nginx-t.log` `96dc087a4c7e67c3`
- `preflight-20261222T050015172259Z.json` `7bfe935bd31e9e24`
- `preflight-20261222T050120602588Z-01-nginx-t.log` `e5b5d811982f9e8a`
- `preflight-20261222T050126272031Z.json` `3124035627d2bfe9`
- `verify-20261222T050449588631Z.json` `5da27b4127091981`

Under `/home/claude/cpt-r49-act-20261221/release/act/`:

- `act-r49-preflight.log` `453a259524d96525`
- `act-r49-image.log` `a1ecc5f71a02a94d`
- `act-r49-converter.log` `4204f35ab9a226f5`
- `model-access-20261222T050112Z.txt` `e10b27844d3d3d7a`
- `act-r49-preflight-before-app.log` `768e9bdac2c16cca`
- `pre-app-r49-0ed1c68c16aa.log` `065ff736ed87b583`
- `act-r49-app.log` `499a7dc344513a3b`
- `act-r49-verify.log` `5c45717187576e51`
- `post-check-r49-20261222T051210Z.log` `23e30f2b1975a0fa`
- `baseline-r49-before-preflight-20261222T050001Z.txt` `ff544b3d6c59da52`
- `baseline-r49-pre-app-20261222T050131Z.txt` `7da10fa0f230ff9a`
- `baseline-r49-after-20261222T051210Z.txt` `11bc0502005b1c09`
- `ci-revision-final-20261222T045205Z.txt` `dab0f5e1ff65db7c`
- `live-check-20261222T051219Z/summary.json` `e6541772accf52fb`

Under `/home/claude/cpt-r49-act-20261221/lead/`:

- `told/told-1.md` `0f9b3d7d0349ce28`
- `told/finished-1.md` `16af8a18d67f0c4e`
- `window/post-1.out` `34778af92c720daf`
- `window/live-1.out` `49f50ccd733784eb`
- `ci/cause-50956563072-attempt-1.txt` `c935458560d1abf4`

## The told messages

- **03:56:19Z** (`told/told-1.md`): stay off CPT Studio from 04:30 UTC (8:30 pm Pacific) until told; the window 05:00 to 06:30
  UTC; about 6 minutes; one free check of the key.
- **05:13:06Z** (`told/finished-1.md`): finished and open again; each step's model; cost and accuracy as measured; no document
  coded on live yet, so look closely at the first; the anesthesia owner's date.

The owner sent no message between the two.
