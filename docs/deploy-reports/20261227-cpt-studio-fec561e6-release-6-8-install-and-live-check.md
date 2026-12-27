# CPT Studio release 6.8 (4eea83461485 to fec561e6b300): small things left from releases 6.6 and 6.7, installed live on 2026-12-27

**Outcome.** Release 6.8 was installed on 2026-12-27 in its told window (04:00 to 06:00 UTC), under one declaration and through the
ruled-act door, each phase's receipt read before the next. A doctor notices next to nothing of it. It puts right small things that were found
while releases 6.6 and 6.7 were read. The sound of a discarded dictation leaves the disk whole also in the moment in which the worker
joins its pieces, and the row that stands in for one goes as soon as no send of it is out and no hold stands
(docs/foundation/rulings/2026-12-24-cpt-studio-dictation-by-agents.md, DA-22, with its addition of 2026-12-27). Of two rare roads on which a
page told a loss as the doctor's own pause, one is closed. And on the coding page Undo, Stop, Resume, Retry and "Don't code it" belong to the
document they were pressed on.

The blue/green switch went from 9151 to 9150 at 04:14:08Z (app's S3), with 1,245 samples of the site, every one 200. The release is code alone: no migration, no
declared row, no address, no setting, no audit event and nothing of the installer; no coding model, prompt or request, nothing that Dictation's
agents are told, no reference row, no image input and no provisioning moved, as declared. The client build stayed, so an open page went on. The post-check:
exit 0 on every part, 0 unexpected differences. The live check: 103 of 103. Billing stayed off. Dictation is on in all ten practices, as before.

The act proves which code live runs, that Dictation's library and its agents load there, and that the web and the worker alone are given the
file of the key of the stored files. For it nothing was discarded on live, no dictation made, no visit recorded, no addendum signed and no report
drawn: what stands for those is the tests and the rehearsal. Nor has a person made one yet: a read-only reading of the live database at 05:14:23Z, an hour after the switch, counts 245 documents, the newest of 2026-12-22
17:02Z, none since the switch; no job of coding made since; no dictation, no visit, no addendum, no signature, nothing discarded, no practice detail, no file key and no legal hold. All
four containers ran without a restart, each with swap.max 0 in its own cgroup.

## The revision, the declaration and the citations

- **The revision:** `fec561e6b3008a930caca934b24a58fda269cf81`, the merge commit of PR #1644 (2026-12-27, 03:21:46Z, of the head `900d73c53699`), its tree the one that the pull request's own runs checked out; on main at the revision, each on its first attempt: secrets-scan 52050014878, cpt-studio 52050014800 (ended 03:36:05Z: 6,018 Django tests, 31 skipped, and every other step)
  and CI 52050014788 (ended 03:46:55Z). The three runs of pull request #1644 on its last head had passed before it was merged, on the very tree that was merged. CI skips the tests that need a
  browser: they ran here, 128 tests in 48 pieces, all green the first time, 1,395 page tests and the walk's 183 steps, and Dictation's pages and a visit's twenty walks in the engines of
  Firefox and WebKit too, 20 of 20 in each; that run stood on the head before the last, from which one test of the live check's contract alone moved. The page-speed test, which CI does not
  run either, passed 18 of 18.
- **The declaration:** docs/foundation/mutations/20261227-cpt-studio-release-6-8-install.md, commit `049e5aa77f2d` (04:04:41Z), PR
  #1645, merged 04:10:47Z as `1f7724161a2c`: committed 7 min 7 s before the act's first phase, merged 1 min 1 s before it. The four checks main requires had passed on its head `049e5aa77f2d` (CI 52054403848, the last of them at 04:10:25Z). The merge commit's own runs passed too: secrets-scan 52055020134 at 04:11:32Z, and CI 52055020146 at 04:33:33Z, after the act: the merge moves papers alone, and `MAIN_DIFF` read 0 before the commit, before the merge and on the merge commit.
- **The package:** its own runner - tests: 19 of 19 exited 0; checks: 2453 of 2453 passed; summary sha256 6b80cf52f9c39657 -, its 513 breakages all caught, the rehearsal passed at the revision.
  The change was read by two reviewers told to refute it, one the server's part and one the two pages' part, and after each a second reader tried the points again and looked for
  more: fourteen points, all low, and two more, low, from the server's second reader. Five were repaired before the merge, one in half, one was a word of the lead's own claim; the others stand
  among the declaration's known limits, and two of them are repaired with the release that seals the stored files. The package was read by two reviewers told to refute it: nine points, two low
  and the rest of words, each looked up by the lead, none that stopped the act. After that reading one rule moved in the package, because a test of the live check's contract had to move with the
  sign-in it holds: the lead read that difference whole. Its scripts are release 6.7's, moved by a derivation that names each change. Its whole proof ran once: 19 of 19 programs, 2,453 of 2,453
  checks, 513 of 513 breakages caught by their own check. The one rehearsal at the revision passed, every load sample answered.

## The act, in order

| step | ended (UTC) | read |
|---|---|---|
| the reading against the Baseline | 04:11:46 | BASELINE PASS: 446 rows exactly, 40 coding rows as a finished coding moves them, 1 that may only grow, 1 that may only fall |
| preflight | 04:12:00 | exit 0 |
| image | 04:12:38 | exit 0, `sha256:ddbe630975c1` |
| converter | 04:12:56 | exit 0, replaced and healthy |
| the two free token counts | 04:13:00 | `COUNTED: claude-opus-5-6 answers this key`, `COUNTED: claude-haiku-5-5 answers this key` |
| preflight again | 04:13:18 | exit 0 |
| pre-app | 04:13:32 | PRE-APP PASS: no job active, no run reserved, sending or unknown, 0 dictations on live; no migration pending; the running pair holding the key of the stored files; the library and the four agents read in the image |
| app | 04:24:37 | exit 0; one migrate, S1 04:14:03, S2 04:14:06, S3 04:14:08, S4 04:14:13, S5 04:14:23, S6 04:24:25; the old pair's drain ran to its bound, 0 connections left |
| verify | 04:24:57 | exit 0 |
| post-check | 04:25:13 | exit 0, 0 unexpected differences |
| live check | 04:25:18 | 103 of 103 |

From the image's start (04:12:07Z) to verify's end: 12 min 50 s, 601 s of them the wait for the old web's
connections, with the new pair already serving.

## Each declared line against what was read

- **Database deltas:** no row declared, and none moved but the ones set aside.
  Read once before the act: 446 rows equal exactly, 40 coding rows as a member's finished
  coding moves them, and what may move by itself: r42_security_events dictation.sweep: 55816 -> 55836; r43_bulk_rate: 0 -> 0. After it, 0 unexpected differences.
- **The key of the stored files:** release 6.2's act made it, and this one gave it to the new pair. Read by the post-check:
  app's receipt says files_key true; the web and the worker each hold it read-only at /run/cpt-studio/files-kek.env with CPT_STUDIO_FILES_KEK_FILE naming it, the converter and the database neither; no practice has a file key (nothing is sealed yet)
- **Dictation's library and agents**, read in the image before the switch: 51 groups (49 specialties, the general documents, the schedules) with 510 kinds, as release 6.7's; `claude-haiku-5-5`
  hears the kind, `claude-opus-5-6` writes, checks and corrects. Dictations on live before the switch: 0.
- **The AI provider's live key:** one free token count each of claude-opus-5-6 and claude-haiku-5-5 with the installed key, both answered at 04:13:00Z
  (`model-access-20261227T041256Z.txt`).
- **The static files:** app.js and dictation.js move, each served by this tree's own hash; every other one is release 6.7's. The client
  build is customer-2026-12-30 on both sides, read by the live check.
- **The nine coding models**, in app's receipt, the web and the worker, each once, as release 6.7 left them:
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

windows (act, app's receipt app-20261227T042432222039Z.json: S1 2026-12-27T04:14:03Z, S3 2026-12-27T04:14:08Z, the availability record to 2026-12-27T04:24:25Z): the hour before 2026-12-27T03:14:03Z .. 2026-12-27T04:14:03Z; the new web's first hour, from S3 2026-12-27T04:14:08Z .. 2026-12-27T05:14:08Z
read whole: 2 file(s), cpt-studio-access.log, cpt-studio-access.log.1; the earliest line read 2026-12-26T00:00:02; lines without a time in the cpt_studio form (not counted): 0
== the hour before: 2026-12-27T03:14:03Z .. 2026-12-27T04:14:03Z
  cpt: 288 requests; 2xx 6, 3xx 6, 4xx 276, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET other: 272, p50 5 ms, p95 8 ms
    GET /login/: 5, p50 8 ms, p95 10 ms
    GET /: 4, p50 8 ms, p95 8 ms
    POST /login/: 3, p50 29 ms, p95 59 ms
    HEAD /: 2, p50 4 ms, p95 5 ms
    GET /health/: 1, p50 6 ms, p95 6 ms
    POST /: 1, p50 56 ms, p95 56 ms
  admin: 15 requests; 2xx 0, 3xx 15, 4xx 0, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /: 12, p50 6 ms, p95 15 ms
    HEAD /: 3, p50 4 ms, p95 5 ms
  other: no request
== the hour after: 2026-12-27T04:14:08Z .. 2026-12-27T05:14:08Z
  cpt: 1335 requests; 2xx 1275, 3xx 7, 4xx 53, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /health/: 1251, p50 4 ms, p95 6 ms
    GET other: 17, p50 8 ms, p95 27 ms
    HEAD /static/*: 14, p50 3 ms, p95 3 ms
    GET /login/: 4, p50 8 ms, p95 14 ms
    GET /api/bulk: 3, p50 40 ms, p95 121 ms
    GET /api/encounters: 3, p50 4 ms, p95 31 ms
    GET /api/session: 3, p50 9 ms, p95 33 ms
    GET /: 2, p50 11 ms, p95 44 ms
    GET /api/dictation-passkeys: 2, p50 3 ms, p95 12 ms
    GET /api/dictation-passkeys/options: 2, p50 3 ms, p95 13 ms
    GET /api/dictation-practice-details: 2, p50 3 ms, p95 26 ms
    GET /api/dictations: 2, p50 4 ms, p95 13 ms
    GET /api/dictations/{id}/sign-options: 2, p50 4 ms, p95 14 ms
    GET /api/dictations/{id}/words: 2, p50 4 ms, p95 15 ms
    GET /api/encounters/{id}/addenda: 2, p50 4 ms, p95 8 ms
    GET /dictation: 2, p50 9 ms, p95 11 ms
    GET /dictation/: 2, p50 6 ms, p95 51 ms
    GET /ops/: 2, p50 8 ms, p95 8 ms
    GET /signed/: 2, p50 4 ms, p95 49 ms
    GET /signed/{id}/docx: 2, p50 4 ms, p95 20 ms
    GET /signed/{id}/pdf: 2, p50 5 ms, p95 13 ms
    GET /signed/{id}/text: 2, p50 4 ms, p95 11 ms
    GET /static/*: 2, p50 5 ms, p95 6 ms
    POST /api/encounters/{id}/addenda: 2, p50 9 ms, p95 13 ms
    GET /api/billing: 1, p50 9 ms, p95 9 ms
    GET /api/billing/activity.csv: 1, p50 9 ms, p95 9 ms
    GET /ops/billing: 1, p50 8 ms, p95 8 ms
    POST /api/encounters/{id}/retry: 1, p50 6 ms, p95 6 ms
    POST /login/: 1, p50 209 ms, p95 209 ms
    POST /logout/: 1, p50 15 ms, p95 15 ms
  admin: 98 requests; 2xx 19, 3xx 24, 4xx 55, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET other: 50, p50 4 ms, p95 7 ms
    GET /: 16, p50 5 ms, p95 11 ms
    GET /health/: 9, p50 4 ms, p95 14 ms
    HEAD /: 6, p50 4 ms, p95 57 ms
    GET /login/: 4, p50 6 ms, p95 9 ms
    GET /static/*: 4, p50 4 ms, p95 5 ms
    HEAD /static/*: 4, p50 2 ms, p95 3 ms
    GET /api/session: 3, p50 11 ms, p95 11 ms
    GET /ops/people: 1, p50 3 ms, p95 3 ms
    GET /ops/people/{id}/passkeys: 1, p50 3 ms, p95 3 ms
  other: no request
== 5xx, every host, every request but /health/ (9.8 as the lead's ruling R3P-1, D-R2-55: a count, never a rate)
  the new web's first hour, from S3: 0
  the hour before S1 (context only, never judged): 0
  every request to /health/ set aside, never counted here: the hour after 1260 (5xx 0), the hour before 1 (5xx 0); the availability record to 2026-12-27T04:24:25Z
no 5xx from the new web in its first hour, from S3, to any request but /health/ (the hour before 0, context only); /health/ 5xx after the availability record's end: 0: none to judge

## The cost

- **At install: nothing.** Two free token counts; no document, no dictation, nothing generated.
- **After it:** a coding costs what it did, and so does a dictated note: 3 to 16 US cents of AI in release 6.0's test, about 9 on average,
  the speech aside. A note coded again with its addendum is one coding review more; the practice is not charged for it. A recorded visit is new money: 30 to 80
  US cents before coding for one of 20 minutes, reckoned from the vendors' prices and not measured, and never more than 12 US dollars. What
  was already sent when a doctor discards one is paid for; nothing more is sent for it.
- **What was tried with the real agents:** nothing for this release: no request of coding and none of Dictation moved.
  Release 6.0's test stands with its limits (DECISIONS D1305, D1307), and what was tried of an addendum, by the declaration's ADDENDA_TESTED:
  nothing: no test has sent an addendum to the real agents yet (nothing was sent to a paid service; no file that makes a request of an agent or of the speech
  service moves in this release (git, both revisions: dictation/agents, dictation/speech, dictation/notetypes, dictation/compose.py, dictation/jobs.py,
  dictation/worker.py and studio/fable are the same), and release 6.7's requests are release 6.6's to the byte (120 made-up dictations with their addenda, drawn
  from both releases' own trees and compared on 2026-12-26: 1,339 requests, 1,201,898 values, nothing differs); the correcting agent's one sentence and one line
  that release 6.6 brought were tried by hand with fresh agents on 2026-12-26 on 22 corrected dictation notes, none of them an addendum; the addenda themselves
  were tried by hand on 2026-12-25 with every other word these agents still get: twelve made-up ones and five planted documents, every fact right, ten of ten
  planted mistakes found).

## Deviations and findings

- **None from the declaration in force.** The package's own reading of live that is meant to come before the message to the owner came 25 minutes after it, because the package's whole proof was
  running and no script of the act runs beside it; the declaration says so in its window. The lead had read live by hand, with the same questions, seconds before the message went out.
- The drain ran to the installer's own bound of 600 s (`bounded_out` true), as in the act before. The new pair served from 04:14:08Z throughout.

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

Release 6.7's, `4eea83461485`, image `sha256:99529d2b757f`, kept and read by the post-check. The way back is
`act_r68.sh switch-back`: `switchback_read_r68.sh` first, then a decision file, then the pair on 9151 (RUNBOOK-r68.md, item 12), with
the same nine models and the key of the stored files. It is refused while a coding answer is unknown, once a practice has a key for its
files, and while the key's own file does not stand as it was made. Nothing of the database is undone, because nothing of it was changed: visits,
passkeys, addenda, the letterhead and a note coded again with its addendum are there what they are here, and a Discard is taken there at any
moment too. What comes back are the small faults that this release put right. The row that a Discard left here release 6.7 takes away by itself,
once its send has ended and no hold stands; only its date is stored otherwise. That was tried on one test database with both releases' own code.
Dictation Studio sends nothing until the next forward install; a note made by release 6.8 opens there; a step whose send is out is finished
first, while one still in line ends there with nothing sent, to be asked for again after that install. A document whose check was in line is
marked as not checked, and its doctor compares it themself before they sign it. It lets a document whose coding reads have begun finish, and
stops the ones queued or still in the specialty check, each to go on only by a person's Resume. Rehearsed on the test copy, not run on live.

## What is left

- The release that switches the sealing of stored files on, once the owner has said that their safe copy of the key is kept (cpt-studio/ops/INSTALL.md, "The key of the stored files").
- The items of cpt-studio/dictation/owed.py, that release among them, before Dictation takes a real patient, and those of its list for a visit before one is recorded with a real patient; and the two contracts only the owner can sign.
- A visit's first real sends: its talk written down by the speech service with the voices told apart, and its note by the live agents. Neither has been tried, and the test waits for the owner's word.
- Dictation and a visit tried on a real phone and a real tablet: a call or a lock in mid-sentence, and an iPhone's own questions for the microphone and the passkey (DA-20).
- Pillow's advisory CVE-2026-137940 stays set aside by its id until 13.1.0 can be pinned; the older QuillMD application takes pypdf 7.2.0 or later in a change of its own.
- **The procedure codes of 2027 come first, as release 6.9.** From 2027-01-01 a new year of codes is in force; the site's Medicare tables end on 2026-12-31, and the coding
  models, asked without tools and without cost, do not know the new codes. Until that release is live a document dated 2027 would be coded with the codes of 2026; the owner was told so at 05:03Z.
- **The release that seals the stored files** (now release 7.0) is built, joined with this release and read; the tests that its last join reaches passed. Its install package is being prepared, so that its install
  does not take a day once the word is said. It waits for the owner's checked copy of the key, and is merged and installed only then.
- **"Test it"**, the full test of Dictation with the live AI (59 made-up documents and five made-up visits, about $8), waits for the owner's word. The first answer of the speech service that tells
  voices apart is looked at before anything else is sent.
- After the host's next daemon-reload: memory.swap.max of all four containers, read once more.

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Under `/home/claude/cpt-studio-install-20261023/`:

- `app-20261227T041340541415Z-01-migrate.log` `3b2acf488803be14`
- `app-20261227T041340541415Z-02-nginx-t.log` `2d73b9dd5833b30d`
- `app-20261227T042432222039Z.json` `0bef6c57c83c7619`
- `converter-20261227T041253822771Z.json` `a7b3a2ea02bafcf5`
- `image-20261227T041208184258Z-01-docker-build.log` `f69777938a08a09d`
- `image-20261227T041236184392Z.json` `ddf0edef0f500af4`
- `preflight-20261227T041149399189Z-01-nginx-t.log` `a2a5c7fed71ae5e6`
- `preflight-20261227T041156559224Z.json` `257e32f61968cd23`
- `preflight-20261227T041307815108Z-01-nginx-t.log` `8a37905eae1ab3b8`
- `preflight-20261227T041314574685Z.json` `d75e02e502c5c666`
- `verify-20261227T042453320417Z.json` `ad4683668411e3ba`

Under `/home/claude/cpt-r68-act-20261227/release/act/`:

- `act-r68-preflight.log` `4540fb85e058f6a7`
- `act-r68-image.log` `0a6a6b442b0b4cd4`
- `act-r68-converter.log` `43433d26388c559c`
- `model-access-20261227T041256Z.txt` `5182ede7c24e94fa`
- `act-r68-preflight-pre-app-window.log` `499bae5ab1c716f8`
- `pre-app-r68-fec561e6b300.log` `6e63ee9210a068c4`
- `act-r68-app.log` `22560831349f5661`
- `act-r68-verify.log` `1f7abe8247973ff3`
- `post-check-r68-20261227T042500Z.log` `15923f325a5cef03`
- `baseline-r68-before-preflight-20261227T041143Z.txt` `ba1b8f0af2bbceef`
- `baseline-r68-pre-app-20261227T041318Z.txt` `4d238d0351f53875`
- `baseline-r68-after-20261227T042501Z.txt` `38f6261835e44865`
- `live-check-20261227T042513Z/summary.json` `4618fbd152bb016f`
- `ci-revision-final-20261227T041058Z.txt` `0fda394b926277dc`
- `main-diff-r68-20261227T041035Z.console` `19c8fbe073e65fed`

Under `/home/claude/cpt-r68-act-20261227/lead/`:

- `told/told-1.md` `e8a3b8f1cc106efa`
- `ci/main-reading-20261227T034809Z.txt` `bd82904ef2e48657`
- `ci/pr-reading-20261227T035825Z.txt` `c801ae0eef8e51f5`
- `proof/fec561e6b300/result.json` `2e4af82eea9e7a27`

## The told messages

- **03:32:53Z** (`told/told-1.md`): stay off, and run no other installer on the server, from 04:00 UTC until told; the window 04:00 to 06:00
  UTC, the install itself about 13 minutes, done probably about 04:35 UTC; what it installs; that coding, its codes, its cost and the AI models do not change; what was tested and
  what was not; no cost at install, billing off, two free checks of the live key; made-up patients only; what a switch-back would do; nothing needed from the owner for
  this install.
- **04:25:48Z** (`told/done.md`): installed, open again, other installers may run; the switch at 8:14 pm Pacific, the site online the whole
  time, a page left open goes on; that there is next to nothing new to see; no cost; made-up patients only, no real phone tried, no visit's note by the live AI yet; what waits for the owner:
  the copy of the key, "test it", and the agreements before real patients.

The owner sent no message between them.
