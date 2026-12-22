# CPT Studio release 5.1 (b3d1b21b71e4 to e39a44bbe97e): on a scanned page each code shows its own quotes, looked for again and marked there, installed live on 2026-12-22

**Outcome.** Release 5.1 was installed on 2026-12-22 in its told window (16:45 to 18:45 UTC), under one declaration and through the
ruled-act door, each phase's receipt read before the next. A scan whose file also holds one line of typed text, such as a fax
header, showed that line as the quote of every code, and nothing looked for the codes' own quotes on the page. Now each code
shows the words the coding review quoted, Claude Opus 5.6 looks for each of them again on the page image, and the page draws a
box where it found them. Two kinds of ready code wait for a person: one with no citation that may rest on a page nobody could look
at, and one for which that line was all that was cited and the coding review gave no quote of its own
(docs/foundation/rulings/2026-12-22-cpt-studio-release-5-1.md, R51-1 to R51-7).

The blue/green switch went from 9151 to 9150 at 18:12:12Z (app's S3), with 1,243 samples of the site, every one 200. No coding model, installer line,
migration, reference row or provisioning moved, as declared. The post-check: exit 0 on every part, 0 unexpected differences. The live check: 77 of 77.
Billing stayed off, Dictation as release 5.0 left it.

The act proves which code live runs. It does not prove what a second reading answers there, or that a box stands on the right
words: the paid check of that was made on four made-up scans. Nobody uploaded a document in the first hour, so no scan had yet been coded by this release on live when this report was written.

## The revision, the declaration and the citations

- **The revision:** `e39a44bbe97e633dd1a12aa2467c91084ba92ea0`, PR #1600's merge commit (15:19:57Z), its tree the head `3014df191918`'s. On main at the revision, each on its first attempt: secrets-scan 51094065728, CI 51094065697 (15:49:57Z) and
  cpt-studio 51094065733 (17:35:47Z: 6,575 Django tests, 31 skipped; 135 min 45 s, the longest of the passing runs listed that
  day, its limit 160). The pull request's own cpt-studio run 51071878214 had passed on the same tree at 15:40:12Z.
- **The declaration:** docs/foundation/mutations/20261222-cpt-studio-release-5-1-install.md, commit `c7c89518b112` (17:35:40Z), PR
  #1602, merged 18:08:02Z as `399184568ab7`: committed 34 min 27 s before the act's first phase, merged 2 min 5 s before it. The
  pull request's CI and secrets-scan had passed on the same tree. It replaced the declaration of `3d6fd0e048ee` (16:20:48Z) on the
  same pull request; no phase ran under that one.
- **The package:** 59 files, each equal to its recorded hash; its tests 19 of 19 (1,762 of 1,762 checks), its 213 breakages all caught, the rehearsal passed
  (71 gates, every load line 200), at the revision (D1296). Two reviewers who read a frozen copy found nothing that stops or
  breaks the act, and 26 smaller points, nearly all on its words; each was answered before the package named its revision (D1295).

## The act, in order

| step | ended (UTC) | read |
|---|---|---|
| the reading against the Baseline | 18:10:03 | BASELINE PASS: 427 rows exactly, 40 coding rows as a finished coding moves them, one count that only grows, one that only falls and stood |
| preflight | 18:10:18 | exit 0 |
| image | 18:10:56 | exit 0, `sha256:2d926a577f33` |
| converter | 18:11:15 | exit 0, replaced and healthy |
| the free token count | 18:11:24 | `COUNTED: claude-opus-5-6 answers this key` |
| preflight again | 18:11:37 | exit 0 |
| pre-app | 18:11:45 | PRE-APP PASS: no job active, no run reserved, sending or unknown |
| app | 18:22:38 | exit 0; S1 18:12:06, S3 18:12:12, S4 18:12:16; the old pair's drain ended at its 600 s bound (below) |
| verify | 18:22:59 | exit 0 |
| post-check | 18:23:16 | exit 0, 0 unexpected differences |
| live check | 18:23:21 | 77 of 77 |

From the image's start (18:10:25Z) to verify's end: 12 min 34 s, 10 minutes of them the drain, with the new pair already
serving. The stay-off ran from 16:20Z to the finish message at 18:24:03Z: 2 h 4 min, 1 h 12 min more than release 5.0's.

## Each declared line against what was read

- **Database deltas:** none declared. Read once: before the act 427 rows equal
  exactly; the 40 coding rows are a member's finished coding and the one count that moved is the dictation loop's own tick.
  After it, 0 unexpected differences.
- **The static files:** `app.js` (e30ab05107cb to 6754fcd273ad), `styles.css` (f1352056d7d6 to 100ec5fa47e4), read in the served page; every other one unchanged.
- **The nine coding models**, in app's receipt, the web and the worker, each once, as release 5.0 left them:
  `CPT_STUDIO_MODEL_READER`, `CPT_STUDIO_MODEL_CHECKER`, `CPT_STUDIO_MODEL_QUOTE_CHECK`, `CPT_STUDIO_MODEL_SPECIALTY`, `CPT_STUDIO_MODEL_ANESTHESIA`, `CPT_STUDIO_MODEL_ANSWERED` are `claude-opus-5-6`;
  `CPT_STUDIO_CODER_MODEL`, `CPT_STUDIO_MODEL_ANSWER`, `CPT_STUDIO_MODEL_DATE` are `claude-fable-5-2`.
- **Declared unmoved:** the seven feature settings; 8 documents at once and the 25-dollar ceiling; the worker's 2,560 MB with no
  swap; billing off; Dictation's settings and modes; every workspace's switch row; the clinical counts; the database container; the
  client build, so no open page was told to reload; the ingress (quillmd-cpt the revision's stage for 9150) and the co-tenants.

## The documents coded before the install

4 documents in 6 rounds, 65 codes and diagnoses, each with at least one quote of its own, and no stored PDF report of any of them (read 17:34:29Z)

Their codes, statuses, answers and decisions did not move, and nothing was sent again. They have no box until a new coding round.

## The access report (S3 + 1 h)

The package's access report ran at 19:12:29Z, exit 0 (`lead/access-act-20261222T191229Z.txt`, sha256 `d74cfc0713b05e39`). It read both
access log files whole, with no line lacking a time. Its windows come from app's own receipt:

- **the hour before S1** (17:12:06Z to 18:12:06Z): cpt 20 requests, admin 14, 5xx 0 (context only, never judged);
- **the new web's first hour from S3** (18:12:12Z to 19:12:12Z): cpt 1,290 requests (2xx 1,265, 3xx 2, 4xx 23, 5xx 0) and
  admin 44 (2xx 18, 3xx 21, 4xx 5, 5xx 0); no 429 and no 503. The live check ran inside this hour and makes refused requests
  on purpose; the 4xx were counted, not read one by one. The 1,259 requests to /health/ (5xx 0) are set aside: 1,243 of them are the
  switch's own samples.

**The verdict: no 5xx from the new web in its first hour, and no /health/ 5xx after the availability record's end.** Nobody
uploaded or opened a document in that hour (0 document views), so it says nothing about a scan coded by this release.

## The cost

- **At install: nothing.** One free token count; no document, nothing generated.
- **After it:** a scan with a typed line at its edge has one more send in each round, the second reading, about 3 to 5 US cents for two
  or three pages and more for a longer one.
- **The paid check that carried the change:** $0.19, on 2026-12-22 (D1281, D1291): four made-up scans, ten quotes each, one send
  each on `claude-opus-5-6`. All 40 answers were right, and all 32 places lay on their quote's own lines.

## Deviations and findings

- **None from the declaration in force.** Its drain was longer than planned, inside the installer's own bound: an old nginx
  worker, left by another website's reload at 17:31:55Z and held by one long-lived connection, kept shutting down, so the drain ended
  at 600 s with no connection left to the old web (`bounded_out` true). The new pair served from 18:12:12Z throughout.
- **The declaration was taken twice.** Two documents were uploaded and coded at 17:02Z, 42 minutes after the stay-off began. The
  lead's comparison at 17:30:48Z read BASELINE DIFFERS, so a new reading (17:34:50Z) and a new declaration were made, and its
  checks ran again: about 32 minutes. One of the two is a scan, so four documents, not three, show other words now.
- **The database's swap limit was reset once more,** at 17:30:40Z, by the installer of another website on this host (a daemon-reload).
  It was restored at 17:34:16Z under its own ruled act, declared first
  (docs/foundation/mutations/20261222-cpt-studio-db-swap-restore.md, `c29c236d04b4`, 17:33:37Z), with no restart, and read 0 at
  every reading until the act's end.
- **The finish came later than told:** 18:24Z against about 17:45Z. The owner was told of the delay at 17:36:53Z.
- **One new nginx warning,** from that website's own file (`protocol options redefined for [::]:443`); nginx's test passes and CPT
  Studio's files are the installer's own.
- **The day moved forward, before the declaration.** The plan was a window on Wednesday morning, after all of the pull request's own
  runs. The owner asked for a fix to go in as soon as its checks allow, so #1600 merged on the two runs main requires and the act
  followed the same day. No check was dropped: the long run was read to success on both commits before the first phase (D1296).
- **Two stops of the lead's own tools, both before the declaration:** a folder the package's move needs had never been made, and two
  clean-up jobs were taken for a running package test. Both were put right and the step run again whole (D1296).

## Known limits

The declaration's Known limits and What is not claimed stand as written. The ones to remember first:

- the box is the second reading's own word: it can be off, missing or too large, and no code, status or report rests on it;
- handwriting, crowded tables, very small print and photographs were not tried, and no real doctor's document was;
- a code also cited on a typed page keeps that passage alone; a scan with words typed on it outside its edges keeps what it had;
- a page of photos captioned in a word each, or a chart whose title stands at its very foot, is taken for a scan with a stamp.

## The switch-back pair

Release 5.0's, `b3d1b21b71e4`, image `sha256:ff80826c4758`, kept and read by the post-check. The way back is
`act_r51.sh switch-back`: `switchback_read_r51.sh` first, then a decision file, then the pair on 9151 (RUNBOOK-r51.md, item 12),
with the same nine models. It shows the fax line again, without boxes; it lets a document whose coding reads have begun finish, and stops
the ones queued or still in the specialty check, each to go on only by a person's Resume. Rehearsed on the test copy, not run on live.

## What is left

- The owner's review of the second spine document, with its two open questions: answered now, its new round has the second reading.
- The bulk upload's date reads and the document search stay on Claude Fable 5.2 until a paid test shows them on Opus 5.6.
- Handwriting, crowded tables, very small print and photographs of pages: not tried with the second reading's places.
- Pillow's advisory CVE-2026-137940 stays set aside by its id until 13.1.0 can be pinned.
- The database's no-swap limit falls at every daemon-reload of the host and was put back by hand six times. It fell again after the act,
  about 18:33Z, with that website's next version, and so did the limit of the other three containers. The cause is known and the cure is
  pull request #1603, for the next release; until then the six-second repair before a reading.

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Under `/home/claude/cpt-studio-install-20261023/`:

- `app-20261222T181151964547Z-01-migrate.log` `3b2acf488803be14`
- `app-20261222T181151964547Z-02-nginx-t.log` `e0a9aeac18dc7250`
- `app-20261222T182233916150Z.json` `a904b66c07caaa6e`
- `converter-20261222T181113103493Z.json` `ef91ed466375f431`
- `image-20261222T181025534940Z-01-docker-build.log` `6055b7f9acb2f4ab`
- `image-20261222T181050660348Z.json` `0da2d12b3218154e`
- `preflight-20261222T181007522766Z-01-nginx-t.log` `fca7dad6af761413`
- `preflight-20261222T181013641241Z.json` `c6e713dc0d50ea01`
- `preflight-20261222T181126870673Z-01-nginx-t.log` `e7d6ef3c0e1d8250`
- `preflight-20261222T181132441144Z.json` `cf2b2d480753ed58`
- `verify-20261222T182254865795Z.json` `aa3192b26c725e4e`

Under `/home/claude/cpt-r51-act-20261222/release/act/`:

- `act-r51-preflight.log` `64eb23e45053bb95`
- `act-r51-image.log` `83c1974d1736bf1b`
- `act-r51-converter.log` `7e7882f38b1db076`
- `model-access-20261222T181120Z.txt` `68af3257bee93138`
- `act-r51-preflight-before-app.log` `9506869d91b516cb`
- `pre-app-r51-e39a44bbe97e.log` `67504d9a704f8864`
- `act-r51-app.log` `3798c0537f5b6ee0`
- `act-r51-verify.log` `a97ebe9f62d42798`
- `post-check-r51-20261222T182308Z.log` `8dae4907690a78be`
- `baseline-r51-before-preflight-20261222T181000Z.txt` `c1fc35dd8e53ede5`
- `baseline-r51-pre-app-20261222T181139Z.txt` `1b6150e44e926030`
- `baseline-r51-after-20261222T182309Z.txt` `a656416246242dae`
- `ci-revision-final-20261222T180807Z.txt` `9b96540f2282284a`
- `main-diff-r51-20261222T180805Z.console` `84e5c1b3342a1897`
- `live-check-20261222T182318Z/summary.json` `0b0431e0957e058d`

Under `/home/claude/cpt-r51-act-20261222/lead/`:

- `told/told-1.md` `bfed8ef379147780`
- `told/told-2.md` `e81ff85352e39346`
- `swap/swap-restore-20261222T173409Z.log` `ec68d9d7f24a9244`
- `swap/judged-20261222T174425Z.txt` `bd1bf446fc1fe65c`
- `swap/judged-answers.txt` `23764b5b0f1326a1`
- `access-act-20261222T191229Z.txt` `d74cfc0713b05e39`
- `ci/main-reading-20261222T173634Z.txt` `3d31446e07b95484`
- `ci/pr-reading-20261222T154034Z.txt` `4846bafb141ad75f`

## The told messages

- **15:30:13Z** (`told/told-1.md`): the scan fix goes in today; stay off from 16:20 UTC until told; the window 16:45 to 18:45 UTC; what it
  installs; what may wait for a review; the test and its limits; the three documents whose shown words change; the money; what a
  switch-back would do.
- **17:36:53Z** (a status message): later than told, about 18:35 UTC; the two uploads and the reset limit, both handled; no upload
  and no installer on the server until told.
- **18:24:03Z** (`told/told-2.md`): installed at 18:12 UTC, open again, reload open pages; what is new on scans; the two documents whose
  open questions can be answered now; the first hour's error log is read after 19:12 UTC; the clean-up waiting for the owner's word.

The owner sent no message between the first and the last.
