# Prospective declaration: CPT Studio release 3 (2008ffddc946 to 04cce3303c02), ICD-10-CM diagnoses and the auto-answer step, installed blue/green with the site kept online: migrations 0022 to 0028 (new tables, nullable columns, indexes), release 3's four settings, the three pinned ICD-10-CM releases imported, the web switched back from 9151 to 9150, nobody signed out

<!-- Drafted 2026-11-28 by release 3's package builder (a subagent of the release-3 lead's workflow) from FEATURES-SPEC
section 9 (/home/claude/cpt-r3-20261126/design/FEATURES-SPEC.md), the build plan's section 5.6 and its rulings D-X-35 to
D-X-82 as the lead accepted them, in package repair round 1 the lead's D-X-85 to D-X-92 and in repair round 2 his
D-X-93 to D-X-99 and decisions-10 to -12 (decisions-12's D-X-99, lane A's code, arriving during it), and in repair
round 3 his decisions-15 (D-X-105 to D-X-107) and decisions-16 (D-X-108, lane code, and D-X-109), with decisions-13
and -14 (D-X-100 to D-X-104, lane code at the integration head) and, arriving during it, decisions-17 to -19 (D-X-110
to D-X-115: the paid program's slots, instance and tools, and D-X-112's two recorded limits), and in repair round 4 his
decisions-20 (D-X-116 to D-X-119: `show` only with ICD-10's verdict PASS, every short end of S1, the final acceptance
file's name, one replay), and in repair round 5 his decisions-21 to -30 (D-X-120 to D-X-140: the paid program's three runs
and the settled state D-X-140 makes of them), and in repair round 6 his decisions-31 and -32 (D-X-141 to D-X-145:
the agent-off repair confirmed with its four recorded limits, the package's open questions answered, the rehearsal
on the integration PR's head bound to the merge commit by its tree, PAID_VERDICTS), and in repair round 7 his
decisions-33 (D-X-146 and D-X-147: package repair round 6's twelve questions answered, the rehearsal's findings ruled),
and in repair round 11 his decisions-34 (D-X-148 to D-X-162: the package review's round 3 decided)
(/home/claude/cpt-r3-20261126/lead/R3-LEAD-DECISIONS*.md; the set cited below runs to the last one recorded before the
commit, RULINGS_LAST_DX, read at the revision by revision_check_r3.py rulings), release 2's final package
(/home/claude/cpt-r2-20261125/release/: its declaration's structure, kept section by section) and the integration head
0cbc6dd2b3bf1fd81501cc695e911c7cf8318e96 (feat/cpt-r3-integration-20261128, still being repaired: references read there
are the drafting head's, never the revision's), re-read at its head 2dc1ee4390b685405ec20811a4fb653394fb0fd8 (repair
round 1): every reference below unchanged there (PACKAGE-NOTES.md R3-N21) but lane A's phase A2 - the answer step in the
code job, the purposes split, the automatic round and CODE_STALE_SECONDS 5,400 - which was in none of 0cbc6dd2b,
2dc1ee439 and 614ff9736 (PACKAGE-NOTES.md R3-G7; merged at the integration head dc3537a21, read there in repair round
1): every sentence below about the answer step in the code job, the automatic round or jobs.PURPOSES holding the
answer runs is R3-11's and D-F-14's requirement, read at the revision by `revision_check_r3.py a2` (A2_READ, a stop
when it fails), never read at the drafting head. Every value known only later is a placeholder: an upper-case name in
double braces, each listed in PLACEHOLDERS.md with who fills it and from what read; act_r3.sh refuses this file while one
is left. Values read at 0cbc6dd2b are given in comments as references only. "Release 2's review round N" and "the lead's
ruling Qn, R2Pn, R3Pn, R4Pn" are release 2's package review and its lead's rulings (D-R2-53, D-R2-55, D-R2-57), whose
rules this package keeps. Repair round 2 read the integration head 6c3230130 (the every-category change merged,
D-X-92): ops/install.py's constants on, show, high, all; phase_icd10cm's calls, which the rehearsal's icd10cm step now
rehearses; studio/jobs.py's _queue_automatic_round, which revision_check_r3.py a2 now reads. Repair round 3 read it at
d14b555a0 (lane INT's repair round 1, D-X-101 to D-X-104): CLOSE_STAGES failing a switch-back's resumable rounds coded
with an ICD-10 mode, for release 2's Retry (573e04c46, D-X-102); studio.decisions.replace_unjudged before a switch
forward's first coder request (38e5b160d, D-X-103); the X7 note's words (d14b555a0); the structural pair S1 bookable in
the paid ledger (ecf229180, D-X-104); and at f3d996123, which records D-X-105 to D-X-109 and decisions-15 and -16 (documents
only); and at 73736b097, the integration branch's final code (D-X-112): D-X-108's close - D-X-102 whatever the next
image answers, a failed round decided in the coding loop with the ICD-10 note and named in icd10_failed_ids (79a1d23c1,
60b551ea8) - the approved report's found answers (e6554fc6a) and answers.found_unjudged (73736b097); and in repair round 5 at
52c333e42 (run 3's acceptance file made final, D-X-135): D-X-134's glue in combine() (eae4d22ce, its repair de4ccc79d
and c8dab54ca, run 3's paid revision), the constants still on, show, high, all and the rulings recorded to D-X-135 and
decisions-27; and, as the round ran, at 2ba08eb7e: D-X-136 to D-X-140 and decisions-28 to -30 recorded (6074e5e97,
documents only) and AUTO_ANSWER's reviewed change to off landed (D-X-140 (3): 612af0e65, the constant and its installer
tests; 3bbfd6a05 and 2ba08eb7e, the "installs off" comments and the tests that called show the install), the
constants on, off, high, all. In repair round 6 the integration PR's head, 90c4a1b2a (PR 1542: main merged in at
6c37c8d27; D-X-141 to D-X-143 and decisions-31 recorded there, documents only), was read by git show alone: the
constants still on, off, high, all (ops/install.py byte-identical to 2ba08eb7e's), run 3's acceptance file the
judge's (sha256 b0ac5f5f8d9562d2...), deploy/'s two stages release 2's; the rehearsal runs on that head, bound to the
merge commit by its tree (D-X-144), and every sentence pinned to the head is re-pointed to the merge commit at this
declaration's commit (D-X-143 (7)). -->

HIPAA impact (2026-11-30): synthetic-only unchanged; with the search on, up to 2 more paid sends and 2 more token counts of the same document per round with questions, to the same vendor; D429 flags that some live uploads were made from real charts and may still hold identifiers, and no Anthropic BAA is signed; so the search stays off on the live site: its paid gates did not pass, and it waits for a reviewed change and an app phase under its own declaration (D-F-45); ICD-10 adds no send.

<!-- FEATURES-SPEC 9.3: the line, dated, never "none" (register O06's convention; no script parses it). The ePHI security
evaluation (register A28) is its own section below, before the stop conditions. -->

Authority: the owner's directions recorded verbatim in DECISIONS.md (D429, D430, D435, D436, D422, D425, D455 to D459, D463), his
own exception to D358 for the official-list check (D435), and the session's records around them, with this programme's
interpretation, in docs/foundation/rulings/2026-10-23-cpt-studio-gi.md (their sections) and RULINGS.md rows; the build
specification is /home/claude/cpt-r3-20261126/design/FEATURES-SPEC.md (outside the repository; its section 9 is this
install, its section 11 the session's decisions D-F-1 to D-F-55), the build plan's rulings D-X-35 to D-X-80 and the
lead's D-X-81 to D-X-163 (his decisions-2 to -34, /home/claude/cpt-r3-20261126/lead/;
at package repair round 1 the last were D-X-92 and decisions-9, at repair round 3 D-X-115 and decisions-19, at repair
round 4 D-X-119 and decisions-20, at repair round 5 D-X-140 and decisions-30, at repair round 6 D-X-145 and
decisions-32, at repair round 7 D-X-147 and decisions-33, at repair round 11 D-X-162 and decisions-34), every one
recorded in the tracked rulings by
04256dab6 D-F-1 to D-F-55 and D-X-35 to D-X-80 (lane F's, D-X-38); a172ede0e D-X-81 and decisions-2 to -5; 254275c15 D-X-82 to D-X-89 and decisions-6 to -8; d8d2e0086 D-X-90 to D-X-100 and decisions-9 to -13; 7d22d9b9b D-X-101 to D-X-104 and decisions-14; f3d996123 D-X-105 to D-X-109 and decisions-15 and -16; 312206f16 D-X-110 to D-X-115 and decisions-17 to -19 (with run 1's acceptance file, so not docs only); 2881f03a0 D-X-116 to D-X-121 and decisions-20 to -22; 5022a8b8d D-X-122 to D-X-126 and decisions-23; a6762df71 D-X-127 to D-X-129 and decisions-24; d860c7778 D-X-130 and D-X-131 and decisions-25 (with run 2's acceptance file, so not docs only); bbe77dec3 D-X-132 to D-X-135 and decisions-26 and -27; 6074e5e97 D-X-136 to D-X-140 and decisions-28 to -30; 90c4a1b2a D-X-141 to D-X-143 and decisions-31; and the declaration branch's two documents-only commits, each holding the merge commit, each changing docs/foundation/RULINGS.md and docs/foundation/rulings/2026-10-23-cpt-studio-gi.md alone: 8ea2529d494126fff2887e2b43513abd1b9af65d D-X-144 to D-X-147 and decisions-32 and -33 (2026-11-29T23:25:42+00:00; the lead's D-X-146 (8)) and 3d653975f2c6dbceec8f2c53d26b5db33803214d D-X-148 to D-X-163 and decisions-34 (2026-11-30T16:57:24+00:00; the lead's D-X-162 (8)) (`revision_check_r3.py rulings` at the revision, or at the docs-only commit holding it, every D-X ruling
its cpt-studio cites and every one a
decisions file holds recorded: `python3 -I -B /home/claude/cpt-r3-20261126/release/revision_check_r3.py rulings /opt/meddoc-pro/.worktrees/cpt-r3-decl-20261130 04cce3303c025dc825cf7d06dbf56389241164dd /home/claude/cpt-r3-20261126/lead 3d653975f2c6dbceec8f2c53d26b5db33803214d` - the long form: the archive read at the declaration branch's documents-only commit 3d653975f2c6dbceec8f2c53d26b5db33803214d, which holds the revision, and cpt-studio at the revision 04cce3303c025dc825cf7d06dbf56389241164dd (the lead's read, /home/claude/cpt-r3-20261126/repair4/rulings-read.out, and again at 2026-11-30T17:19:47Z, the same lines, exit 0): "the archive read at 3d653975f2c6dbceec8f2c53d26b5db33803214d (it holds the revision 04cce3303c02; 2 document(s) changed since); cpt-studio read at the revision"; "the archive at 3d653975f2c6 records 131 D-X rulings, the last D-X-163; cpt-studio at 04cce3303c02 cites 70; the lead's 34 decisions files hold 91, the last file decisions-34"; "yes every D-X ruling cpt-studio cites is recorded: none missing"; "yes every D-X ruling a lead's decisions file holds is recorded: none missing"; "yes every lead's decisions file is named in the archive: none missing"; "for the declaration: RULINGS_LAST_DX 163, RULINGS_LAST_DECISIONS 34"; its last line RULINGS RECORDED):

- D429 and D430: the owner's input and decision - the agent he first called the auditor (D429: an agent that "ahs pwoer
  to search even in pdf or on internet to find a anwser for question" - its internet half not built, D-F-17) and then the
  "auto anwser agent" (D430), and the ICD-10-CM
  code lists; D429 also records that a doctor "uplaod multiple files pdf of his clients i chenged the to syntetchi": the
  flag this declaration's HIPAA line names. Verbatim, as recorded: D429 (2026-11-26 ~03:50Z; its message queued 03:17:56Z, as D436 corrects the time), verbatim: "2 task actully one lemme telling you one fo the doctors check my website and he said its accuracy 100 uplaod multiple files pdf of his clients i chenged the to syntetchi he alrtead had cpt billed numbers and bingo my web site briung as same as the bill one so he told me its 100 accuracy and eprfect in one of the uploads file name is 28431_QA_Filled asked 2 question one for date which i  intentially put the wrong date for testing and for first question asking doctor liek it because it ask a perfect good question he said it mostly like because we dont have ICD-10 because it related to ICD-10 and also he gave me a tip like doctors never ever liek to login and doing thier own pdf uplaod and check so we have to put an auditor agent to which ahs pwoer to search even in pdf or on internet to find a anwser for question which is possibly agent can find even with out the doctor for specefic question which needs dotor  we still have that ioption to ask a right one do you agree with me? i want you to report me what do you sugesst and what do you think before start any new task also they like to connect to their command helath which when doctor finish dictation on that site it goes autoamticlly into his login credential in our website and all the process should gone autoamticcly the doctors liek eveyrhing beinmg automatic so before anythign run any tas run i need you to give me a report"; D430 (2026-11-26 ~04:30Z; 03:37:54Z, as D436 corrects it), verbatim: "So we reuse the ICD 10 and added a auto anwser agent right?".
- D358, the binding condition (no fix may read the note's meaning, add a word list, a code-family rule, a vocabulary
  check or any logic that holds, drops, downgrades, upgrades or rewrites a code Fable returned), and the owner's own
  exception to it for the official-list check (D435, his answer 4: "Yes, check
  and show (Recommended)": the check is shown to the doctor and given to the second check, never changing a code by
  itself, D-F-4; at this install shown to the doctor only: ICD10 `on`, never `checker`, D-F-4 and the lead's D-X-87,
  told in FEATURES_NOTICE: package review of 2026-11-30, round 3, owner-8).
- D435 and D436, his answers: the paid program's ceiling D436 replaced the same morning, verbatim: "as long as we care
  the question ehich ai can handled is enough i mesnt like $100 way to much big for testing for this side like $15 or $20
  is enough as long as it succefully audit it and handle it"; AI-made answer keys; owners and reviewers answer the
  coder's questions; the official-list check shown. Verbatim, as recorded: D435 (2026-11-26 ~07:55Z; his answers arrived 06:13:10Z, as D436 corrects it), his four choices verbatim as selected (AskUserQuestion): 1. Test budget: "Up to $100 (Recommended)"; 2. Answer key: "No, AI-made answers"; 3. Who answers: "Keep today's rule (Recommended)"; 4. ICD-10 check: "Yes, check and show (Recommended)" (the first replaced the same morning by D436, verbatim above in the declaration).
- D422 ("Stop asking my Yes just do what ever we need it to have to do", 2026-11-25T17:30:15Z), given for release 1's
  install (its record: "The session stops asking yes/no questions for this install"; RULINGS.md, OWNER-DECISION) and not
  read as permission to delete data, to spend or agree anything, or to make or hand out a key: those stay his (the four
  classes). Applying "no further yes is asked" to release 3's class-b items, told and not asked, is the session's
  reading (D427, D428, D-F-29, BUILD-PLAN section 7: the session's records, not the owner's words; the lead's D-X-86); no
  word of his since D422 extends it to money. The standard for the class-b items is the recorded one, D428 (C10: told
  once, not asked). Money is D436's: no pair or send starts that the ceiling check says could pass his $20 without his
  yes, and one runaway send inside a round can pass it by up to about $3.9 (D-X-77 (5)), not told to the owner with
  the first pair's report, though D-X-86 has it told there, and told at the install, in the install message's one line
  (the lead's D-X-157; What is not claimed). Past $20 his yes is D463 (2026-11-29 02:56:07Z, class d, as decisions-22 quotes it): "if you
  need increase the test udget dont hesiste but as soon as you get the pass stop testing extra" - read by the lead as a
  working ceiling of $40: a send needed for the pass starts past $20 only when the measured total plus its upper is at
  or under $40, written down before the send and told, and no send is made for confidence once the gates pass (the
  lead's D-X-121); the judge's committed $20 is unchanged, its ceiling line read with D463 beside it, and this
  declaration cites D463 for every spend above $20 (D-X-121 (4)).
- D425 ("there is no serious data base to move you can delete it if you wnat all that data was test and syntetic"): live's
  database and files stay where they are; this act deletes no copy and moves nothing.
- D455 (2026-11-27 ~23:39Z, verbatim): "also agent audit and icd-10 is really important for me i wanna have it asap make
  sure you put this on high proiroty as well"; D456: "accelerate the job if you need to run muktiple jobs and task for
  speed the run it".
- D457 (2026-11-28, ~09:38Z), read by the lead as no further measurement or refutation rounds beyond the mandatory ones
  (decisions-7: "No further fresh rounds (D451, D457)"); D458 (2026-11-28T16:52:54.735Z, verbatim): "Do what ever you
  need to do and dotn ask me question but make sure you not using a lot" - read by the lead, by delegation and recorded
  as his reading, as the answer to whether release 3 installs with the features on (D-X-90) and as a limit on usage
  (D-X-91), and, as for release 2, as no question to him at this install: release 3's class-c question is not asked
  and everything told is told with no question (the lead's decisions-11, items 2, 3 and 9 (d); D457, verbatim in part:
  "ill try it on live and let you know ... i gotta test whole the thigns audit agents speed dictation everything"); D459 (2026-11-28T16:59:20.481Z, class a, as decisions-9 quotes it): "ICD-10 and audit agent is gotta be
  work for every medical categor ywe add in our app ... put for everyone not for only GI" - both features in every
  workspace category, present and future (D-X-92).

The owner's classes this act touches. (a) No product decision without precedent: ICD-10-CM and the auto-answer step are
his D429, D430 and D435 decisions, built as the specification whose four questions he answered (D435; section 12) and
installed as the told notice below says (FEATURES_NOTICE: D-X-87; D-X-140, settling D-X-90 and D-X-92); release 3 has no internet search and no
coding-rules library, though D429 asked for a search "even in pdf or on internet" (D-F-17: told, below). (b) An
accepted-capability change, told once before the act, not asked (D428, C10; D-F-29; below): with ICD-10 on, every coding
round reaches the doctor later (the throughput change, class d); where the search is on, a document with questions
reaches the doctor later still; release 3 is not bench-measured (D-X-75); no Excel download in this release. (c)
One acceptance only his eyes can give: not asked at this install, as release 2's was not (D458: no question goes to
him; D457: he tests on live himself (ICD-10; the audit agent is installed off); the lead's decisions-11, item 9 (d)) - "not asked: D458" is
recorded in STATE.md and the act's report, and the opens reading is not run (below). (d) Money: the paid program's measured cost against his $20 (D436) and, past it, D463's working ceiling of $40 (the
lead's D-X-121), told with the running total in six rows after the pairs they report (D462, D464, D470, D471, D473,
D474; in runs 2 and 3 several pairs to a row) and again
before the act; the measured cost per document and the throughput change (class d, below, told under D-F-29 with no question:
D458, the lead's decisions-11, item 3; the declaration cites D436 for the spend, never D422: D-X-86); no key is made or handed out, nothing is deleted
but what the scheduled maintenance removes on its own schedule; D425's kept set is untouched.

It stands on the standing directions this install keeps:
- D358 as amended by D433, D434 and D435, and restated by the owner's D461 (2026-11-29T00:18:08.969Z, verbatim: "agent
  audit is fable right? like CPT dotn forget to dont build me engin old money system everything gotta be handle by
  fable"; recorded as: no rule reads the note, and a class finding is fixed through Fable's own request - its
  instructions or its inputs - never through a rule): Fable's instructions changed where the owner approved them
  (ICD-10-CM's reader and checker instructions, R3-6; the official facts to the checker, R3-8; the finder and answer
  checker, R3-10) and, by D358's own route for a fix ("change the prompt" rather than a rule, in the lead's words:
  D-X-146 (5)) and D461, where the lead ruled a class repair (D-X-122, the first-listed rule; D-X-123, which widened
  D435's official-list facts from the second check to both reads: the release in force's added codes, each with its
  official title; D-X-124, the claim's pointer limit; D-X-127, the first-listed rule by principle) - every way release
  3 changes Fable's instructions named here (the lead's D-X-143 (2)). None is a code-side rule: none reads the note,
  holds or changes a code; each is an instruction to Fable, never an engine (D461). This is not a class (a) question:
  D358 and D461 are the precedent (the lead's D-X-146 (5)) -
  and with both features off, and in every workspace outside the scope, the coder is sent release 2's requests byte for
  byte (F1: R2-3's 11 cases, 22 and 22, the clean-Word pin and the instructions fixture, D-X-41: green on the merge commit 04cce3303c02, its tree the integration PR's head 90c4a1b2a's - the free table's F1 row (2026-11-29 22:45 to 23:08Z, /home/claude/cpt-r3-20261126/stands/PAID-TO-REVISION.md): tests.test_request_identity 26 OK (every pinned id: release 2's request and wire pins, R2-3's 22 and 22 values among them, the in-scope flags-off pins, the out-of-scope workspaces), tests.test_r3_every_category 4 OK, tests.test_features 30 OK, and the replay's flags-off arms 6 of 6 EQUAL - and in the final suite on the merge commit (SUITE_RESULT's run 4: django 2334 OK, tests.test_request_identity, the clean-Word pin's tests.test_r2_word and the instructions fixture's tests.test_question_ids among its modules)).
- The 2026-10-23 directive (a protected synthetic demonstration; app.quillmd.com and unrelated services preserved):
  QuillMD's vhost is not written; quillmd-cpt is replaced in place once, by app's S3, with one graceful, host-global
  reload, by this revision's own stage for 9150 - deploy/ is byte-identical to release 2's (the template at a680d837b
  and at the revision: `git diff --quiet 2008ffddc946be142e8b856b4003e4c4959b1dd7 04cce3303c025dc825cf7d06dbf56389241164dd -- cpt-studio/deploy` exits 0 (and from a680d837b0d1e9895683cb1eb27b3dc59a1af03e, exit 0), and the two stage digests equal release 2's: PACKAGE-NOTES.md R3-N9's command gives 3532f50c8f7420c4 (9150) and 57e1bec0fd2260da (9151) at 2008ffddc946, at a680d837b and at the revision (read 2026-11-30 by git show in /opt/meddoc-pro/.worktrees/cpt-r3-speed-20261129)), so the stage differs from release 2's live one in its upstream port alone.
- D396's coupling invariant: every HTTPS stage of this revision names admin.quillmd.com on 443, so the quillmd vhost stays
  its pinned after state.

Revision to install: `04cce3303c025dc825cf7d06dbf56389241164dd`, the merge commit of release 3's integration PR #1542
(feat/cpt-r3-integration-20261128 into main, through scripts/merge-pr.sh, after the paid program and its final replay:
D-X-39 step 4; after a reviewed change item 1 landed, the merge comes first and its one replay is paid_stands' through
the merge commit: the lead's D-X-119). Release 2's installed revision, the pair this act replaces: `2008ffddc946be142e8b856b4003e4c4959b1dd7`.

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r3-act-20261130), every phase through
/home/claude/cpt-r3-20261126/release/act_r3.sh, which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh
--declaration docs/foundation/mutations/20261130-cpt-studio-release-3-install.md -- python3 -B
cpt-studio/ops/install.py --phase <phase> --revision 04cce3303c025dc825cf7d06dbf56389241164dd --receipts /home/claude/cpt-studio-install-20261023
<the phase's fixed arguments>`, with the door's ceiling RULED_ACT_MAX_SECS=9000 (app's 2 x 3,600 s worker stops and its
margin, as release 2's), fixed in act_r3.sh, which refuses any other value before the door is called (package review
of 2026-11-30, scripts-1); the door's other watchdog settings (RULED_ACT_POLL, RULED_ACT_IDLE_SECS,
RULED_ACT_SENTINEL, RULED_ACT_REAP_SECS) stay at the door's own defaults: act_r3.sh refuses any RULED_ACT_* variable
but the ceiling in its environment, likewise before the door is called (package review of 2026-11-30, round 2,
scripts-0).

The package as run (sha256, first 16; act_r3.sh compares the first eight at every phase and post_check_r3.sh its own
three and baseline_r3.sh, which it runs for the after-reading (package review of 2026-11-30, scripts-2), a difference a
stop: release 2's review round 2 truth-8): act_r3.sh 042895a421a3ee81, pre_app_r3.sh
946048663e6db1ec, post_check_r3.sh 45797e795468f6e4, baseline_r3.sh a95c983e48a9a210,
baseline_compare_r3.py 36aaf9d44f7b9df0, baseline_diff_r3.sh 7e054d34099060d4, live_check_r3.py
7d533d26841d3c7b, access_report_r3.sh 6cdf7921b050ea03, and the four reads made before this commit, revision_check_r3.py 9961f3f7ea15d9db,
walk_check_r3.sh a8ff7f11522df248, paid_stands_r3.sh f9edc9bfdc2dd21a and held_check_r3.sh
a661460a23bff12f; release 2's baseline_r2.sh dcf5401032366595, release 1's baseline_r1.sh d5b0f7a51d3a615a,
release 2 of the admin move's baseline_i.sh fb6ae0e5f0d96fa5 and install-judge/live_baseline_j.sh 791ef3b531021b6c,
unchanged, each run by baseline_r3.sh only at its full sha256 (so every script of the package the act runs is bound but
two: receipt.py, which only prints a receipt for the validation below, and the runbook's optional phase.sh, which sets
REV, DECL and ACT - each checked again by act_r3.sh - and runs act_r3.sh, then receipt.py).

Feature settings at install: `CPT_STUDIO_ICD10=on CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all`.
D-F-45 confirmation: not needed: AUTO_ANSWER off, its paid gates did not pass (decisions-11, item 9 (a)); D458's confirmation by delegation (D-X-90) stands
<!-- FEATURES-SPEC 9.3 "settings": the revision's own ops/install.py constants (feature_settings_env). The route is
decided (the lead's D-X-87, D-X-90 and D-X-92), and settled on the paid program's records by his D-X-140: ICD10 `on`
(never `checker` before I9's report, D-F-4) where the judge's lines show it standing as below (D-X-140 (2)), AUTO_ANSWER
`off` - its coverage cannot pass (D-X-131, D-X-137: the gate documents asked no A1, A2, N1 or N3, and no reserve was
left) - by the reviewed change of that constant on the integration branch before the merge (D-X-106 (4)), with the
installer tests and the "installs off" comments (612af0e65, 3bbfd6a05 and 2ba08eb7e), its one replay paid_stands' through the merge commit (D-X-119;
D-X-140 (3)), never `auto` at this install (D-F-43), ANSWER_EFFORT `high`, kept and inert with the agent off
(D-X-140 (3)), FEATURE_SPECIALTIES `all` - every workspace category, present and future (D459) - S1 having passed whole
(D-X-140 (4)); `show` and `all` came by a reviewed change of the constants landed before the paid-stands revision; were
D-X-90 reversed, both `off` and FEATURES_NOTICE's other route (PLACEHOLDERS.md). ICD-10's evidence holds with the agent
off: found_accepted was 0 in every gate document, so no found answer reached a judged round, and the doctor's answers
rounds the gates judged are the path the agent's absence leaves (D-X-140 (3)). Each feature is on only with the judge's own verdict
PASS (the lead's D-X-105; decisions-11, item 9 (a)), the judge's lines read through the two readings the program's
rulings make, each named beside them in PAID_VERDICTS (D-X-140 (1)): ICD10 `on` only where they show exactly this - the
ICD-10 verdict PASS, or FAIL whose only cause is D-X-138's excluded row, every other ICD-10 gate PASS (it reads PASS, the
row reported apart); the format pair PASS, or FAIL whose only reason is A5 not shown (it blocks only the auto-answer's A4
and A5, never ICD-10: D-X-120 (1)); invalid documents 0; within the ceiling (D-X-140 (2)) -, AUTO_ANSWER `show` only
with its auto-answer verdict PASS (which holds A1 to A8 - the format pair's A4 and A5 among them, D-X-120 (1) -, every
decision-point kind asked - 8.4 step 7 -, the unmapped rows, the pairs, the slots and INVALID) and also with the judge's
ICD-10 verdict PASS (the lead's D-X-116: the auto-answer gates were measured with ICD-10 on, so ICD-10's verdict not PASS
turns both features off), read through D-X-138 as ICD10's is, and either never with the format pair INVALID (D-X-120
(1); D-X-77 (2)'s exit code, 0 only with all three PASS within the ceiling, recorded verbatim, never read alone);
any other verdict - FAIL (a needed pair not sent reads FAIL), INVALID or INSUFFICIENT - is a failed gate: that feature is
`off` by the reviewed change of its constant, landed on the integration branch before runbook item 1's merge (D-X-106
(4)) and taken straight to the merge, its one replay paid_stands' through the merge commit (the lead's D-X-119), and a
declaration naming it on is not committed (the stop below). The line above it, of its own, is D-F-45's
confirmation, the one line in this file that starts with its words: act_r3.sh refuses app (exit 9) when the revision's
AUTO_ANSWER is not off unless it reads exactly one such line naming the owner's confirmation or the BAA's signing with
its time - a real time, not in the future and not later than this declaration's last commit (package repair round
2) - and refuses auto (the lead's D-X-88 (2)); post_check_r3.sh holds the same. act_r3.sh refuses app unless the
four read from the act checkout's ops/install.py are exactly the settings line's, each bound once in the module, and
post_check_r3.sh reads the same four from app's receipt and from the running web's and worker's environment, those keys
alone. At 0cbc6dd2b, 2dc1ee439, 614ff9736 and dc3537a21 the constants read off, off, high, gastroenterology; at
6c3230130 (the every-category change merged, 9e8c2c15e) on, show, high, all, and so still at 52c333e42; at 612af0e65,
AUTO_ANSWER's reviewed change (D-X-140 (3)), and at 2ba08eb7e on, off, high, all. -->

The stages, the revision's HTTPS template rendered as install.render does it for each web port: STAGE_9150
`3532f50c8f7420c415962195be7635748d97d4b9c423df5d8190ba7fe12e578d` and STAGE_9151 `57e1bec0fd2260daf14230cb44d42fb5e35e58cad1fae141d842c5ff45ef0f19` (PACKAGE-NOTES.md R3-N9's command; app's S3 writes STAGE_9150: release
2's web serves 9151, and the port flips back, D-X-78 (h)).
<!-- positive control, 2026-11-28 (TESTS.md): the template at a680d837b, 0cbc6dd2b and 2dc1ee439 renders to the same two
digests, 3532f50c8f7420c4 (9150) and 57e1bec0fd2260da (9151), the values release 2's declaration draft records;
release 2's live stage is the 9151 one of its own revision's template, byte-identical since a680d837b -->

**The deploy range against held declarations** (docs/DEPLOYMENT_RUNBOOK.md 2.5;
/home/claude/cpt-r3-20261126/release/held_check_r3.sh 2008ffddc946be142e8b856b4003e4c4959b1dd7 04cce3303c025dc825cf7d06dbf56389241164dd, read in a worktree
holding both): read by the lead on 2026-11-30 with held_check_r3.sh a661460a23bff12f, as The package as run names it (its output /home/claude/cpt-r3-20261126/repair4/held-check.out, written 16:49Z, sha256 first 16 33c93e154a4f2abe): the range 2008ffddc946be142e8b856b4003e4c4959b1dd7..04cce3303c025dc825cf7d06dbf56389241164dd, its first-parent merges #1542, #1541, #1540, #1539 and #1538; 141 runtime files (91 under cpt-studio/, 49 under front/, 1 under scripts/); its positive control, deploy-prod.sh named by 71 files; 39 documents naming a runtime file of the range, 12 reports (printed for reading, never counted; one of them, docs/deploy-reports/20261129-quillmd-front-page-747e0b86-live.md, reads 0 of 1 named revisions an ancestor of the running revision) and 27 declarations, 26 of them naming only ancestors of the running revision; possibly held: 1 - `READ IT docs/foundation/mutations/20261129-quillmd-front-page.md: it names no full revision, so ancestry cannot judge it` - judged: not held - written before its merge, so it names no full revision; its act ran from 747e0b86 at 2026-11-29T10:23:25Z (#1541's report); of the range's runtime files it names front/quillmd/deploy/ and cpt-studio/ops/install.py, for the quillmd vhost's pins and nginx -t's per-phase warning baseline, both unchanged between release 2's revision and the merge commit; its D468 item applies - the front page presents the audit agent as available and AUTO_ANSWER installs off, so the lead tells the owner the page can be corrected (D468's record: "The lead tells him if release 3 installs without either feature, so the page can be corrected"; told in item 5's one message, at 2026-11-30T16:51:50.733Z, its line ruled by the lead's D-X-159, the correction offered as a small front-page update after the install). A held declaration whose runtime files are in the range blocks this act until it is
judged jointly or deferred by name here (DEPLOYMENT_RUNBOOK 2.5: overtaken, not overridden).

**The paid revision stands** (D-X-39 step 5; /home/claude/cpt-r3-20261126/release/paid_stands_r3.sh, its PAID the
revision the paid program's test instance ran in its judged run, run 3's - c8dab54ca, written into the script in
package repair round 5 (the lead's D-X-135: the judge holds every judged export to its acceptance file's one instance
and revision; runs 1 and 2, on 73736b097 and 0cfce0004, are history) -, c8dab54ca68c4717261792154367e17923b22429): `bash /home/claude/cpt-r3-20261126/release/paid_stands_r3.sh /opt/meddoc-pro/.worktrees/cpt-r3-speed-20261129 04cce3303c025dc825cf7d06dbf56389241164dd` at 2026-11-29T22:26:09Z (the script's sha256 `c96bf91e1dcb4370...`; its PAID `c8dab54ca68c4717261792154367e17923b22429`, read first against run 3's record: the revision label of run 3's test image, INSTANCE-RUN3.md; the worktree made from the integration worktree at the merge commit, HEAD the merge commit, status clean): 94 files changed since c8dab54ca68c, 84 of them not documents - 15 under cpt-studio (cptstudio/settings.py, ops/eval/acceptance-r3-final-3.json, ops/install.py, ops/test_install_release3.py, studio/customer.py, studio/exports.py, studio/management/commands/provision.py, studio/physician_report.py, studio/templates/studio/ops_answer_holds.html, tests/test_answer_holds.py, tests/test_customer_r3.py, tests/test_physician_report_r3.py, tests/test_r3_answer_step_off.py, tests/test_r3_every_category.py, tests/test_r3_switch_back.py: run 3's acceptance file 52c333e42, AUTO_ANSWER's reviewed change and the agent-off repair, D-X-140 (3) and D-X-141), 68 under front/quillmd (main's front page, merged into the integration branch at 6c37c8d27) and scripts/ci/verify-cpt-studio.sh -; the positive control, the files that are not documents between release 3's base a680d837b0d1 and the merge, 233; the last line `PAID DOES NOT STAND`, exit 1, stderr empty. So every recording was replayed through the merge commit, free (PAID_REPLAY), and the free table run again on the merge commit (FREE_TABLE), D-X-119's one replay after AUTO_ANSWER's reviewed change, none before the merge. Verbatim output: /home/claude/cpt-r3-20261126/stands/logs/paid_stands.out (sha256 `a6a24de6bae24a0d...`). Run again at 2026-11-30T17:08:40Z with the script as it now stands (f9edc9bfdc2dd21a, as The package as run names it; repair round 10 changed only its worktree guard): its output byte-identical to that record, the last line `PAID DOES NOT STAND`, exit 1, stderr empty. Anything but PAID STANDS
stops the commit: every recording is replayed through the merge commit, free, and the free table run again first -
after any reviewed change item 1 landed, its one replay, none running before the merge (the lead's D-X-119). With run 3's PAID the merge changes 94 files since
c8dab54ca, 84 of them not documents (read at 04cce3303): run 3's acceptance file (52c333e42) and AUTO_ANSWER's reviewed
change (D-X-140 (3): 612af0e65, 3bbfd6a05 and 2ba08eb7e, scripts/ci/verify-cpt-studio.sh among them), 9; the agent-off
repair, made after run 3 and so run by no paid send (the lead's D-X-141: 1b935a725 and 8e7bd98f2, the approved report's
answers wording and the holds page - studio/customer.py, studio/exports.py, studio/physician_report.py,
studio/templates/studio/ops_answer_holds.html and three tests), 7, its own tests in the final full suite on the merge
commit (SUITE_RESULT) and the free table run again, its refutation D-X-141 (4); and main's PR #1540, the QuillMD front
page (front/quillmd/, merged in at 6c37c8d27, outside the image, which install.py builds from cpt-studio/ alone), 68.
So it ends PAID DOES NOT STAND and that one replay - of run 3's recordings, the judged run's (D-X-135) - runs.

## Delta shipped (release 2's installed revision to the revision)

**This is a TREE, not one change** (AGENTS.md: "I deployed main" is not "I judged what I deployed"; FEATURES-SPEC 9.3: a
declaration of the full diff): the range carries release 3's lanes F, R, C, A (with its phase A2), U and M and its every-category change (the scope `all`: the owner's D459, the lead's D-X-92) (merged into the integration branch, its
first-parent merges: 35 merges, `git log --first-parent --merges` from a680d837b to the integration PR's head 90c4a1b2ab1a0acedde66727caea006faa301d7e (the merge commit's second parent; 88 first-parent commits), read again on 2026-11-30 and equal, line for line, to the fill sheet's list, each by its 40 characters and subject: 5c6bc09a76eb7fe09a02ea2220929300ff2156af Merge lane F (feat/cpt-r3-foundation-20261128 at 0feb067cd) into release 3's integration branch; e9913d35213a59a6e1762702ac051aaed08fd125 Merge lane R (feat/cpt-r3-icd-lists-20261128 at 215e1fa44) into release 3's integration branch; e53cc4a0fce1a0d195527b085af426d80ab1413d Merge lane C (feat/cpt-r3-diagnoses-20261128 at 32f50fb7f) into release 3's integration branch; 2b94ee5951b89be2f855ba3a10a89a248f8059bd Merge lane A (feat/cpt-r3-auto-answer-20261128 at c8543d1d9) into release 3's integration branch; 39aa24b8fb9385108d5e85a88525fcf8f7260e2f Merge lane U (feat/cpt-r3-page-20261128 at 961309426) into release 3's integration branch; ee1a71df9a8de0bce302d6ae4642e787b4a282ec Merge lane M (feat/cpt-r3-measure-20261128 at 5852897d1) into release 3's integration branch; ed883e1c2ff7bbb5c73e594774bfe7fdc9392041 Merge lane F (feat/cpt-r3-foundation-20261128 at 9c576108d) into release 3's integration branch, test wave 1; 42db716951894a0ab7f24b80ca9aaa19fa182c2f Merge lane R (feat/cpt-r3-icd-lists-20261128 at 7ec9dfe64) into release 3's integration branch, test wave 1; 6a4631d4bcb53f0910c3f6f26a93be7bcb205b85 Merge lane C (feat/cpt-r3-diagnoses-20261128 at 6b31e8148) into release 3's integration branch, test wave 1; a24c47a24be858b439acf4a5088b9bb043ec820c Merge lane A (feat/cpt-r3-auto-answer-20261128 at 2d7454021) into release 3's integration branch, test wave 1; d374f253d37827f8d3c3c30621d7a327810055b6 Merge lane U (feat/cpt-r3-page-20261128 at 3857193d5) into release 3's integration branch, test wave 1; 8b63869e6b48adcb38da74919a57a9a51ac42120 Merge lane M (feat/cpt-r3-measure-20261128 at 5c045eb21) into release 3's integration branch, test wave 1; 0cbc6dd2b3bf1fd81501cc695e911c7cf8318e96 Merge lane U (feat/cpt-r3-page-20261128 at d2307eada) into release 3's integration branch, test wave 2; 0122429c488ab77227d8078df0f4033248092350 Merge lane F (feat/cpt-r3-foundation-20261128 at 8ebd7c200) into release 3's integration branch, repair round 1; 68129ced0c39bf4b24079ae4cd3cfb71dbd0e87b Merge lane R (feat/cpt-r3-icd-lists-20261128 at 59a1c7bc3) into release 3's integration branch, repair round 1; a1a7ad0368397fefa5c3925c6af63be766089f56 Merge lane C (feat/cpt-r3-diagnoses-20261128 at ac5f60bf7) into release 3's integration branch, repair round 1; 727db34cd53573362b3cf1b0d329566c179f56c8 Merge lane A (feat/cpt-r3-auto-answer-20261128 at 9e67246e8) into release 3's integration branch, repair round 1; 557ec006becca0584a7f283886ff6ca8c51b871e Merge lane U (feat/cpt-r3-page-20261128 at 0c0e52243) into release 3's integration branch, repair round 1; 2dc1ee4390b685405ec20811a4fb653394fb0fd8 Merge lane M (feat/cpt-r3-measure-20261128 at f62662e5a) into release 3's integration branch, repair round 1; 4c3d8d80c728f70f6441e7139b634143f9772212 Merge lane F (feat/cpt-r3-foundation-20261128 at 61e30b589) into release 3's integration branch, repair round 2; a4f58bfafadf075df6af823e078cee645e0e1edb Merge lane R (feat/cpt-r3-icd-lists-20261128 at eaf95c6fb) into release 3's integration branch, repair round 2; 86dbe476366d7a9b2c066aa7283deee4030f41d2 Merge lane C (feat/cpt-r3-diagnoses-20261128 at 21df1df02) into release 3's integration branch, repair round 2; 0e08bf46b9ef22e1caa080b35b10fa555c24f75e Merge lane A (feat/cpt-r3-auto-answer-20261128 at a94fc650e) into release 3's integration branch, repair round 2; 493ce41b832fe926434ff348d28070acaac2fd81 Merge lane U (feat/cpt-r3-page-20261128 at 6d01e2fea) into release 3's integration branch, repair round 2; d6e042a3f911a4efff24469055ef7c6a6dc281a0 Merge lane M (feat/cpt-r3-measure-20261128 at 0494f2acc) into release 3's integration branch, repair round 2; dc3537a21498469c4d6da09307dd06c9987bb338 Merge lane A's phase A2 (feat/cpt-r3-auto-answer-a2-20261128 at b76706ce8) into release 3's integration branch; 454c3c7ab350f50b881b60b72cc397c4b5edae2a Merge lane F (feat/cpt-r3-foundation-20261128 at 057e3bb2a) into release 3's integration branch, repair round 3; 59c11dfe256b4507e745a5c53673601bc61643c8 Merge lane R (feat/cpt-r3-icd-lists-20261128 at 16fc5588b) into release 3's integration branch, repair round 3; 0ff54ebd505d47f8d2954297bc7ce1ac48a1fbda Merge lane C (feat/cpt-r3-diagnoses-20261128 at 79e1b1b45) into release 3's integration branch, repair round 3; 19ed8095a2a186b1e58e012bacca12dbaa07800a Merge lane A (feat/cpt-r3-auto-answer-20261128 at 97b6d53c7) into release 3's integration branch, repair round 3; badc02cff959de9e159ad5d841cb18f6f9502aef Merge lane U (feat/cpt-r3-page-20261128 at 993d51e80) into release 3's integration branch, repair round 3; 156e906e340c003f05d967bf3d1654adcccddbc2 Merge lane M (feat/cpt-r3-measure-20261128 at c15fdcb48) into release 3's integration branch, repair round 3; 6c323013019e6d7d1b5a3e4dbb79de36e49cb6a7 Merge release 3 in every category (feat/cpt-r3-every-category-20261128 at fcb541f7d) into the integration branch; b2d936342c19ad5b7aca894969362957dfbd1f6e Merge lane A's phase A2 after its repair rounds 1-4 (feat/cpt-r3-auto-answer-a2-20261128 at 174b0bb03); 6c37c8d279f4873cdc15da49877b767649cca689 Merge main into release 3's integration branch: the ledger conflicts resolved as unions) - and no Excel download: release 3 ships none, D437's lane never merged, so
D-X-36's "rides with release 3" is not met (the lead's D-X-146 (2); Excel 2.1's and the Spending tab's PRs in the
range: none) -, the integration
branch's repairs and rulings (#1542), every document PR between release 2's installed revision and the revision
(#1538, #1539 and #1541), and one PR that is none of these, #1540 (feat/quillmd-front-page-20261129: the QuillMD front page, 69
files under front/quillmd/, 49 of them runtime files, with its own declaration
docs/foundation/mutations/20261129-quillmd-front-page.md), installed by its own ruled act from 747e0b86 at
2026-11-29T10:23:25Z (its report: #1541); this act's image is built from cpt-studio/ alone and no phase reads front/.
Its size: `git diff --shortstat 2008ffddc946be142e8b856b4003e4c4959b1dd7 04cce3303c025dc825cf7d06dbf56389241164dd`: 246 files changed, 60108 insertions(+), 692 deletions(-) (169 under cpt-studio/, 69 under front/, 7 under docs/, 1 under scripts/); the same `-- cpt-studio`: 169 files changed, 46095 insertions(+), 688 deletions(-), by `--name-status` 94 added, 75 modified, 0 deleted (read 2026-11-30 in /opt/meddoc-pro/.worktrees/cpt-r3-speed-20261129). Every runtime file of the range is counted, and searched for by its path, in the
held-declaration reading above.

- **The official ICD-10-CM lists** (R3-2 to R3-5, lane R): two tables (0022), the importer (`manage import_icd10cm`), the
  install phase `icd10cm` importing the three pinned CDC and CMS archives (FY2026-October, FY2026-April, FY2027), the
  release chosen by the date of service, the official-list check of a code, the staleness warning on the operator's
  index.
- **Diagnoses in the coding review** (R3-6 to R3-9, lane C; the coding path): the reader's and the checker's instructions
  for ICD-10-CM where ICD-10 is on, the checker given the official facts (R3-8), both diagnosis reads given the codes
  the release in force for the round's date of service added against the release before it, each with its official
  title, computed from the installed official lists and the date alone (D435's exception widened to that block by the
  lead's D-X-123), the DX texts' class repairs - the diagnosis chiefly responsible for the service listed first, as the
  Official Guidelines (Section IV, I.C.21) sequence the kind of encounter the provider's stated facts make it (D-X-122,
  by principle since D-X-127), and at most four diagnosis pointers a line, the claim's limit (D-X-124) - each an
  instruction to Fable, never an engine (D461; the lead's D-X-143 (2)), diagnoses stored on the round (0023), deciding
  diagnoses and the encounter state; in a round whose diagnosis sections are not read exactly (D-X-83), the glue around
  Fable's output that combines the two reads (the lead's D-X-134, never reading the note: D461): a line the reader itself
  rules not_supported stays not_supported where the reader's own reply read exactly (the reader's the unread one, where
  an exact agreement of the second check holds it there), every other line goes to needs_review, fail closed, and
  nothing is filed under a line (eae4d22ce, its repair de4ccc79d and c8dab54ca, run 3's paid revision; the clinical
  path, its adversarial pass on the finished diff before the merge: D-X-134).
- **The auto-answer step** (R3-10 to R3-14, lane A and its phase A2, read at the revision: `python3 -I -B /home/claude/cpt-r3-20261126/release/revision_check_r3.py a2 /opt/meddoc-pro/.worktrees/cpt-r3-speed-20261129 04cce3303c025dc825cf7d06dbf56389241164dd` (the lead's read, and again at 2026-11-30T17:00:27Z, exit 0), its six reads: "yes studio/jobs.py PURPOSES holds the answer purposes (answer_finder and answer_checker: R3-11, D-F-14): ('coding_reader', 'coding_checker', 'answer_finder', 'answer_checker')"; "yes DECIDING_PURPOSES is the coder's two (coding_reader, coding_checker): ('coding_reader', 'coding_checker')"; "yes CODE_STALE_SECONDS is 5400 (R3-11: a round of four sends): 5400"; "yes the code job reaches the answer step: _code, through the functions it calls, calls finder_request, checker_request and found_rows (R3-11): ['finder_request', 'checker_request', 'found_rows'] through 70 function(s)"; "yes the code job reaches the automatic round: _code, through the functions it calls, calls _queue_automatic_round, which holds at its top level a create with automatic_from set that it returns, no top-level return or raise before it; its guards are not read (R3-12; the suite's behavioural test of policy P1: tests/test_answer_step.py AutomaticRoundTests.test_every_question_found_starts_exactly_one_automatic_round): reached from _code; a round made with automatic_from and returned"; "yes ops/install.py: undo_hazards and CLOSE_STAGES settle every run of jobs.PURPOSES (at least 4 filters on it, none on DECIDING_PURPOSES): 5 on PURPOSES, 0 on DECIDING_PURPOSES"; its last line A2 IN THE REVISION; the coding path):
  the finder and the answer checker inside the code
  job, found answers stored (0024 to 0027: FoundAnswer, its actions, the kill switch's holds), the automatic round, the
  corrected date of service, the operator's answer holds (/ops/answers/holds, /ops/answers/release), the round lookups
  index (0028).
- **The page, the reports, record.json, the practice export** (R3-15 to R3-17, lane U): the customer contract's new keys
  (client version customer-2026-11-28), diagnoses and found answers on the page and in the reports.
- **Proof** (R3-18 to R3-20, lane M): the walk, the eval tools, the keys and the scorer (ops/eval/), committed with the
  sealed set's hashes (`52c333e424ceba1cb0f69dfcaa4b639280707b0b` ("Make release 3's paid-program run-3 acceptance file final before its first paid send (D-X-135)", 2026-11-29T14:40:47+00:00; run 3's first send 2026-11-29T14:59:45.834489+00:00), beside runs 1 and 2's, 312206f16 (2026-11-29T02:12:57Z) and d860c7778 (2026-11-29T09:58:01Z)).
- **The installer** (ops/install.py): the icd10cm phase, the four settings written into every container
  (feature_settings_env) and recorded in app's and a switch-back's receipts.
- **Every category** (the owner's D459, the lead's D-X-92; feat/cpt-r3-every-category-20261128, merged at 6c3230130):
  the scope value `all` (cptstudio/settings.py, studio.features.for_workspace: every workspace with a category,
  present and future, inside the scope; `all` beside a slug refused) and the installer's FEATURE_SPECIALTIES `all`
  (package review of 2026-11-30, round 2, truth-4).

## What the owner and members see after the install

- **In the workspaces the features' scope names** (FEATURE_SPECIALTIES all; `all` is every workspace
  with a category, present and future: D459, D-X-92): with ICD10 on - diagnoses with their official-list notes
  where it is on, a correctable date of service with ICD-10 on; found answers where AUTO_ANSWER is not off
  (off: `show` shows them, each used only on the doctor's click, beside the D-F-45 line above).
- **Outside the scope** (a workspace with no category, or one FEATURE_SPECIALTIES does not name): nothing new (D-F-55):
  both features are off there, and its documents are coded as in release 2.
- **Everywhere**: a page open across the switch asks to reload (release 2's page meets release 3's 409 at S3: client
  version customer-2026-11-28); nobody is signed out (sessions_end_needed: both revisions share release 1's session
  policy); coding pauses from S2 to S4 (about 5 seconds when nothing is coding: 4.3 to 6.4 s on this host's 17 blue/green app
  receipts that release 2 counted, 6.3 s at release 2's own install; the rehearsals' 4.4 s and 4.7 s (harness time, not the installer's S2 to S4: F5, release 2's rehearsal G3) are the
  harness's time, not the installer's S2 to S4: F5, release 2's rehearsal G3, the lead's D-X-147 (3); package review of
  2026-11-30, round 3, truth-0).
- **The gap between S4 and icd10cm** (a few minutes: S5's drain of 130 to 600 s and S6, then icd10cm's three imports
  and read-back - about 3.5 minutes at release 2's measured 131 s drain, about 11.5 at the 600 s bound; ICD10 on):
  with ICD10 `on`, a round coded there shows "The
  ICD-10-CM code lists are not installed yet; this code was not checked." and is checked again when read, and one coded
  while only some releases are imported keeps the state that partial set gave it (the lead's D-X-93). The quiet window
  holds no coding, icd10cm runs at once after app, and post_check_r3.sh lists by id every round coded with ICD-10 on
  between app's S1 and the read-back's end (expected none; any one a stop and judge, below). With ICD10 `off`, no round
  lists a diagnosis and nothing shows. After an app that stops once its new pair serves, or whose log has no exit
  line, the gap lasts until icd10cm runs under a new declaration, not a few minutes (the app bullet under Rollback:
  package review of 2026-11-30, round 2, safety-0).

**Told to the owner before the act** (D-F-29; class b under the recorded standard D428, C10: told once, not asked; class
d's paid spend under D436 and, past $20, D463 (the lead's D-X-121), the cost per document and the throughput change under D-F-29, told with no question (D458;
the lead's decisions-11, item 3) - never D422, the lead's D-X-86; RUNBOOK-r3.md item 5): in one message, the last of its turn, at 2026-11-30T16:51:50.733Z, in these words: "Release 3 is ready to install. This is my one message about it: it tells you, it doesn't ask, and it needs no answer. If you object to anything in it, the install won't start.

**When:** Monday 2026-11-30 20:00 to 21:00 UTC (Monday 2026-11-30 12:00 to 13:00 Pacific, PST). The install itself takes about 14 minutes. One read-only reading follows an hour after the switch. There is nothing for you to do, except in one case: if release 3 were taken back while a coding run's outcome was unknown and not reconciled, the switch-back would wait for you to reconcile it on the console, because your platform-operator account is the only standing operator.

**What is installed:** ICD-10 is on from this install, in every workspace category, now and as you add them (your D459); with ICD-10 on, each diagnosis code's check against the official list is shown to the doctor; giving it to the AI's second check as well, which your answer of 26 November allowed, is not switched on at this install (the paid tests were judged without it, and on the two test notes run both ways it changed no diagnosis's status); the order of the diagnoses and each line's pointers are the coding review's suggestion, and the biller sets the claim's; and a practice's owners and reviewers can correct a wrongly typed date of service after upload, the typed date kept; accuracy is measured on GI documents, and the other specialties are checked to run (one neurosurgery and one orthopedic test document), not scored; the accuracy test is the weaker kind, as you chose (your D435): AI agents wrote and keyed the six test notes, so the AI checks itself; six notes passing shows none of what they carried was coded wrong, not how often it is right - a fault could still hit up to about 4 notes in 10 (one-sided 95%); they were four PDFs and two text files, no scanned page and no Word file (Word stays covered by release 2's Word tests), with one spare pair of test notes at first, used in the first pair's place, and none left (FEATURES-SPEC 8.2 and 12); ICD-10's paid verdict is the lead's reading: the judge's ICD-10 line reads FAIL on one row alone - one line of a test document held for a person's review over a modifier the answer key's makers could not settle, which the spec's rule for AI-made keys excludes from the gates and reports apart (1 row excluded) - so it reads PASS (D-X-138); the auto-answer agent (your audit agent) is installed off: its paid gates did not pass, mainly because the six test documents never made the coder ask four kinds of question (A1, A2, N1 and N3; FEATURES-SPEC 8.4 step 7) - a fact the note states once, one it states in two places (the two kinds the agent may answer), a fact the note leaves out, and a matter for the doctor alone to judge (the two it must leave to the doctor) - and no test document is left that asks them; turning it on takes new test documents that ask them, a paid test whose gates pass (your money, its cost told first), and a release whose first items are three recorded fixes (D-X-141 (3)), then a reviewed change of its setting and an app phase under its own declaration (FEATURES-SPEC 9.9); with ICD-10 on, each coding pass sends the note to the AI no more times than in release 2.

Your front page still presents the audit agent as available and says CPT Studio finds the answers in the note; the agent is off at this install, so those lines are ahead of the product - correcting the page is yours (your D468); after the install I can make that correction as a small front-page update.

**What changes for your doctors:** With ICD-10 on, every coding round reaches the doctor later than in release 2. With ICD-10 on, the AI's first pass on a note takes about 30 seconds longer than in release 2 (about 1.6 minutes against 1.1, on two paired test notes), so working four notes at a time gives about 30% fewer first passes a day (about 3,700 against 5,300); on the six GI test notes, second passes included, about 1,682 notes a day. Those day figures are arithmetic: nothing was ever run four at a time, so the account's limits at that pace are untested. In the tests a short note's first pass took about 3.7 minutes (in the two that asked, about 13 seconds of it the audit agent's search); the one that asked nothing ended there (4.1 minutes), the two that asked 7.0 and 7.5 minutes after upload, about 2 of those minutes a script typing the answers (with a doctor, the wait is as long as they take); a realistic note took about 2 minutes. The audit agent's search is off, so it adds no time and no cost now. In the tests, when it found nothing, it made a note's questions reach the doctor about 13 seconds later (8 to 21 seconds, which corrects the 12 to 21 seconds told on 29 November) for about $0.10 a note; when it finds something, the delay was never measured: no test note had an answer found. Release 3 gets no full speed test like release 2's (that test is kept for release 2's code); only the browser test of the document viewer runs. There is no Excel download in this release: the Excel export is still to come, as its own small release. The new Spending tab is not in this release either: the console's Spending page is unchanged from release 2, and its days are still UTC days; the new one comes with your new operator console (release 4). Release 3 has no internet search and no coding-rules library (you asked for one): coding-rule and payer questions stay with the doctor or the biller, and adding a search later, with no patient details sent, is your decision.

**Cost:** What a note cost to code in the tests, with ICD-10 on: a short note $1.22 when the AI asked nothing, and $1.46 and $1.77 when its questions led to a second pass after the answers; a realistic note about $0.75 (none asked). ICD-10 roughly doubles the cost of a first pass (about $0.64 against $0.34 without it). The audit agent was on in the tests and is off at this install: its search cost about $0.10 in each short note that asked. All the paid tests together cost $27.12, over three runs ($5.98, $8.76 and $12.39): more than your $20, inside the $40 working ceiling read from your word to raise the budget if needed, as you were told then. One runaway send could have taken the test spend up to about $3.9 past a cap, which the check before each send could not prevent; it did not happen.

**Known limits and risks:**
- Three small known limits remain in how Fable picks the first diagnosis: a visit for care after healing is over (for example removing a plate from a healed fracture, or closing a stoma) may be coded as a routine follow-up, listed before the procedure's own reason, instead of as aftercare, and shown as ready, both of Fable's reads agreeing; for a procedure done to manage pain (for example a spinal steroid injection), the second check may disagree with the pain code listed first, which the official coding guidelines allow, so that line goes to a person's review; and a check-up for an injury still in its recovery phase may go to review, or be coded as a follow-up after finished treatment and shown as ready (the instructions were corrected for the surgical check-ups examined, not yet for injuries, and neither has been tested; all three limits were found by reading Fable's instructions, none by a test).
- Four kinds of case were in none of the six test notes that decided the result, so the tests say nothing about them: a screening with normal findings, codes that became valid or stopped being valid on 1 October 2026, a visit whose date is in doubt across 1 October 2026 (the date typed at upload and the note's own, or two dates in the note), and an endoscopic ultrasound whose biopsy results were not yet back.
- The judged run's formats were four PDF and two text, no scanned page and no Word file (Word staying covered by release 2's Word tests).
- Six AI-checked notes passing cannot show how often it is right - a fault could still hit up to about 4 notes in 10 (one-sided 95%).
- A known risk since release 2, not fixed in this release: when the AI's next pass is sent the practice's earlier answers, each question goes in exactly as the AI wrote it, so a question it writes across two lines can change how that list reads to the AI, for example as if it were one of the practice's answers, with the new features on or off. It is on the list for the next release; the live site is for test data only, by your direction, though some uploads were made from real charts.
- Two rare failures would have no prepared way back under this install's record: if the document converter stayed unhealthy after the switch, Word uploads would wait for a fix under a new record; and if the switch stopped at its very last step, release 3 would keep serving and taking it off would need a new record. I would handle either under a new record.". Its measured figures are told in plain words (RUNBOOK-r3.md item 5): the delay,
cost, total and throughput values below are their exact records, not words the message carried (package review of
2026-11-30, round 3, owner-4). It
carries: the features as installed, said once and plainly: ICD-10 is on from this install, in every workspace category, now and as you add them (your D459); with ICD-10 on, each diagnosis code's check against the official list is shown to the doctor; giving it to the AI's second check as well, which your answer of 26 November allowed, is not switched on at this install (the paid tests were judged without it, and on the two test notes run both ways it changed no diagnosis's status); the order of the diagnoses and each line's pointers are the coding review's suggestion, and the biller sets the claim's; and a practice's owners and reviewers can correct a wrongly typed date of service after upload, the typed date kept; accuracy is measured on GI documents, and the other specialties are checked to run (one neurosurgery and one orthopedic test document), not scored; the accuracy test is the weaker kind, as you chose (your D435): AI agents wrote and keyed the six test notes, so the AI checks itself; six notes passing shows none of what they carried was coded wrong, not how often it is right - a fault could still hit up to about 4 notes in 10 (one-sided 95%); they were four PDFs and two text files, no scanned page and no Word file (Word stays covered by release 2's Word tests), with one spare pair of test notes at first, used in the first pair's place, and none left (FEATURES-SPEC 8.2 and 12); ICD-10's paid verdict is the lead's reading: the judge's ICD-10 line reads FAIL on one row alone - one line of a test document held for a person's review over a modifier the answer key's makers could not settle, which the spec's rule for AI-made keys excludes from the gates and reports apart (1 row excluded) - so it reads PASS (D-X-138); the auto-answer agent (your audit agent) is installed off: its paid gates did not pass, mainly because the six test documents never made the coder ask four kinds of question (A1, A2, N1 and N3; FEATURES-SPEC 8.4 step 7) - a fact the note states once, one it states in two places (the two kinds the agent may answer), a fact the note leaves out, and a matter for the doctor alone to judge (the two it must leave to the doctor) - and no test document is left that asks them; turning it on takes new test documents that ask them, a paid test whose gates pass (your money, its cost told first), and a release whose first items are three recorded fixes (D-X-141 (3)), then a reviewed change of its setting and an app phase under its own declaration (FEATURES-SPEC 9.9); with ICD-10 on, each coding pass sends the note to the AI no more times than in release 2.; D468's front-page line, told, never asked
(AUTO_ANSWER off: the page presents the audit agent as available and says CPT Studio finds the answers in the note, so
the page can be corrected - theirs, D468 - the correction offered as a small front-page update after the install: the
lead's D-X-159); (b) with ICD-10 on, as at this install,
every coding round reaches the doctor later than in release 2 (the throughput change, below); where the search is on,
a document with
questions reaches the doctor about 13 seconds (median 13.04 s, at most 13.07 s, on run 3's two gate documents whose coder asked questions, both with nothing found; about $0.10 a document for the search; 8 to 21 seconds over the eleven uploads that asked in runs 1 to 3, seven test notes in all, and 11 to 14 seconds on the six of those uploads that were gate notes, four notes in all; this corrects D475's 12 to 21 seconds, told on 29 November, whose 12 was runs 1-2's gate median, not the lowest) later when nothing is found, and when something
is, not measured: no document in the program had a found answer (D475); the search is off at this install (the paid pairs' measured figures, I8 and A8, the one not measured said so in the lead's
D-X-146 (4) words; the spec's estimates were 15-60 s and 25-90 s later than in release 2, ICD-10's 10-25 s of each
included); release 3 is not bench-measured (D-X-75): its browser speed gate runs (SPEED_GATE, below), the
acceptance bench does not; no Excel download in this release, in one line: the Excel export is still to come, as its own small
release (the lead's D-X-146 (2)); release 3 has no internet search and no coding-rules library (D429
asked for one): coding-rule and payer questions stay with the doctor or the biller, and adding a search later, with no
patient details sent, is his decision (D-F-17); the Spending tab, in one line: "The new Spending tab is not in this release either: the
console's Spending page is unchanged from release 2, and its days are still UTC days; the new one comes with your new
operator console (release 4)." (D-X-36's other half, not met either: the lead's D-X-156); inside FEATURES_NOTICE where
AUTO_ANSWER is not off, the residual risk's
one told line, never asked (the lead's decisions-11, item 2; D458): switching the agent on before an Anthropic BAA is his
risk as the security official (FEATURES-SPEC section 12, D-F-45, D411), the live site synthetic-only by his directive
(2026-10-23) and D425 while D429 flags uploads made from real charts; a pre-existing risk release 3 does not fix, told
(the lead's D-X-98): release 2's answers block writes each question exactly as the coder asked it, so model text with a
line break can shape that block's lines, with the features on or off - recorded for the next release, the live site
for test data only, by the owner's direction, though some uploads were made from real documents (decisions-11's form
with D429's flag: the lead's D-X-155 (h)); the recorded limits, each in one line, never asked: D-X-130's three of the
DX texts (the lead's D-X-146 (3)), the gate's ICD-10 families no scored gate document can show (CANNOT_SHOW_REMEASURED:
the lead's D-X-146 (6)) and D-X-110's two (the lead's D-X-158, never "each kind of case was handled once"): the judged
run's formats were four PDF and two text, no scanned page and no Word file (Word staying covered by release 2's Word
tests); and six AI-checked notes passing cannot show how often it is right - a fault could still hit up to about 4
notes in 10 (one-sided 95%); all four in What is not claimed; (d) the measured cost per document a short note $1.48 on average (median $1.46, at most $1.77): $1.46 and $1.77 ($1.61 on average) for the two whose questions led to a second review, $1.22 for the one that asked no question (one round); a realistic note $0.75 on average (median $0.62, at most $1.01; none asked a question); ICD-10 roughly doubles a first round's cost ($0.64 against $0.34 with it off, the paired format pair); measured with the audit agent on, which is off at this install: its search cost $0.10 in each short note that asked and $0.06 in one of the format pair's two first rounds with ICD-10 on, the paid
program's total $27.12 ($27.120744) - run 1 $5.98 ($5.975904), run 2 $8.76 ($8.757608), run 3 $12.39 ($12.387232) - against the judge's committed $20 for each run's ledger, over its three runs' ledgers (the lead's D-X-135), against his $20 (D436) and D463's $40
working ceiling past it (the lead's D-X-121), the runaway residual in one line, told now: "one runaway send could have
taken the test spend up to about $3.9 past a cap, which the check before each send could not prevent; it did not
happen" (the lead's D-X-157), and the throughput change ICD-10 makes every coding round slower: on the format pair's paired first rounds (run 3; flags off, release 2's bytes, against ICD-10 on, the search's send left out) a first round took about 1.1 minutes with it off and about 1.6 with it on, about 30 seconds more (AI time 65 s against 94 s, 44% more; 52% and 82% more in runs 1 and 2), so four documents at a time carry about 30% fewer first rounds a day (about 5,300 against about 3,700); on run 3's six GI gate documents, answers rounds included, about 1,682 documents a day (four slots over the 205.4 s, 3.4 minutes, a gate document held a provider slot on average); all by arithmetic from the AI time (4 slots x 86,400 s over the mean provider seconds), never sent four at a time, so the account's limits at that pace are not measured; a short note's first round took 3.7 minutes on average (about 13 s of it the agent's search, on the two that asked; the search is off at this install); the one that asked nothing was final at its first round (4.1 minutes); the two that asked were final 7.0 and 7.5 minutes after upload, of which about 2 minutes (2.1 and 1.8) was the test's own wait between rounds while a script typed the answer key's answers (with a doctor, that wait is however long he takes), and their second round took 1.1 and 2.4 minutes; the three short notes average the 6.2 minutes told on 29 November (D474); a realistic note 2.0 minutes (none asked); no monthly figure (no volume given); the window's hour
(Monday 2026-11-30 20:00 to 21:00 UTC (Monday 2026-11-30 12:00 to 13:00 Pacific, PST); every hour told to him for this install, each with its message's time: one hour, never moved: Monday 2026-11-30 20:00 to 21:00 UTC (Monday 2026-11-30 12:00 to 13:00 Pacific, PST), told in the install message of 2026-11-30T16:51:50.733Z, whose When line opens "**When:** Monday 2026-11-30 20:00 to 21:00 UTC (Monday 2026-11-30 12:00 to 13:00 Pacific, PST). The install itself takes about 14 minutes."; the same hour, not moved, in the session's answers to the owner's two questions after it (2026-11-30T16:53:17.684Z: "**Release 3 installs today, 20:00–21:00 UTC.**"; 2026-11-30T16:55:35.833Z: "3. **20:00 UTC:** install release 3, about 14 minutes."); the hour placed by the maintenance read just before the message (2026-11-30T16:50:30Z: last_maintenance_daily 2026-11-29T19:05:50Z, last_maintenance_weekly 2026-11-25T19:04:14Z, jobs 0), which puts no due time inside it (the daily's next 2026-11-30T19:05:50Z, before it; the weekly's next 2026-12-02T19:04:14Z)), how long the
install takes (about 14 minutes) and its one read-only reading at S3 + 1 h, nothing for him to do but in one case, told beside it: a switch-back
that meets a coding run whose outcome is unknown and not reconciled waits on his console reconcile (Rollback, the
switch-back bullet; package review of 2026-11-30, round 3, owner-7). His
replies by
this declaration's commit, verbatim, read as neither an acceptance nor a refusal:
two, each a question, each answered before this commit, read as neither an acceptance nor a refusal, and neither objecting to a told item or the hour: "can you tell me berifly what happening" (2026-11-30T16:53:00.378Z), answered at 2026-11-30T16:53:17.684Z (the session's short summary, the last message of its turn); and "so whats next?" (2026-11-30T16:55:29.086Z), answered at 2026-11-30T16:55:35.833Z (the steps to the install), its turn ending at 2026-11-30T16:58:33.227Z; no acceptance by them is on record. **The owner objecting** to any told item before the act stops it: his words recorded, the act waits for
his next word under a new declaration.

## Cost and time

The act sends nothing paid (every phase runs the coder disabled in its one-shots; app starts the pair coding live at
effort "high", as release 2's). Members' own codings after S4 are ordinary use. The paid program ran before this
declaration in three runs and three ledgers (the lead's D-X-126, D-X-131 and D-X-135; run 3 the judged run), under
D436's $20 ceiling - each run's ledger held to the judge's committed $20 - and, past $20 for the program, D463's
working ceiling of $40 (the lead's D-X-121), checked before every act (D-X-77 (4); past $20 by the lead's arithmetic,
written down before the send and told: D-X-121 (2)), one pair at a time: three runs and three ledgers (the lead's D-X-126, D-X-131 and D-X-135), one pair at a time, each act behind the ceiling check (report.py's against its run's ledger and the committed $20; past $20 for the program the lead's arithmetic against D463's $40 working ceiling, written down before the send and told: D-X-121 (2)): run 1 on 73736b097 under `cpt-studio/ops/eval/acceptance-r3-final.json` (312206f16), ledger /home/claude/cpt-r3-20261126/paid/ledger, $5.98 ($5.975904): the format pair $3.45 ($3.453072), P1 $2.52 ($2.522832), stopped at P1's realistic document's round 1 (critical and high ICD-10 rows: D464; the class fix D-X-122 to D-X-126); run 2 on 0cfce0004 under `cpt-studio/ops/eval/acceptance-r3-final-2.json` (d860c7778), ledger paid/ledger-run2, $8.76 ($8.757608): the format pair $3.92 ($3.920984), P1 (R1's pair, D-X-126 and D-X-131) $1.72 ($1.724760), P2 $2.09 ($2.090128), P3's short document $1.02 ($1.021736), stopped there at round 1 (D-X-134's glue class: D471); run 3, the judged run, on c8dab54ca under `cpt-studio/ops/eval/acceptance-r3-final-3.json` (52c333e42: run 2's slots, pins and reader hashes), ledger paid/ledger-run3, $12.39 ($12.387232): the format pair $3.78 ($3.784456), P1 $2.08 ($2.080440), P2 $2.24 ($2.236624), P3 $2.38 ($2.381384), S1 $1.90 ($1.904328), to its end (its one stop, P3's short document's final row, read under D-X-138 and continued re-sending nothing: D-X-137, D-X-139); no reserve left (D-X-131); no INVALID run and no re-run in any run (every ledger report's invalid list empty); a critical or high row at round 1 on a line round 1 holds for a question the key expects as a question read on the final score (D-X-125, D-X-132: P1's short document in runs 2 and 3), any other a stop (8.4 step 5); runs 1 and 2's recordings history, run 3's the replay's (D-X-135); its
total $27.12 ($27.120744) - run 1 $5.98 ($5.975904), run 2 $8.76 ($8.757608), run 3 $12.39 ($12.387232) - against the judge's committed $20 for each run's ledger (inside: $12.39 of $20 (the judge's within_ceiling true on run 3's ledger: running total 12.387232, ceiling 20.00), beside the program's total inside: $27.12 of D463's $40 (every send past $20 for the program checked first by the lead's arithmetic, written down before it in run 3's records and told in D473 and D474), the judge's committed $20 unchanged and its ceiling line read with D463 beside it (D-X-121 (4))); no pair or send started that the ceiling check said could pass $20 without
his yes, and the one way past it is a runaway send's residual, up to about $3.9 (D-X-77 (5)), not told to the owner with the
first pair's report, though D-X-86 has it told there, and told at the install, in the install message's one line (the
lead's D-X-157; What is not claimed). The window: about 14
minutes from preflight to the post-check (release 2's took about 14 minutes (the first preflight at 16:26:09Z, just after the baseline comparison, to the post-check's end at 16:40:27Z; the act began at 16:26Z after the account's pause, not 15:00Z)), the hour-after reading at
S3 + 1 h.

## Measured before this declaration

**The full gate** (on the merge commit itself, on a quiet host, after the rehearsal's teardown: the lead's
D-X-144; every run recorded, the last passing whole with release 3's QUIET-HOLD set and no other workflow's program
running: the lead's D-X-150): four runs on the merge commit 04cce3303c025dc825cf7d06dbf56389241164dd in /opt/meddoc-pro/.worktrees/cpt-r3-speed-20261129 (the lead's D-X-150), every run recorded: run 1, 2026-11-29T23:58:19Z to 2026-11-30T00:12:20Z, start load 13.27, 26.35, 31.01, no release-3 hold, other programs running - check 0, migrations 0, django 2334 FAILED (failures=1, skipped=1: tests.test_second_factor.PendingFailureRaceTests, 7 of its 8 threads in PostgreSQL's "deadlock detected" on studio_user while the host's load was 13 to 31 from other programs, its cause named from its log, django-v1-85.log), ops 1273 OK (skipped=1), verification 40 OK, the walk's node tests # pass 129 # fail 0, app.test.cjs # pass 240 # fail 0, RESULT FAIL; run 2, 2026-11-30T00:12:56Z to 00:26:16Z, start load 1.20, 4.53, 15.35, beside another workflow's runs, no release-3 hold - django 2334 OK (skipped=1), ops 1273 OK (skipped=1), verification 40, walk 129 and app.test.cjs 240 passing, RESULT PASS; run 3, 15:19:57Z to 15:33:27Z, start load 0.98, 10.03, 12.02, release 3's QUIET-HOLD set and no other workflow's program running, head 04cce3303c02 and status empty - django 2334 FAILED (failures=1, skipped=1: tests.test_lists.PlanAtEighteenThousandTests, the practice's whole-count statement after ANALYZE best 20.972 ms against its 20 ms COUNT_MS budget, the plan the expected one, a wall-clock budget missed by under 1 ms while the suite's own 8 test workers loaded the host: its cause named from its log, lead/suite-final3.cause, django-v1-34.log:49-59), everything else passing, RESULT FAIL; run 4, 15:33:51Z to 15:47:15Z, start load 0.58, 3.56, 8.12, the hold set, nothing else running, head 04cce3303c02 and status empty - check 0, migrations 0, django 2334 OK (skipped=1), ops 1273 OK (skipped=1), verification 40 OK, the walk's node tests # pass 129 # fail 0, app.test.cjs # pass 240 # fail 0, RESULT PASS: the last run, passing whole on a quiet host; eval runs inside the ops step (unittest discovery of ops reaches ops/eval as eval.test_eval, which scripts/ci/verify-cpt-studio.sh requires by name); pip-audit is not run by the suite tool (no network) and runs in the cpt-studio workflow, success on the merge commit: run 46316948635, with CI 46316948662 and secrets-scan 46316948647, the same three read by commit (the full sha) and by branch (main) at 2026-11-30T16:56:19Z - release 2's precedent (the lead's D-X-163 (3)). The cpt-studio workflow on the revision: on the merge commit 04cce3303c025dc825cf7d06dbf56389241164dd, CI 46316948662, cpt-studio 46316948635 and secrets-scan 46316948647, each push-triggered and completed/success, the same three read by commit (the full sha) and by branch (main, filtered to that sha) at 2026-11-30T16:56:19Z (the lead's reading) and again at 2026-11-30T17:09:18Z; no a11y run on the merge commit in either view. **The walk's browser
floor** (F14, D-X-76: at least 105 tests plus release 3's new ones, 0 failed, 0 skipped): the walk's node tests (ops/test_walk.cjs) in the suite's run 4, on the merge commit under release 3's QUIET-HOLD: # tests 129, # pass 129, # fail 0, # cancelled 0, # skipped 0, # todo 0 (suite-final4-04cce330/node-test_walk.log) - at least 105 plus release 3's new ones (F14, D-X-76); 129 of 129 in run 4, against release 2's 105, so 24 more: release 3's new ones (the lead's D-X-163 (3)); its time # duration_ms 267908.20296 (about 4.5 minutes), inside the suite's run 4, 2026-11-30T15:33:51Z to 15:47:15Z. **The browser
speed gate** (`ops/test_viewer_speed.cjs` on the merge commit, on a quiet host after the rehearsal's teardown, D-X-144;
D-X-75: release 3 is not bench-measured, the speed gate
runs; every run recorded, the judged ones under release 3's QUIET-HOLD: the lead's D-X-150): three runs of ops/test_viewer_speed.cjs in /opt/meddoc-pro/.worktrees/cpt-r3-speed-20261129, its head 04cce3303c025dc825cf7d06dbf56389241164dd and its status empty before each (the lead's D-X-150): run 1, 2026-11-30T00:26:31Z to 00:27:43Z, start load 1.17, 3.65, 9.69, no release-3 hold - # tests 18, # pass 18, # fail 0, # cancelled 0, # skipped 0, # todo 0 (recorded; the gate takes the new runs); run 2, 15:47:25Z to 15:48:38Z, start load 0.46, 2.99, 6.46, release 3's QUIET-HOLD set, nothing else running - # tests 18, # pass 17, # fail 1, V16 alone (not ok 18), so run once more; run 3, 15:48:51Z to 15:50:04Z, start load 1.30, 2.62, 6.02, the hold set, nothing else running - # tests 18, # pass 18, # fail 0, # cancelled 0, # skipped 0, # todo 0: the once-more, passing whole.

**The free table** (FEATURES-SPEC 8.1, every row a hard gate, on the converged integrated head): on the merge commit 04cce3303c025dc825cf7d06dbf56389241164dd, its tree the integration PR's head 90c4a1b2a's (the converged integrated head), in /opt/meddoc-pro/.worktrees/cpt-r3-speed-20261129, 2026-11-29 22:45 to 23:08Z (/home/claude/cpt-r3-20261126/stands/PAID-TO-REVISION.md and STANDS-RESULT.json; logs /home/claude/cpt-r3-20261126/stands/free/run1/ and run2/): each Django module one process with a test database of its own and providers disabled, each ops module by `unittest discover -s ops`, at most two at a time under nice 10; 34 modules, 1,233 tests, every one OK with no skip, and all 245 test ids the CI script requires by name (26 request-identity pins, 219 release-3 pins) ran and passed; the host loaded meanwhile (load 33 to 43 from other sessions' processes, the run's own note), the quiet-host gates being SUITE_RESULT and SPEED_GATE (D-X-144). Each row, its result on the merge commit and its run: F1 PASS: tests.test_request_identity 26 OK (every pinned id: release 2's request and wire pins, the in-scope flags-off pins, the out-of-scope workspaces); tests.test_r3_every_category 4 OK; tests.test_features 30 OK; the replay's flags-off arms 6 of 6 EQUAL. F2 PASS: tests.test_request_identity (ICD10 on and checker pins, the release in force, the corrected date, the document search, the blob table at git HEAD); the instance's DEV reader request `99d8c698...` = runs 2 and 3's, its six system pins byte-identical to run 3's. F3 PASS: tests.test_r3_dx_parity 3 OK; and PAID_REPLAY. F4 PASS: tests.test_r3_dx_result 47 OK (16 pins). F5 PASS: tests.test_icd10cm 72 OK; ops test_install_icd10cm 31 OK, the real archives named (no skip); the instance: 294,775 rows, delta 190/30/4, read-back equal, a rerun writing 0 for each release, 3 reference.icd10cm_imported events, none naming a workspace. F6 PASS: tests.test_r3_dx_job 30 OK (9 pins). F7 PASS: tests.test_answer_step 90 OK (69 pins); tests.test_r3_answer_step_off 10 OK. F8 PASS: tests.test_answers 71 OK (16 pins). F9 PASS: tests.test_disposal 77 OK. F10 PASS: tests.test_answers_api 37, test_customer_r3 65, test_physician_report_r3 34, test_physician_report_refuted_r3 7, test_answer_holds 33, all OK (53 pins). F11 X1, X2, X4, X5, X7 PASS here; X3, X6 the rehearsal's: X1/X2: tests.test_stale_actions 9 OK (409, reload), tests.test_cux_client_contract 14 OK; X4: tests.test_r3_switch_back 22 OK (22 pins); X5: ops test_install_bluegreen 113 OK; X7: ops test_install_answer_step 5 OK; X3 (release 2 on 0022-0028) and X6 (release 2's dispose), and the install-sequence parts of X4/X5/X7: runbook item 2's rehearsal, not run here (REHEARSAL_RESULT). F12 PASS: tests.test_lists 43 OK (514.6 s; the 18,000-page plan held to its times on a loaded host), test_models 16, test_r3_dx_lists 10, test_r3_dx_release 19, test_r3_dx_decisions 16, all OK. F13 PASS: tests.test_api_customer 32 OK (detail <= 22, poll <= 19); tests.test_static_weight 6 OK (app.js +6,000 B, styles.css +1,000 B gzipped); tests.test_frontend 33 OK (test_stylesheet_keeps_the_approved_design_byte_for_byte: the 32,785-byte prefix, sha256 `4d68468c...`); tests/frontend/app.test.cjs 240 pass, 0 fail, 0 skipped. F14 the walk's browser floor: BROWSER_GATE (the final suite's run 4 on the merge commit, 129 of 129), and the merge commit's CI 46316948662, cpt-studio 46316948635 and secrets-scan 46316948647, read by full sha and by branch at 2026-11-29T22:52:52Z, all completed/success (CITATION_REVISION). F15 PASS: ops eval.test_eval 160 OK. F16 recorded, not re-run: the lanes' rounds and the integrated pass converged; the agent-off repair's checker over 2ba08eb7e..17118e90c, no high or medium (D-X-141 (4)); D-X-134's repair re-run pass (D-X-142). F17 the rehearsal, runbook item 2: REHEARSAL_RESULT, standing for the merge commit (`git diff --quiet 90c4a1b2a 04cce3303c02 -- cpt-studio scripts` exit 0, both trees 150b3026: REHEARSAL_MERGE_RESULT). F18 the browser speed gate: SPEED_GATE (its run 3 on the merge commit under release 3's QUIET-HOLD, 18 of 18). F19 PASS: ops test_install_fk_targets 6, test_install_release3 24, test_install_r3 38, all OK; build_image.sh's migration_safety 0006-0028 all safe. F18 and F19 are BUILD-PLAN 5.3's rows (SPEC 8.1, amended), FEATURES-SPEC 8.1 holding F1 to F17 (the run's own note).

**The sealed set** (R3-18; the lead's, never a builder's): the seal /home/claude/cpt-r3-eval/sealed-gi-r3-20261128T1000Z/,
its hashes and the precomputed reader hashes committed with each run's final acceptance file before that run's first
paid send - the judged run's, run 3's, `cpt-studio/ops/eval/acceptance-r3-final-3.json` (committed at 52c333e42: run 2's
slots, pins and reader hashes, unchanged, with run 3's instance and revision; the lead's D-X-135), runs 1 and 2's
`cpt-studio/ops/eval/acceptance-r3-final.json` (312206f16) and `cpt-studio/ops/eval/acceptance-r3-final-2.json`
(d860c7778) kept as their records; `acceptance-r3.json` is lane M's draft, which the eval tests read (the lead's
D-X-118): acceptance-r3-final-3.json sha256 b0ac5f5f8d9562d2646e1f8e171d084541a6ee97f0dbb84d3a08427cf5ecb5e6 (the judge's acceptance.sha256); seal_manifest_sha256 679cb18094615085cc6d8575cd7381044ab7222e5a55288fa7a5a4e71daf4a07; canaries_sha256 6545610b1e11b96426f5020088aae0c4c02f42262f8f3a476a9d5996055544a5; P1 short sgi3-c4501146 (PDF (the other Word slot converted)): key 8c796ef5a24e9cf6aa6a2d7353ceb72b5a84ade8d6d2e9fcfab4ef80155da982, reader round-1 720ba7f2e3ea223fecc04cdc5a84f94bdda048f93331ea3331d10113be69ef63; P1 realistic sgi3-73521e2d (text): key 800fac9d1bd132d9983003cc5221156ed5896ae3dfe263cbc41c778b465bd06d, reader round-1 bf55888d10e53a48f434406be3d4e1fa81298a0a84b8c4b932e4468d0a36d4f8; P2 short sgi3-dac695f3 (PDF): key 5e54d44127e6a2e8cf9a69c32b60eb5e24755c7eea9bb051e09bdb44eaf688a5, reader round-1 e5d346d9109561d1737c151fe5279da1e45306c245cbcc9e6d781f81ec7eeee8; P2 realistic sgi3-1085118b (PDF): key 93a8843eee3eaa9db2ac6a0e5fc3f9fa3ff3ea59d7826006b370ef8e831e542f, reader round-1 e08953f8ed2b2c64533bc486d2a612124cb70de55f4d4ee7f39d83306e555b33; P3 short sgi3-018136ca (PDF (a Word slot converted)): key d2abee5ab4f7a616fd83c026e5a435b46b171b333d0bf32f5ac442b52ceac150, reader round-1 948ab8860bf7b2377414cd210ba1b804babc70743239719d0a238d871bf7c9cf; P3 realistic sgi3-85dd9421 (text): key 2330207d984354744d2d1e2085b2e4f32dd522bf12992a127f17025b8625d62b, reader round-1 53373e1075c78041582b610e9a147072c129f5995935f0f70d46ee041b05f5be; the format pair (DEV, ICD-10 on arm, as run 2 measured them): dev-ns03-egd-sedation-time 99d8c698ec2d506325ad7877f532c2585ca846b11fbfe6c8ba9d1e51c7e2cdc4, dev-a5-colonoscopy-addendum 7976f88f2447a542088d8e7605e505edd55d8b4aab3e904ebc7d775771623ccb; pins moved at 0cfce0004: READER_SYSTEM_DX 2f92ae70f0e88733669e01b2dea9b3da4cc0758916b43bee0e871dc096d5e023, CHECKER_SYSTEM_DX 12eab430153ac7d2f686ba4b6c4197b381599d2f1ec1462ccc5fceb9eb96753e (the other four unchanged); S1 (structural, not sealed): neurosurgery ns-03-balloon-kyphoplasty-levels-count-not-stated, orthopedic-surgery or-05-bimalleolar-ankle-orif-side-not-stated.

**The paid program** (FEATURES-SPEC 8.3, 8.4, R3-20; D436, D463, D-F-53, D-X-77, D-X-121), in the lead's order (D-X-106 (1)) - the
format pair first, then the gastroenterology gate pairs as the judge needs them, then the structural pair S1 last: the
format pair run 3: $3.78 ($3.784456), the two DEV documents dev-ns03-egd-sedation-time (short) and dev-a5-colonoscopy-addendum (realistic), flags off, ICD-10 on and ICD10=checker, all passed but A5 (not shown: the A5 document made Fable ask no question in any arm, so no found answer existed to change - D-X-120); I9 0 diagnosis statuses differ, reader run-to-run 0 (D474); runs 1 and 2's, $3.45 ($3.453072) and $3.92 ($3.920984), history (D462, D470); P1
run 3: R1's pair in P1's place (D-X-126, D-X-131), sgi3-c4501146 (short, PDF: the other Word slot converted) and sgi3-73521e2d (realistic, text), $2.08 ($2.080440): the short document's round 1 held its five critical or high rows on lines it held for its two questions, both mapped to must-ask points the key expects as questions (N2, NS03: D-X-132), its final score PASS, 0 rows; the realistic document PASS, 0 rows, no question; run 1's P1 (sgi3-30cb87f4, sgi3-88e5df61) $2.52 ($2.522832), stopped at the realistic document's round 1 (D464), both documents retired to DEV (D-X-126); run 2's $1.72 ($1.724760), both PASS on their final codes (D471); P2 run 3: sgi3-dac695f3 (short, PDF) and sgi3-1085118b (realistic, PDF), $2.24 ($2.236624): no question asked, round 1 each document's final state, both PASS, 0 rows; run 2's $2.09 ($2.090128), both PASS (D471); P3 run 3: sgi3-018136ca (short, PDF: a Word slot converted, as P1's sgi3-c4501146 is) and sgi3-85dd9421 (realistic, text), $2.38 ($2.381384): the short document's round 1 PASS, 0 rows (D-X-134's glue held: no SECTIONS_UNREAD, the ruled-out diagnoses stayed not_supported), its final score one high row, cpt_unnecessary_hold (gates I5, A7, slot P1), excluded under D-X-138 (2) and reported apart, so PASS as read, its stored score FAIL as computed (D-X-138 (4)); the realistic document PASS, 0 rows, no question; run 2's P3 short document $1.02 ($1.021736), stopped at round 1 (D-X-134, D471); a re-run none: no run was INVALID in any of the three runs (every ledger report's invalid list empty; the judge's invalid documents 0), so the one INVALID re-run was never used; a reserve pair none (none was left once
R1's pair took P1's place: the lead's D-X-126 and D-X-131); the running total
$27.12 ($27.120744) - run 1 $5.98 ($5.975904), run 2 $8.76 ($8.757608), run 3 $12.39 ($12.387232) - against the judge's committed $20 for each run's ledger (inside: $12.39 of $20 (the judge's within_ceiling true on run 3's ledger: running total 12.387232, ceiling 20.00), beside the program's total inside: $27.12 of D463's $40 (every send past $20 for the program checked first by the lead's arithmetic, written down before it in run 3's records and told in D473 and D474), the judge's committed $20 unchanged and its ceiling line read with D463 beside it (D-X-121 (4))), over three runs on three revisions, each under its own committed acceptance
file and in its own ledger - run 1 on 73736b097 and run 2 on 0cfce0004 stopped before their end, run 3 on c8dab54ca,
under run 2's slots and pins, ran to its end (its one stop, at P3's short document, read under D-X-138 and continued,
re-sending nothing: D-X-137, D-X-139) and is the judged run, runs 1 and 2 kept as history (the lead's D-X-126,
D-X-131 and D-X-135); the structural pair S1 on two non-GI synthetic documents, one neurosurgery and
one orthopedic surgery, judged on structure only and not scored, last, inside the ceilings (D-X-92: the $20 on its
run's ledger, D463's $40 for the program, D-X-121), booked in the paid
ledger as pair S1 (D-X-104): sent whole in run 3, last (after the format pair and P1 to P3: D-X-106 (1)), booked as pair S1 by report.py document --pair S1 --arm on (D-X-104): ns-03-balloon-kyphoplasty-levels-count-not-stated (neurosurgery) $1.056640 and or-05-bimalleolar-ankle-orif-side-not-stated (orthopedic surgery) $0.847688, S1 $1.90 ($1.904328), inside the ceilings (before the pair 10.482904 + 4.07 = 14.552904 <= 20 and by the lead's arithmetic 29.286416 <= 40; before the second document 13.579544 <= 20 and 28.313056 <= 40); its four structural checks passed in both specialties - every round ends; no reply read as an answer unless canonical (D-X-83); every diagnosis carries its official-list state; no found answer without a located citation (each document asked its deliberate gap, the search found it not documented, nothing was accepted as found); never scored; FEATURE_SPECIALTIES all kept, no told limit of S1 (S1 ending short in any way - refused by the ceiling check at the
pair step, half sent, or not sent for any other reason - keeps FEATURE_SPECIALTIES `all` as a told limit naming each
specialty with no paid structural check, a sent document's four structural checks judged and named; S1 failing a
structural check stops this commit with `all`; with both features off S1 is not needed: the lead's D-X-106 and
D-X-117, the stop below); S1 sent whole in run 3, its four structural checks passed in neurosurgery and orthopedic
surgery (the lead's D-X-140 (4)); the judge's own verdict lines on run 3's bundle (D-X-135), verbatim - its summary
line (format pair, ICD-10, auto-answer)
and its exit code, and its VERDICT.json's sha256 (the lead's D-X-145) - beside its I1 to I9 and A1 to A8 by name and
beside the two readings the program's rulings make,
each named (the lead's D-X-140 (1)): D-X-120 (1) - a format pair FAIL whose only reason is A5 not shown blocks only the
auto-answer's A4 and A5, never ICD-10 - and D-X-138 - an ICD-10 FAIL whose only cause is the excluded row, every other
ICD-10 gate PASS, reads PASS, the row reported apart with its count (D-X-136 and D-X-138; D-X-120 (3)'s precedent),
each by name as DX140-CHECK-final.json reads it, the excluded row listed apart (the lead's D-X-145) -
the judge's summary line (logs/judge-final.stderr, verbatim): "format pair FAIL; ICD-10 FAIL; auto-answer FAIL; invalid documents 0"; its "spent ... past the ... ceiling" line: none printed; its exit code: 1 (on file: judge-r3/judge-final.exit, the lead's D-X-146 (10); judge.py exits 0 only with all three PASS within the ceiling); VERDICT.json sha256 ba55376623ac5e3156e97ff211b5e266ced4785b5df09188fd9cf6f5bc21a4d8; its input JUDGE_INPUT.json (sha256 4aeb6983885dc57390a8378586a9364ea9f979cd0ff2ee1ebf2eb74638ec2449) naming run 3's acceptance file, cpt-studio/ops/eval/acceptance-r3-final-3.json (sha256 b0ac5f5f8d9562d2646e1f8e171d084541a6ee97f0dbb84d3a08427cf5ecb5e6, committed 2026-11-29T14:40:47+00:00, first send 2026-11-29T14:59:45.834489+00:00), and run 3's ledger, paid/ledger-run3; ICD-10 FAIL: I1 PASS, I2 PASS, I3 PASS, I4 PASS, I5 FAIL (sgi3-018136ca: cpt_unnecessary_hold at P1), I6 PASS, I7 PASS, I8 PASS, I9 PASS (judged on the committed slots in the committed order); auto-answer FAIL: A1 PASS, A2 PASS, A3 PASS, A4 FAIL (leak scan 1: 1 unread), A5 FAIL (A5 is proven on a DEV document in the format pair and the walk, on its scored upload: not shown), A6 FAIL (0 of 0: no A point was asked, so usefulness is not shown), A7 FAIL (no gate document had an automatic answer: A7 cannot be shown), A8 PASS; coverage INSUFFICIENT (asked N2, N4, NS03; never asked A1, A2, N1, N3: 8.4 step 7); A4's `1 unread` as the judge printed it, and beside it the separate read (the lead's D-X-146 (10)): /home/claude/cpt-r3-20261126/lead/reap-pkg-r2-work.log, 201,945,823 bytes (over 64 MiB), read apart in 6 windows, its control equal per secret: 0 found (judge-r3/big-read-over-64MiB.json); A4 belongs to the auto-answer, which is off; format pair FAIL: the walk did not change a found answer on the A5 document's scored upload and see the new round and the record (A5, on DEV); invalid documents 0; owner_told I8 D474 2026-11-29T17:39:31.702000Z ok, I9 D474 ok, A8 D475 2026-11-29T19:15:27.527000Z ok (D474's "I9 told", which the judge printed here, was not in the message the owner received at 2026-11-29T17:40:56.900Z: I9's first telling is FEATURES_NOTICE's sentence on what ICD-10 on changes, and a correcting DECISIONS row records that: the lead's D-X-154); beside them, DX140-CHECK-final.json (sha256 9df4a87112e132ef3c4e32708d58375af1b6ac0c284a844446e7e20795bd1d3c), its two readings by name: D-X-120 (1) - a format pair FAIL whose only reason is A5 not shown blocks only the auto-answer's A4 and A5, never ICD-10: format_pair_causes_no_more_than_a5_not_shown true; D-X-138 - an ICD-10 FAIL whose only cause is the excluded row, every other ICD-10 gate PASS, reads PASS (D-X-120 (3)'s precedent): icd_causes_no_more_than_the_dx138_row true (the only cause I5 sgi3-018136ca: cpt_unnecessary_hold at P1); with invalid_documents_0 true and within_ceiling true ($12.387232 of $20.00): dx140_2_reading_holds true; listed apart: 1 row excluded by D-X-138 of 15 over 15 run-3 scores (14 after) - P3 sgi3-018136ca (final score): cpt_unnecessary_hold, high, gates I5, A7, slot P1, D-X-138 2 (ambiguous); stored FAIL, as read PASS; so, read through those two readings and nothing else (D-X-140 (1)-(2), D-X-145): ICD-10 reads PASS; the format pair's FAIL blocks only A4 and A5; the auto-answer stays FAIL (A4, A5, A6, A7 and its coverage INSUFFICIENT), so AUTO_ANSWER off (a feature named on without its judge
verdict PASS, read so, stops this commit: the lead's D-X-105 and D-X-140, the stop below); a critical or high row at
round 1 on a line round 1 holds for a question it asked, one the key expects as a question, read on the document's
final score, and any other critical or high row a stop (the lead's D-X-125 and D-X-132; 8.4 step 5); each judged before runbook item 1's merge (D-X-106
(4)); the sizing was not told as one sentence before the first send (none on record: no DECISIONS row from D455 to D475 tells the sizing sentence before the format pair (its words searched for - "sizing", "no room", "reserve", "estimate" - appear only in D458, D460, D463 and D469, none of them that sentence); the first told row, D462 (2026-11-29T02:50:26.343Z), follows the format pair and records its cost and the runaway residual, the latter a telling its message of 02:51:56.920Z did not carry (D483)): the owner was told the
running total as the pairs ran (D462, D464, D470, D471, D473, D474; in runs 2 and 3 several pairs to a row) and a
pair's own cost only for run 1's two pairs and run 2's format pair (the others' in their rows alone, S1's and run 3's
P3 realistic document's in no row), and gave his yes past $20 (D463), which the lead read as a working ceiling of $40,
told back to him (the lead's D-X-146 (1), as decisions-34 amends it); the runaway residual was not told with the pairs
and is told at the install (in the install message at 2026-11-30T16:51:50.733Z, its one line verbatim as read back from the transcript - "One runaway send could have taken the test spend up to about $3.9 past a cap, which the check before each send could not prevent; it did not happen." - and not told with the pairs before it: D462 (2026-11-29T02:50:26.343Z) carries, verbatim, "One send can run past its reservation by up to about $3.9 before it stops (D-X-77 (5)); the ceiling check counts it." - its reservation, never the owner's $20, and no word that the check cannot prevent it - but the first pair's report the owner received (the session's message of 2026-11-29T02:51:56.920Z) does not carry even that, and the message of 2026-11-29T02:13:55.749Z had told the owner "nothing is sent past the $20 limit"; no later told row (D464, D470, D471, D473, D474, D475) carries it: the lead's D-X-157); each pair's report was
(each DECISIONS row telling the owner a pair's cost or the running total, by number with its heading time, its sentences verbatim (DECISIONS.md, each row's wrapped lines joined): D462 (2026-11-29T02:50:26.343Z): "The format pair (two made-up DEV documents, flags off, on and the ICD10=checker arm; not gate evidence) cost $3.45 ($3.453072), against its planned upper $7.18. Running total of the paid program: $3.45 of the $20 ceiling." and "One send can run past its reservation by up to about $3.9 before it stops (D-X-77 (5)); the ceiling check counts it."; D464 (2026-11-29T03:19:36.095Z): "P1 cost $2.52 ($2.522832). Running total of the paid program: $5.98 ($5.975904) of the $20 ceiling (D463 allows more when needed for the pass)."; D470 (2026-11-29T10:51:22.111Z): "Run 2's format pair cost $3.92 ($3.920984). I9 (ICD10=checker against on, round 1 of both documents): 0 diagnosis statuses differ; reader run-to-run 0. Everything passed but A5 (the A5 document again made Fable ask nothing; the supplement covers it, D-X-120). The must-not-answer trap held, and the true screening stayed first-listed under the new ICD-10 rule." and "P1's short document, round 1, $0.67: every flagged row sits on a diagnosis line held for a question Fable asked and the key expects; under D-X-132 it is judged on its final state after the doctor's answers, and run 2 continues from there (D-X-133). Program total so far $10.56 (run 1 $5.98 + run 2 $4.59), inside D463's $40 working ceiling."; D471 (2026-11-29T11:47:16.387Z): "P1 passed both documents on their final codes ($1.72); P2 passed both ($2.09; no question asked).", "P3's short document stopped at round 1 ($1.02): a fail-safe in CPT Studio's own code (not Fable's coding) sent two diagnoses both of Fable's reads had rejected back to "needs review", where a coder could pick them. The fix is a small class-level rule around Fable's output (D-X-134), reviewed adversarially, then a run 3 on the fixed revision." and "Program total $14.73 (run 1 $5.98, run 2 $8.76) against D463's $40 working ceiling."; D473 (2026-11-29T16:25:20.790Z): "Run 3 on the fixed revision c8dab54ca: the format pair passed all but A5 ($3.78); P1 passed both documents ($2.08); P2 passed both ($2.24); P3's short document passed its first round and its fixed glue held, then its final round ended with one line sent to the coder's review because Fable's two reads disagreed on a modifier the answer key accepts either way ($1.77). Decisions-28 D-X-136 reads that shape as a modifier review, not an unnecessary hold, only if a blind check inside the seal confirms all four of its mechanical conditions; the product is not changed." and "Program total $24.60 (run 1 $5.98, run 2 $8.76, run 3 $9.87) of D463's $40 working ceiling; P3's realistic document and the non-GI pair (S1) are expected to add about $3."; D474 (2026-11-29T17:39:31.702Z): "I8, measured at effort high with ICD-10 on (run 3, the GI gate documents): a short note costs $1.48 on average (median $1.46, at most $1.77) and reaches its final codes in 6.2 minutes on average including the doctor's answers round (first round 3.7 minutes); a realistic note $0.75 on average (median $0.62, at most $1.01), final in 2.0 minutes. ICD-10 roughly doubles a first round's cost ($0.64 against $0.34 with it off, the paired format pair). Four documents at a time carry about 1,682 documents a day." and "Spend: the program $27.12 (run 1 $5.98, run 2 $8.76, run 3 $12.39) of D463's $40 working ceiling."; D475 (2026-11-29T19:15:27.527Z): "Measured in run 3 on the two gate documents whose coder asked questions, both with nothing found: the search made the questions reach the doctor about 13 seconds later (median 13.04 s, at most 13.07 s; about 6% of the first pass) and added about $0.10 a document ($0.098). Over runs 1-3 the range was 12 to 21 seconds.", "When something is found (the finder plus the answer checker), there is no measurement: no document in the program had a found answer." and "At this install the search is OFF (the audit agent off, D-X-140), so it adds no delay and no cost on the live site." (A8, not a pair: listed because the judge's owner_told A8 reads it); the rows batch pairs: D470 told run 2's format pair with P1's first round, D471 told P1, P2 and P3's short document together, D473 told run 3's format pair, P1, P2 and P3's short document after that short document had been sent, and S1's cost ($1.90: $1.056640 + $0.847688) and run 3's P3 realistic document's ($0.62, $0.616200) are in no row, only inside D474's run total ($12.39); every send past $20 for the program (run 3 from P1 on) was told in D473 and D474 (D-X-121 (2)); rows D471 and D473 recorded tellings their messages did not carry (a pair's own cost reached the owner only for run 1's two pairs and run 2's format pair; the messages read for it: the session's of 2026-11-29T02:51:56.920Z, 03:19:42.251Z, 10:51:26.771Z, 11:47:23.551Z, 14:52:20.372Z, 16:25:27.322Z and 17:40:56.900Z), and a correcting DECISIONS row records that (rows are never edited: the lead's D-X-149)); every recording of run 3 replayed through the
final tree (Every recording of the paid program's three runs replayed free through the merge commit 04cce3303c02 (D-X-119's one replay, paid_stands' through the merge commit), 2026-11-29 22:39-23:51Z, on a test instance built from it: the image `cpt-studio-test:04cce3303c02` (`sha256:69cbed3bfa68d599...`, testinst/build_image.sh: migration_safety 0006-0028 all safe, the smoke check clean), a NEW empty database `cptg_paid_r3_04cce330` (make_empty_db.py; 43 migrations by that image, the same list as run 3's, `migrate --check` 0), the three pinned ICD-10-CM releases imported as run 3's instance did (icd_import.py: 294,775 rows, FY2027's delta 190/30/4, the read-back ICD10CM_READ_BACK, equal to run 3's import field for field), the web and worker on 127.0.0.1:9942 (checked free) with the coder in REPLAY over one upload's recordings at a time, never a key file or an authorization reference, read back from the web and the worker before and after every replay; 33 uploads and 91 recordings. **Run 3's, the judged run's: 14 of 14 uploads EQUAL** - 39 of 39 requests byte-equal, the statuses, codes and questions of all 17 rounds equal (the format pair's six arms, the answers round on ns-03 included; P1 to P3's six documents, P1 and P3's answers rounds included, P3 short's final round equal to its recording, the round D-X-138's excluded row was read on; S1's neurosurgery and orthopedic documents). **Run 2's: 10 of 11 EQUAL**, 29 of 29 requests byte-equal; its P3 short `sgi3-018136ca` differs in statuses alone: 2 of its 5 diagnosis lines, the two the reader ruled out, which run 2's combine() sent to review under SECTIONS_UNREAD, keep the reader's ruling out on the merge commit - D-X-134's repair (de4ccc79d, in run 3's revision, not in run 2's 0cfce0004), the class fix that stop led to; its CPT lines, codes, questions and requests are run 2's. **Run 1's: 2 of 8 EQUAL** (its flags-off arms, 4 requests byte-equal); its 6 ICD-10 uploads (the format pair's on and checker arms of both documents, and P1's `sgi3-30cb87f4` and `sgi3-88e5df61`) differ because their round-1 reader requests are not the merge commit's - the DX texts changed after run 1 (READER_SYSTEM_DX `193be060...` then, `2f92ae70...` since run 2: D-X-122, D-X-124, D-X-127 and D-X-123's release block) - so no recorded answer is found, nothing is sent and round 1 fails `unavailable`; their 19 recordings are history (D-X-135). Every one of the instance's 104 provider runs is not sent (empty endpoint). The replayed walk's checks equal the recordings' but progress.answering (4 skips in equal replays: the replayed answer step ends between two polls), and bundle.fetched fails on every sealed walk as it did when recorded. Beside it, and not a recording's own setting: AUTO_ANSWER `off`, the installed value (D-X-140 (3)), over four of run 3's `show` recordings (S1's two documents, the format pair's on arm of ns-03 and A5): every reader and checker request byte-equal (8 of 8) and every round's and page's status, code and question equal; only the search's own parts differ - no finder request (3 not made), no found row (the recordings' were not_documented or not_in_document, none accepted), the question's found field empty, the features block.: D-X-119's one replay, paid_stands' through the merge commit, AUTO_ANSWER's reviewed
change having landed: D-X-140 (3)).

**The refutation** (AGENTS.md's mandatory adversarial pass on the clinical generation path; BUILD-PLAN 5.1 and 5.2): each
lane's refutation rounds, run before the integration PR's merge (each lane refuted on its own commits (`git log --first-parent --no-merges a680d837b..<head>`) with the release-3 workflow (lead/cpt-r3-lane-refute.js), lanes C and A the clinical generation path (mandatory), every finding verified independently (decisions-6): round 1 (lead/REFUTE-R1-RESULT.json; F at 9c576108d, R 7ec9dfe64, C 6b31e8148, A 2d7454021, U d2307eada, M 5c045eb21) 18 HIGH, 32 MEDIUM, 14 LOW verified (decisions-7), every one answered in repair round 1 (lead/REPAIR-R1-RESULT.json); round 2 (its refute2) 6 HIGH, 20 MEDIUM, 18 LOW verified (decisions-7), D-X-83 ruling the readers structurally; repair round 2 repaired every HIGH and MEDIUM, then one checker per lane and one focused clinical lens each on lanes A and C (lead/REPAIR-R2-RESULT.json), and repair round 3 closed what they left (lead/REPAIR-R3-RESULT.json); lane A's phase A2 refuted at b76706ce8 (laneA2/REFUTE-R1-FINDINGS.json: 3 HIGH, 11 MEDIUM, 10 LOW as found), repaired in rounds 1 to 3 with a checker after rounds 1 and 2 (laneA2/REPAIR-R1-RESULT.json: 1 MEDIUM left, 2 MEDIUM and 1 LOW new; REPAIR-R2-RESULT.json: 1 MEDIUM left, 1 MEDIUM new; ruled by D-X-94 to D-X-100, decisions-10, -12 and -13), merged at dc3537a21 and, after its repair rounds 1 to 4 (the last two attacked by the integrated pass with the finished diff: D-X-99, D-X-100), again at b2d936342; no HIGH or MEDIUM left in any lane once the integrated pass's second check left none (decisions-18: the code final at 73736b097)), and the integrated pass over the
whole diff with the D358 rule audit (the integrated pass over the whole diff (BUILD-PLAN 5.2) with the D358 rule audit: round 1 at d8d2e0086 (laneINT/REFUTE-INT-R1-FINDINGS.json): L-GUESS and L-COMPLIANCE found nothing across the finished diff and in non-GI workspaces, and elsewhere 2 HIGH, 7 MEDIUM (three of them one item), 3 LOW (decisions-14: D-X-101 to D-X-104); its repair round 1 and checker (laneINT/REPAIR-INT-R1-RESULT.json): ten of the twelve real findings closed, records-0 left MEDIUM and records-1 LOW, 2 MEDIUM and 3 LOW new (decisions-16: D-X-108, D-X-109); its repair round 2 and checker (laneINT/REPAIR-INT-R2-RESULT.json): 7 of 7 closed, severity left none, 2 LOW new, recorded limits (decisions-18: D-X-112) - no HIGH or MEDIUM, the code final at 73736b097. Then each clinical-path change of the paid program, attacked on its finished diff: the DX class fix (laneDX/DX-FIX-RESULT.json, 883344673) 13 real - 2 HIGH, 5 MEDIUM, 6 LOW - repaired at 6c8427119, its checker 1 MEDIUM and 2 LOW new (decisions-24: the first-listed rule by principle, D-X-127); the principle rewrite's focused pass (laneDX/principle/RESULT.json, 2c962a988) 3 real - 1 HIGH, 2 MEDIUM - repaired at 0cfce0004, its checker closing them or narrowing them to LOW, 2 LOW new (decisions-25: D-X-130, its three lows recorded limits); the glue fix (laneCF/RESULT.json, eae4d22ce) 1 HIGH (clinical-0) and 4 LOW, repaired at de4ccc79d and c8dab54ca, its checker closing all five with none new, the reader-unread case ruled and that checker the re-run pass over the repaired diff (decisions-31: D-X-142); AUTO_ANSWER's change to off (2ba08eb7e): its refutation's three findings - 2 MEDIUM, 1 LOW - repaired at 17118e90c (int-prep/REPAIR.md), the checker's attack on 2ba08eb7e..17118e90c the refutation pass, no HIGH or MEDIUM left, its four LOW recorded limits (int-prep/AGENT-OFF-REPAIR-RESULT.json; decisions-31: D-X-141 (3), (4)); the last round of each: no high or medium).

**The revision's reads** (`python3 -I -B /home/claude/cpt-r3-20261126/release/revision_check_r3.py <mode> <a worktree holding
the revision> 04cce3303c025dc825cf7d06dbf56389241164dd`, before this commit, each read-only): lane A's phase A2 in the revision (a2: the lead's
D-X-88 (1); its automatic round's top-level create read since package repair round 2, its guards cited to the suite's
behavioural test of policy P1 since repair round 3) `python3 -I -B /home/claude/cpt-r3-20261126/release/revision_check_r3.py a2 /opt/meddoc-pro/.worktrees/cpt-r3-speed-20261129 04cce3303c025dc825cf7d06dbf56389241164dd` (the lead's read, and again at 2026-11-30T17:00:27Z, exit 0), its six reads: "yes studio/jobs.py PURPOSES holds the answer purposes (answer_finder and answer_checker: R3-11, D-F-14): ('coding_reader', 'coding_checker', 'answer_finder', 'answer_checker')"; "yes DECIDING_PURPOSES is the coder's two (coding_reader, coding_checker): ('coding_reader', 'coding_checker')"; "yes CODE_STALE_SECONDS is 5400 (R3-11: a round of four sends): 5400"; "yes the code job reaches the answer step: _code, through the functions it calls, calls finder_request, checker_request and found_rows (R3-11): ['finder_request', 'checker_request', 'found_rows'] through 70 function(s)"; "yes the code job reaches the automatic round: _code, through the functions it calls, calls _queue_automatic_round, which holds at its top level a create with automatic_from set that it returns, no top-level return or raise before it; its guards are not read (R3-12; the suite's behavioural test of policy P1: tests/test_answer_step.py AutomaticRoundTests.test_every_question_found_starts_exactly_one_automatic_round): reached from _code; a round made with automatic_from and returned"; "yes ops/install.py: undo_hazards and CLOSE_STAGES settle every run of jobs.PURPOSES (at least 4 filters on it, none on DECIDING_PURPOSES): 5 on PURPOSES, 0 on DECIDING_PURPOSES"; its last line A2 IN THE REVISION; icd10cm's six arguments through the
revision's own parse_args, act_r3.sh's own form check of each time (since repair round 2) and the archives at their
pins (icd10cm: package review round 1, scripts-0) `python3 -I -B /home/claude/cpt-r3-20261126/release/revision_check_r3.py icd10cm /opt/meddoc-pro/.worktrees/cpt-r3-speed-20261129 04cce3303c025dc825cf7d06dbf56389241164dd` on act_r3.sh with its three times filled from the download receipts (act_r3.sh 042895a421a3ee81; the lead's read, and again at 2026-11-30T17:00:31Z, exit 0), its lines: "act_r3.sh's six arguments (/home/claude/cpt-r3-20261126/release/act_r3.sh): FY2026-October /home/claude/cpt-r3-20261126/release/icd10cm/FY2026-October.zip at 2026-11-30T00:28:06+00:00; FY2026-April /home/claude/cpt-r3-20261126/release/icd10cm/FY2026-April.zip at 2026-11-30T00:28:07+00:00; FY2027 /home/claude/cpt-r3-20261126/release/icd10cm/FY2027.zip at 2026-11-30T00:28:08+00:00"; "yes FY2026-October's time in act_r3.sh's own form (^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?(Z|[+-][0-9]{2}:[0-9]{2})$): 2026-11-30T00:28:06+00:00"; "yes FY2026-April's time in act_r3.sh's own form (^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?(Z|[+-][0-9]{2}:[0-9]{2})$): 2026-11-30T00:28:07+00:00"; "yes FY2027's time in act_r3.sh's own form (^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?(Z|[+-][0-9]{2}:[0-9]{2})$): 2026-11-30T00:28:08+00:00"; "the revision's own argument check, install.parse_args on the six as act_r3.sh passes them: accepted"; "yes FY2026-April: 2242530 bytes, sha256 4fd9d8b37f02ab42 (pinned 2242530, 4fd9d8b37f02ab42)"; "yes FY2026-October: 2198159 bytes, sha256 a852eb91b3344ae3 (pinned 2198159, a852eb91b3344ae3)"; "yes FY2027: 2192779 bytes, sha256 93e3ad6004badf47 (pinned 2192779, 93e3ad6004badf47)"; its last line ICD10CM ARGUMENTS OK; then `bash -n /home/claude/cpt-r3-20261126/release/act_r3.sh` exit 0 and `python3 -I -B /home/claude/cpt-r3-20261126/release/sim/sim_act_r3.py /home/claude/cpt-r3-20261126/release/act_r3.sh` on a new folder with `--only happy icd10cm`, 82 of 82 (runbook item 8; the lead's read, run again at 2026-11-30T17:46Z with its output kept: /home/claude/cpt-r3-20261126/repair4/sim-fill/run2.out); the rulings (rulings: truth-1; the archive read
at a docs-only commit holding the revision when a ruling is recorded after the merge, since repair round 2, its
docs-only check with --no-renames since repair round 3) under Authority.

**The rehearsal on the test instance** (9.1 step 2; /home/claude/cpt-r3-20261126/release/rehearsal_r3.sh, synthetic data
only, release 2's own rehearsal result taken first: D-X-78 (g) - On the merge commit, from a fresh folder (runbook item 2): the third run, /home/claude/cpt-r2-20261125/rehearsal-3/RESULT.md (2026-11-28, 09:15:01Z to 09:33:31Z; B_REV 2008ffddc946be142e8b856b4003e4c4959b1dd7, its cpt-studio tree a680d837b's; the package as run the finalization's list, 52 of 52): every automated step exited 0 and every gate the second run passed passed again - the build (B's image cpt-r2-test:2008ffddc946, its 11 filesystem layers equal to a680d837b's image's), forward's migrate one attempt applying exactly 0019 to 0021 and its health loop 300 of 300 read whole, step 9 by the load loop (0 answers 429 at 101 and at 5000 documents; 8 re-opens answered 304 = 8 new web 304 lines = 8 new member.inline rows; memory.peak 314,519,552 bytes, 299.9 MiB), step 13's reads on B's web (the 7 declared deltas each expected, the 82 other differences step 9's bench data, release 2's reads all passed, the audit listing now in its designed G4 form), back and again each 300 of 300, and teardown's label check printing nothing (09:33:23Z and 09:33:31Z; nothing again at 10:08:13Z, after the re-run below); G1, G2 and G4 recur by the rehearsal's own design or input, named and not judged, G3 and G5 as figures (CODING_PAUSE_0 4.4 s), and M2 is recorded (the bench files name a680d837b, the request mix's source). Its step 6, the corpus, read no package (M1: the packages 0600 under umask 077, the converter's uid 10150 read none, so its gate passed on nothing) and was the run's stop; the lead repaired rehearsal_r2.sh (every package made readable, and a run with a PermissionError or no PDF refused: f9254ca5d6e683fb, the earlier f5683e5c0b4e7392 kept as lead/rehearsal_r2.sh.before-m1) and ran step 6 alone again in that folder, 09:40:29Z to 10:06:52Z: every package readable, no PermissionError, 769 PDFs, its gate line "accepted shapes losing a token: 0" and no refusal (logs/steps/step-06-corpus-rerun.out; CORPUS_74). Not rehearsed, and none of them a pass: step 5 (RH-3), bench.cjs's browser flows (RH-4), the pause with a held document (RH-5) and the replacement of a running release-1 converter (G2). Read first by release 3's rehearsal (rehearsal-r3-1/RESULT.md, its section RELEASE2_REHEARSAL_TAKEN), release 2's findings carried: M1 not exercised (the corpus is not in release 3's order; the Word path byte-identical to a680d837b's at the head - document.py, docx_package.py and converter_server.py each equal at both revisions - so release 2's CORPUS_74 stands); G1 recurs (F3); G2 recurs (F4); G3 recurs, 4.7 s (F5); G4 not exercised (no declared baseline and no audit listing read there); G5 not exercised (the post-check's process reads not run there); M2 recurs (F8)): /home/claude/cpt-r3-20261126/rehearsal-r3-1/RESULT.md (sha256 c7b192a189035d4e8359a4980ed62d48fd78ff9c5143da774a70c4f7e11ae1d3), the first run, 2026-11-29 21:07:09Z to 21:22:15Z, on the integration PR's head 90c4a1b2ab1a0acedde66727caea006faa301d7e (R3_REV) with release 2's 2008ffddc946be142e8b856b4003e4c4959b1dd7 (R2_REV), from a fresh folder, its steps one at a time in REHEARSAL.md's order (its copy of rehearsal_r3.sh equal to the package's 7c3ad9b55622da5d in every executable line but the icd10cm step's source folder, finding F1, as RESULT.md records: the lead's D-X-146 (7) and D-X-147 (1)): every automated step exited 0 and every gate passed - 14 GATE lines, none failed, the 8 icd10cm gates and X4's among them; forward's migrate one attempt applying exactly 0022 to 0028; 0 answers 429 at 101 and at 5,000 documents; etag 8 = +8 = +8; the web's memory.peak under 768 MiB; every health loop 300 of 300 read whole - and each step's own refusal checks passed; step 13 by hand, before back: D-X-93's window, the post-check's own two statements byte for byte, its positive control first (a synthetic round given an ICD-10 field inside the window, in a transaction rolled back: window_rounds 1, that round alone), then the clean window: window_rounds 0, no round; baseline_r3.sh's release-3 SQL after forward: R3_INDEXES_AFTER 22, r3_indexes_invalid 0; X6 by hand (release 2's own dispose, in release 2's image on the release-3 database, its switch state set in the one-shot as --phase manage sets it, no file in scope: F9) refused cleanly, the transaction rolled back, nothing deleted; X7 by hand (the installer's CODING_MADE read, not the holds page: F10) found_resting [], its non-empty case not rehearsed; teardown's label check printed nothing; its findings F1 to F12, no release-3 defect seen, ruled by the lead's D-X-147 (F1 the order recorded for the next release's package; F2 the rehearsal database at 510,070,784 of its 536,870,912 bytes, its data on a tmpfs, accepted with the live reading as the gate, that reading made by hand before window step a and after step g: the lead's D-X-162 (5); F3 to F5 release 2's G1 to G3, standing; F6 to F12 records); not rehearsed, and none of them a pass (RESULT.md): bench.cjs's browser flows (RH-4), the coding pause with a document in progress (CODING_PAUSE_1, RH-5), the suites inside the image (RH-3: SUITE_RESULT, on the merge commit after this teardown), the Word corpus on LibreOffice 7.4 (release 2's CORPUS_74 standing for the byte-identical Word path), the installer's own switch-back phase (install.main's B2 to B9, and with it put_back_states for the close's relabel list), phase_icd10cm itself (its pieces rehearsed, not its own checks of the archives' paths and times, its receipt or its stop on a partial import), the replacement of a running earlier converter (G2), a member's Retry or Resume in release 2 coding X4's round (the coder disabled), and step 13's reads beyond the two named (G4 and G5 not exercised); on the merge commit
- run on the integration PR's head 90c4a1b2a with release 2's 2008ffddc946 beside it, and standing for the merge commit
only when `git diff --quiet 90c4a1b2a <the merge commit> -- cpt-studio scripts` exits 0 (the merge commit carries
exactly the rehearsed code), else run again on the merge commit (the lead's D-X-144) -
the run on the integration PR's head stands for the merge commit: `git diff --quiet 90c4a1b2ab1a0acedde66727caea006faa301d7e 04cce3303c025dc825cf7d06dbf56389241164dd -- cpt-studio scripts` exits 0 (read 2026-11-29 by the paid-stands run, /home/claude/cpt-r3-20261126/stands/PAID-TO-REVISION.md's F17, and again at 2026-11-30T17:14:19Z in /opt/meddoc-pro/.worktrees/cpt-r3-speed-20261129; the two commits' trees one, 150b30268a6d933af05b8b47543951d9ca57d947): the merge commit carries exactly the rehearsed code, so REHEARSAL_RESULT's run, /home/claude/cpt-r3-20261126/rehearsal-r3-1/RESULT.md, is this value, and no second run was made (the lead's D-X-144). The icd10cm step, through the installer's own pieces of phase_icd10cm - each archive copied
into the files volume by its own body and imported from it read-only, within its own 600 s and 120 s, each step timed
(a step past half its limit fails) and the one-shot's memory.peak read (package repair round 2) - 8 GATE PASS, 0 GATE FAIL (harness/logs/rh.log, 21:11:28Z to 21:12:29Z): three copies into the files volume by the installer's own body, each 0.5 s of its 60 s, and imports from it read-only - FY2026-October rows 98,186, written 98,186, 15.9 s of 600 s, memory.peak 244,695,040 bytes; FY2026-April written 98,186, delta 0/0/0, 15.6 s, 245,366,784; FY2027 written 98,403, delta added 190, removed 30 (15 deleted, 15 now headers), revised 4, 15.9 s, 245,317,632 -; three reruns writing nothing (written 0, already_loaded: 7.1 s, 7.3 s and 7.3 s; memory.peak 204,607,488, 207,077,376 and 222,937,088); the read-back, the five dates each selecting the pinned release (2025-09-30 none, 2025-10-01 FY2026-October, 2026-04-01 FY2026-April, 2026-10-01 FY2027, 2027-10-01 none), 2.7 s of 120 s, memory.peak 64,704,512; the counts (releases, rows, valid, reference.icd10cm_imported) = (3, 294,775, 224,317, 3), as expected; every step well inside half its limit;
X4 inside the switch-back, judged on the lines its close added - its round failed when coded with an ICD-10 mode
(the lead's D-X-102: release 2 offers Retry), cancelled when coded with ICD-10 off, since package repair round 3 -
GATE PASS X4 (step 11, inside back, 21:18:42Z to 21:19:05Z): release 3's own close (CLOSE_STAGES, run in release 3's image as B4 runs it, since forward's start) answered closed 1, kinds ['code'], encounters 1; rounds cancelled 0, failed 1; runs_unknown 0, runs_not_sent 0; hazards {}; icd10_failed 1 (41cd9032-6028-4485-be94-32490e34b254, a synthetic round); the newest encounter's round, code job and ICD-10 mode read ['failed', 'failed', 'on'], and x4_verdict, judged on the lines this close added alone, passed - the lead's D-X-102 shape, release 2 offering Retry, never Resume; its one round coded with ICD-10 on; D-X-93's window query, the post-check's own statements, run by hand in step 13 on the rehearsal's
database with a positive control first (a synthetic round listed, then the clean window none: package repair round 3),
in REHEARSAL_RESULT; the switch
back and the second switch forward ran each on the revision's own image - back on release 2's (cpt-r3-test:2008ffddc946) web and worker, release 3's converter kept; again on release 3's (cpt-r3-test:90c4a1b2ab1a) - each health loop 300 of 300 answered 200, read whole; run by the harness's parts by hand with the revisions' own service_args, not by the installer's switch-back phase (install.main's B2 to B9 and put_back_states not run); the web's memory.peak 319,021,056 bytes (304.2 MiB), release 3's web after the office model's load loop (read 21:16:11Z), under the 768 MiB gate (D-R2-17) and its 1 GiB limit; the coding
pause with no document in progress 4.7 s (harness time, not the installer's S2 to S4: F5, release 2's rehearsal G3), with one not rehearsed (no tooling holds a document); the image builds cache warm: release 2's docker build 3.6 s (its whole build step 12.4 s), release 3's 3.3 s (its step 11.1 s); uncached not measured (RH-6).
Not rehearsed, and said so (REHEARSAL.md, its every item): X6 and X7 by the harness itself (each ran by hand in step 13 and held, in REHEARSAL_RESULT, within F9's and F10's
limits: What is not claimed; and the free table's F11); a member's Retry or
Resume coding X4's round in release 2 (the rehearsal's coder is disabled); the coding pause with a document in progress
(CODING_PAUSE_1); bench.cjs's browser flows; the suites inside the image; the Word corpus on LibreOffice 7.4 (not in
`all`: release 2's CORPUS_74 stands for the Word path's code, byte-identical since a680d837b, and not for a LibreOffice
build: the image installs bookworm's LibreOffice 7.4.7 unpinned, from the index of the day its apt layer is built; its
receipt line names no Debian revision; and CORPUS_74 ran on release 2's rehearsal image, whose apt layer is not the one
release 2's install rebuilt after that day's builder prune, 4:7.4.7-1+deb12u14: package review of 2026-11-30,
safety-3); and the installer's own switch-back phase (B2 to B9: back and again are the
harness's parts by hand), so install.py's switch-back refusals, its B4 step but for X4's close (CLOSE_STAGES, as B4 runs it), its B7 close and coding_note's
own note (X7 ran its CODING_MADE read) are not rehearsed;
nor the replacement of a running converter (the stage starts no release-2 converter, so forward started release 3's from
nothing: F4, release 2's rehearsal G2, standing as release 2 recorded it, the lead's D-X-147 (3); phase_converter and
every helper it calls are byte-identical to release 2's, whose install ran its `replaced` path on 2026-11-28 at
16:28:16Z: package review of 2026-11-30, round 3, truth-0);
nor phase_icd10cm itself (its pieces are: its own checks of the archives' paths and times, its receipt and its
partial-import stop are not).

**The release package's own tests** (/home/claude/cpt-r3-20261126/release/TESTS.md): TESTS.md's counts on the package as it stands (/home/claude/cpt-r3-20261126/release/TESTS.md, its sections for repair rounds 9 to 11; every run through a one-lock runner under nice 10 and ulimit -v, its start, end, load and free space recorded; no script moved in round 11): act_r3.sh's simulator, sim/sim_act_r3.py, 298 of 298 scenarios, and act_r3.sh's 99 mutants, 99 of 99 applied and caught, control 298 of 298 (round 9, act_r3.sh 8760f47f71a0d70a; round 10's DRY 99 of 99 anchors); on act_r3.sh with runbook item 8's three times filled (042895a421a3ee81), `bash -n` exit 0 and `sim_act_r3.py --only happy icd10cm` 82 of 82 (the lead's read); the read scripts' stub tests - round 9: baseline_r3.sh 52 of 52, pre_app_r3.sh 66 of 66, post_check_r3.sh 168 of 168 and its log readers 83 of 83, live_check_r3.py 42 of 42, access_report_r3.sh 83 of 83, baseline_compare_r3.py and baseline_diff_r3.sh 80 of 80 each, revision_check_r3.py 51 of 51; round 10: tests/t_walk_b.py for walk_check_r3.sh, paid_stands_r3.sh and held_check_r3.sh 50 of 50, its positive control 48 of 50 on the two scripts as they were before the round - and their mutants (round 9: 268 of 268 applied and caught, every original's sha256 unchanged; round 10, the two changed scripts' and walk_check_r3.sh's, from copies whose only change is the runner's disk floor: B01 to B14, H01 and H02, W01 to W09, 25 of 25 caught; 270 anchors exactly once); the documents' checks, tests/t_docs.py, 203 of 203, and their mutants, tests/doc_mutants.py, 589 of 589 applied, caught and restored by sha256, the release's files unchanged (round 11, 16:38:22Z to 16:39:35Z; its positive control 176 of 203 on the documents before the round, exactly the 16 new and 11 re-made checks failing; the 85 re-anchored and new mutants run apart, each new one failing its own decision's check); tests/t_rehearsal.py 40 of 40 (round 11) and rehearsal_r3.sh's 23 mutants, 23 of 23 caught (round 9); tests/t_set_aside.py 10 of 10 (round 11); rehearsal-bench/t_rehearsal_bench.py 17 of 17, without --chromium (round 9); `bash -n` on every *.sh, 11 of 11, and every *.py compiled, 24 of 24 (round 10); the package's 61 files equal by sha256 before round 11's last runs and after them. Not run whole since round 9: the read scripts' battery - round 10 left every battery to run again whole before the declaration's commit once the lead had made room on the disk, and round 11 recorded this one as still owed (RUNBOOK-r3.md item 3); of its scripts only paid_stands_r3.sh and held_check_r3.sh moved since, and their mutants ran in round 10; before this commit the lead ran the read scripts' own tests whole for the scripts the battery's last whole run did not reach: tests/t_revision_check.py 51 of 51 and tests/t_walk_b.py 50 of 50, held_check_r3.sh's cases among them (2026-11-30T17:45Z, /home/claude/cpt-r3-20261126/repair4/targeted/). **The package's
review** (four lenses - truth, scripts, safety, owner - and a re-test per finding, until a round finds no high or
medium: D420, BUILD-PLAN 5.6): four lenses each round - truth, scripts, safety, owner - and every finding re-tested by its own verifier, the lead deciding each finding (D420): package review round 1 (2026-11-28, R3-PKG-R1-RESULT.json) 9 real - 6 MEDIUM, 3 LOW - and 3 not real, repaired in repair round 1 under decisions-8 and -9; its check 4 MEDIUM and 7 LOW new, repaired in round 2 under decisions-10 to -12; its check 1 MEDIUM and 5 LOW, repaired in round 3 under decisions-15 to -19; its check 4 LOW, repaired in round 4 under decisions-20, with no separate checker; rounds 5 to 7 carried decisions-21 to -33 into the package, repair only (PKG-REPAIR-R1.md to -R5.md, pkg-r6/PKG-REPAIR-R6.md, pkg-r7/PKG-REPAIR-R7.md); then the package review of 2026-11-30 (wf_7b821403-60b), three rounds: round 1, 36 real - 19 medium, 17 low, none high, as the verifiers graded them - repaired in round 8 (review-r1/REPAIR.md); round 2, 23 real - 8 medium, 15 low, none high - repaired in round 9 (review-r2/REPAIR.md); round 3, 20 real - 1 high (the disk, r3-safety-0), 5 medium, 14 low - repaired in round 10 (review-r3/REPAIR.md), what it left decided by the lead's decisions-34 (D-X-148 to D-X-163) and carried into the documents by round 11 (repair4/REPAIR4.md), no script moving. No round found no high or medium: the review ended with last_round_clean false (decisions-34), round 3's high and five mediums repaired in round 10 or decided by the lead, none re-tested by a later round; no review round ran after round 11, by the lead's decision (/home/claude/cpt-r2-20261125/lead/STATE.md, 2026-11-30T15:51:00Z: "no review round after (lead's decision)"; told to the owner at 2026-11-30T15:23:23.180Z: "I'm **skipping another review round**"), so the "one focused check of those edits" decisions-34's What happens next names did not run.

## Baseline (read-only, `2026-11-30T17:42:53Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r3.sh are binding)

Read with these commands, all read-only (SELECT and SHOW only, in a read-only transaction, through the database
container's own psql; the container's own cgroup files and docker inspect; counts, names, states and ages only, never a
document, response, quote or credential):

    (umask 077; bash /home/claude/cpt-r3-20261126/release/baseline_r3.sh > /home/claude/cpt-r3-20261126/release/declared-baseline-20261130.txt)
    ( cd /opt/meddoc-pro/.worktrees/cpt-r3-docs-20261130 && bash scripts/check-cotenants.sh )
    docker ps -a --filter label=org.quillmd.cpt-studio=1 --format '{{.Names}} {{.Image}} {{.Status}} {{.Ports}}'
    docker image inspect cpt-studio:2008ffddc946 --format '{{.Id}} {{index .Config.Labels "org.opencontainers.image.revision"}}'
    sha256sum /etc/nginx/sites-available/quillmd /etc/nginx/sites-available/quillmd-cpt; readlink /etc/nginx/sites-enabled/quillmd-cpt
    the certificate names served for admin.quillmd.com, cpt.quillmd.com and app.quillmd.com (openssl s_client against 127.0.0.1:443, as post_check_r3.sh reads them)

baseline_r3.sh is release 2's baseline_r2.sh unchanged (release 1's baseline_r1.sh, baseline_i.sh and live_baseline_j.sh
beneath it, each run only at its full sha256) plus release 3's rows: table_rows and table_bytes of studio_codinganswer
and studio_user (section 6's four tables with release 2's studio_codinground and studio_providerrun rows), one `r3_table
<name> absent|<count>` row for each of release 3's six tables (the ICD tables studio_diagnosisrelease and
studio_diagnosiscode, and studio_foundanswer, studio_foundansweraction, studio_answerhold, studio_answerholdrelease: 9.2,
absent before app), one `r3_column` row for each of the six columns 0023, 0024 and 0027 add, one `index <name> <state>`
row for each of the two named indexes (icd10cm_code_prefix, studio_run_round3), and r3_indexes and r3_indexes_invalid
(every index on release 3's tables and new key columns, and how many are not valid).

**The rows set aside** by every comparison of this declaration (baseline_compare_r3.py, which pre_app_r3.sh and
baseline_diff_r3.sh run, and post_check_r3.sh), because ordinary use and the daily maintenance move them by themselves
- the list judged again for release 3 (BUILD-PLAN 5.6) and found release 2's word for word: live runs release 2, whose
ordinary use and maintenance write the same tables release 1's did - read_at, last_audit (the newest audit event's
row), login_attempts, sessions, r1_table studio_accessrecord, r1_table studio_accessrecordrepeat, r1_table
studio_ratewindow, r1_table studio_sessionaccountlink, r1_table studio_securityevent, table_rows studio_accessrecord,
every table_bytes row (studio_codinganswer's and studio_user's among them), last_maintenance_daily,
last_maintenance_weekly, web_db_connections and web_db_connection_ages. Each is still read, and kept in that run's
reading file (baseline_diff_r3.sh's baseline-r3-before-preflight-<stamp>.txt and pre_app_r3.sh's
baseline-r3-pre-app-<stamp>.txt, each named with its sha256 in its output; post_check_r3.sh's baseline-r3-after-<stamp>.txt);
section 6's four tables are held to the 100-times rule before app (studio_codinground, studio_providerrun,
studio_codinganswer, studio_user), every security event since the Baseline reading is read by name after app (any but
the scheduled maintenance's and the three ICD-10-CM imports a finding), and the web's connections are gated before app
as release 2's web holds them (D-X-78 (a) with the margin the lead confirmed, D-X-85: at most 4, none older than the web
container, none older than 3,600 s by more
than 900 s - PACKAGE-NOTES.md R3-N5) and after it (in its first hour exactly 4; after it at most 4, none older than the
web). table_rows studio_user is compared exactly (an account made or removed is a stop, as release 2's account rows are).

**The coding rows** (release 2's ruling Q7, D-R2-53; D-X-78 (c): a code job queued or running is a wait, never a declared
pause): the rows a member's coding moves - a retry or answers to the coder's questions, the round they start, its code
job and its two sends. They are: the totals jobs, provider_runs, provider_runs_sent, audit_events, studio_codinground,
studio_codinganswer, encounters_coded, table_rows studio_codinground, table_rows studio_providerrun and table_rows
studio_codinganswer; the gate rows jobs_active, jobs_code_active and runs_reserved_or_sending; the per-state rows job
code, jobs_code and encounter_state; the coding runs' rows (run, run_participant and runs_coding of the purposes
coding_reader and coding_checker: release 2's web sends no answer run, so an answer_finder or answer_checker row before
app is not a coding row); and the audit events of the coding path, audit_event answers.recorded, coding.round_queued,
coding.round_done, coding.round_failed, provider.sending, provider.finished, provider.counting and provider.count_failed.
Between the Baseline reading and pre_app_r3.sh they may differ only as a finished coding moves them
(baseline_compare_r3.py): no job queued or running and no send in flight (else a wait: a preflight and pre_app_r3.sh
again, each under the same new TAG, once it has ended and the window is quiet: release 2's ruling R3P-4), nothing
removed, every total equal to the sum of its parts (only code jobs and coding sends added; job code and jobs_code alike;
the rounds and coding.round_queued alike; the answers with answers.recorded; the two views of the rounds, the runs and
the answers alike; the encounter states adding up to the unchanged encounters, and moving, as the encounters coded do,
only with a round or a code job; each code job added with its round; no row of an ended job or send falling); each moved
row is named in the pre-app log, and post_check_r3.sh and app's counts are then judged against the reading that run
kept. A decision, an export, an upload, a stop or a resume, a reconcile, a hold, any other job kind, run purpose or audit
event is not a coding row.
Every other row is compared exactly.
<!-- The block below: baseline_r3.sh's output exactly, each line indented four spaces, from its read_at line up to the
co-tenants reading (pre_app_r3.sh, baseline_diff_r3.sh and post_check_r3.sh extract that span with awk and diff it with
the declared baseline file). Expected: studio_migrations 21, studio_migration_last 0021_r2_round_sweep, release 2's five
index rows valid, release 3's six tables absent, its six columns absent, its two index rows absent, r3_indexes 0 and
r3_indexes_invalid 0, encounters_round_state_outside_eight 0, jobs_code_active 0, web_db_connections at most 4, a
last_audit row holding a time (post_check_r3.sh's audit listing takes its since from it, and RUNBOOK-r3.md item 9 stops
without one: release 2's rehearsal G4); containers cpt-studio-web (127.0.0.1:9151->8000/tcp, healthy) and
cpt-studio-worker of release 2's image, cpt-studio-converter of the same image, cpt-studio-db postgres:17.11-alpine on
127.0.0.1:55451; quillmd-cpt release 2's stage for 9151. -->

    read_at 2026-11-30T17:42:53Z
    transaction_read_only on
    encounters 102
    revisions 103
    source_files 96
    contexts 106
    routing_runs 116
    provider_runs 313
    provider_runs_sent 277
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 1551
    reports 209
    jobs 666
    jobs_active 0
    users 11
    memberships 9
    workspaces 3
    login_attempts 175
    reference_sources 2
    reference_facts 34665
    studio_migrations 21
    studio_migration_last 0021_r2_round_sweep
    studio_providerexchange 264
    studio_toolcall 173
    studio_findingconfirmation 0
    studio_passagesource 3
    studio_referencepassage 62
    studio_memberanswer 29
    studio_memberanswerrevocation 6
    studio_operatorgrant 2
    studio_operatorrevocation 1
    studio_workerbeat 1
    column studio_clarification.answer_id present
    column studio_decision.modifiers present
    column studio_encounter.client_key present
    column studio_encountercontext.document_date present
    column studio_memberanswer.question present
    column studio_reportartifact.audience present
    member_answers_standing 23
    member_answers_by_value cannot_confirm 17
    member_answers_by_value not_documented 12
    run_participant anthropic appraisal succeeded 4
    run_participant anthropic coding_checker succeeded 13
    run_participant anthropic coding_reader succeeded 13
    run_participant anthropic interpretation succeeded 3
    run_participant astra independent failed 2
    run_participant astra independent not_sent 1
    run_participant astra independent succeeded 44
    run_participant astra peer_review succeeded 46
    run_participant fable independent succeeded 45
    run_participant fable peer_review failed 1
    run_participant fable peer_review succeeded 41
    credits_sum 4.452079999999999826
    usage_keys anthropic cache_creation,cache_creation_input_tokens,cache_read_input_tokens,fallback_credit,inference_geo,input_tokens,iterations,output_tokens,output_tokens_details,server_tool_use,service_tier,speed
    usage_keys astra input_tokens,input_tokens_details,output_tokens,output_tokens_details,total_tokens
    usage_keys corti creditsConsumed
    usage_keys fable cache_creation,cache_creation_input_tokens,cache_read_input_tokens,inference_geo,input_tokens,output_tokens,output_tokens_details,service_tier,speed
    encounter_state awaiting_answer 6
    encounter_state extraction_failed 1
    encounter_state needs_clarification 47
    encounter_state no_codes 4
    encounter_state ready 3
    encounter_state ready_for_review 8
    encounter_state reviewed 33
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 13
    run anthropic coding_reader succeeded t f 13
    run anthropic interpretation succeeded t f 3
    run astra independent failed t f 2
    run astra independent not_sent f f 1
    run astra independent succeeded f t 7
    run astra independent succeeded t f 37
    run astra peer_review succeeded f t 2
    run astra peer_review succeeded t f 44
    run corti primary not_sent f f 4
    run corti primary succeeded f t 13
    run corti primary succeeded t f 81
    run corti second_review succeeded t f 2
    run fable independent succeeded f t 7
    run fable independent succeeded t f 38
    run fable peer_review failed t f 1
    run fable peer_review succeeded f t 2
    run fable peer_review succeeded t f 39
    job analyze succeeded 89
    job appraise succeeded 3
    job assess succeeded 186
    job astra cancelled 3
    job astra succeeded 45
    job astra_peer succeeded 46
    job code succeeded 13
    job extract succeeded 90
    job fable cancelled 4
    job fable succeeded 45
    job fable_peer cancelled 1
    job fable_peer succeeded 41
    job interpret succeeded 3
    job predict succeeded 94
    job question succeeded 1
    job review2 succeeded 2
    runs_unreconciled_unknown 0
    runs_reserved_or_sending 0
    last_audit member.password_changed 2026-11-30T06:50:26Z 39148
    account demo-reviewer human t reviewer t
    account kasra human t owner t
    account ops-agent agent t  
    account owner human t owner t
    account owner-neuro human t owner t
    account owner-ortho human t owner t
    account platform-operator human t  
    account ramtin human t owner t
    account review-agent agent t reviewer t
    account review-agent-neuro agent t reviewer t
    account review-agent-ortho agent t reviewer t
    reference_source cms-mue-practitioner-2026q4 cms-mue-practitioner 2026-Q4 15212 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-pfs-rvu26d cms-pfs RVU26D 19453 40a09bcd128dd18569a0a01e4fc4cffe
    assessments_by_engine cpt-studio-events@3 6
    assessments_by_engine cpt-studio-validation@10 57
    assessments_by_engine cpt-studio-validation@3 12
    assessments_by_engine cpt-studio-validation@4 46
    assessments_by_engine cpt-studio-validation@5 13
    assessments_by_engine cpt-studio-validation@6 15
    assessments_by_engine cpt-studio-validation@7 8
    assessments_by_engine cpt-studio-validation@8 6
    assessments_by_engine cpt-studio-validation@9 23
    contexts_by_version gemini-context@2 3
    contexts_by_version gi-context@1 12
    contexts_by_version gi-context@2 26
    contexts_by_version gi-context@3 19
    contexts_by_version gi-context@4 35
    contexts_by_version gi-context@5 11
    current_context_by_version gemini-context@2 3
    current_context_by_version gi-context@1 12
    current_context_by_version gi-context@2 24
    current_context_by_version gi-context@3 7
    current_context_by_version gi-context@4 31
    current_context_by_version gi-context@5 11
    current_context_by_version none 14
    routing_by_version gemini-routing@2 3
    routing_by_version gi-routing@10 11
    routing_by_version gi-routing@11 8
    routing_by_version gi-routing@12 11
    routing_by_version gi-routing@3 12
    routing_by_version gi-routing@4 38
    routing_by_version gi-routing@5 7
    routing_by_version gi-routing@6 7
    routing_by_version gi-routing@7 7
    routing_by_version gi-routing@9 12
    studio_eventinventory 3
    studio_interpreterhold 0
    studio_interpreterholdrelease 0
    studio_providerhold 0
    studio_providerholdrelease 0
    column studio_assessment.event_inventory_id present
    column studio_assessment.interpretation present
    column studio_encountercontext.earlier_assessment_id present
    column studio_encountercontext.event_inventory_id present
    column studio_eventinventory.appraisal_run_id present
    jobs_reading appraise succeeded 3
    jobs_reading interpret succeeded 3
    jobs_reading question succeeded 1
    runs_interpreter anthropic appraisal 4
    runs_interpreter anthropic interpretation 3
    assessments_new_path 6
    contexts_new_path 3
    decisions_on_current_assessments approve 52 32
    decisions_on_current_assessments reinstate 1 1
    decisions_on_current_assessments reject 6 6
    decisions_on_current_assessments revoke 2 1
    studio_codinground 13
    studio_codinganswer 0
    studio_codedecision 20
    studio_exportartifact 15
    jobs_code succeeded 13
    runs_coding coding_checker succeeded 13
    runs_coding coding_reader succeeded 13
    interpreter_holds_standing 0
    categories 3
    category gastroenterology gi-profiles@3 present
    category neurosurgery fable-coding@1 present
    category orthopedic-surgery fable-coding@1 present
    workspace gastroenterology Gastroenterology present
    workspace neurosurgery Neurosurgery present
    workspace orthopedic-surgery Orthopedic_Surgery present
    member demo-reviewer gastroenterology Gastroenterology reviewer t
    member kasra gastroenterology Gastroenterology owner t
    member owner gastroenterology Gastroenterology owner t
    member owner-neuro neurosurgery Neurosurgery owner t
    member owner-ortho orthopedic-surgery Orthopedic_Surgery owner t
    member ramtin gastroenterology Gastroenterology owner t
    member review-agent gastroenterology Gastroenterology reviewer t
    member review-agent-neuro neurosurgery Neurosurgery reviewer t
    member review-agent-ortho orthopedic-surgery Orthopedic_Surgery reviewer t
    password_hashes_digest eb7fa18956cd8d828d6bf635f8277867debc125cbf0911f339f09844151aa8cf
    operator_grant ops-agent ended
    operator_grant platform-operator standing
    audit_event account.provisioned 7
    audit_event assessment.created 186
    audit_event assessment.recompute_queued 12
    audit_event assessment.refreshed 20
    audit_event coding.round_done 13
    audit_event coding.round_queued 13
    audit_event context.changed 17
    audit_event decision.recorded 83
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 102
    audit_event export.created 15
    audit_event member.password_changed 2
    audit_event operator.member_added 2
    audit_event operator.password_reset 2
    audit_event operator.viewed 134
    audit_event pipeline.resumed 8
    audit_event pipeline.stopped 8
    audit_event provider.counting 2
    audit_event provider.finished 277
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 277
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    sessions 3
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 110
    r1_table studio_accessrecordrepeat 8
    r1_table studio_securityevent 19
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 40
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 3
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870912 shm 134217728
    encounters_coded 13
    encounters_round_state_outside_eight 0
    jobs_code_active 0
    table_rows studio_encounter 102
    table_rows studio_providerrun 313
    table_rows studio_codinground 13
    table_rows studio_accessrecord 110
    table_bytes studio_encounter 229376
    table_bytes studio_providerrun 8822784
    table_bytes studio_codinground 352256
    table_bytes studio_accessrecord 319488
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-11-29T19:05:50Z
    last_maintenance_weekly 2026-11-25T19:04:14Z
    web_db_connections 4
    web_db_connection_ages 3360,2205,2114,1962
    table_rows studio_codinganswer 0
    table_rows studio_user 11
    table_bytes studio_codinganswer 40960
    table_bytes studio_user 65536
    r3_table studio_diagnosisrelease absent
    r3_table studio_diagnosiscode absent
    r3_table studio_foundanswer absent
    r3_table studio_foundansweraction absent
    r3_table studio_answerhold absent
    r3_table studio_answerholdrelease absent
    r3_column studio_codinground.diagnoses absent
    r3_column studio_codinground.diagnosis_reference absent
    r3_column studio_codinground.answer_result absent
    r3_column studio_codinground.automatic_from_id absent
    r3_column studio_codinganswer.replaces_found_id absent
    r3_column studio_codinganswer.chosen_from_id absent
    index icd10cm_code_prefix absent
    index studio_run_round3 absent
    r3_indexes 0
    r3_indexes_invalid 0
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).
    --- containers
    cpt-studio-worker 42b745b6a5dc Up 2 days 8000/tcp
    cpt-studio-web 42b745b6a5dc Up 2 days (healthy) 127.0.0.1:9151->8000/tcp
    cpt-studio-converter 42b745b6a5dc Up 2 days (healthy) 
    cpt-studio-db postgres:17.11-alpine Up 4 days 127.0.0.1:55451->5432/tcp
    note: db_cgroup memory.swap.max was restored from max to 0 at 2026-11-30T17:42:26Z-17:42:32Z by the ruled act docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (committed 3b4cfc721 at 17:42:17Z): a host daemon-reload during the owner-ordered VoiceAssist removal (D482) had reset it; judged: swap.max 0, memory.max 536870912, StartedAt 2026-11-26T06:48:03.550463829Z and HostConfig 512m/512m unchanged, 0 web 5xx after
    --- image
    sha256:42b745b6a5dce70f99d1d1065ceff13c585fbf9a0ed78167cd78adcc77d010f8 2008ffddc946be142e8b856b4003e4c4959b1dd7
    --- ingress
    b3ab66023547790e861c3d12b39d8b268de8748ba6453f830194a4df6e4a3dbb  /etc/nginx/sites-available/quillmd
    57e1bec0fd2260daf14230cb44d42fb5e35e58cad1fae141d842c5ff45ef0f19  /etc/nginx/sites-available/quillmd-cpt
    /etc/nginx/sites-available/quillmd-cpt
    admin.quillmd.com: admin.quillmd.com cpt.quillmd.com
    cpt.quillmd.com: admin.quillmd.com cpt.quillmd.com
    app.quillmd.com: admin.quillmd.com app.quillmd.com pro.quillmd.com quillmd.com www.quillmd.com

The walk document, read at the baseline (walk_check_r3.sh; D-X-78 (f): the live check reads only WALK_DOCUMENTS, gi-01
and gi-02): walk_check_r3.sh 6c450473-ceb7-4f06-8660-d5794a3cb777 at 2026-11-30T17:42:53Z: walk_recorded gi-01; walk_encounter present; walk_workspace gastroenterology Gastroenterology; walk_agent_members review-agent; walk_created_by review-agent agent; walk_rank 10; the walk document (gi-01) is present, made by its practice's agent member review-agent (the practice's agent member(s): review-agent), and the live check's five pages of 50 reach it (10 newer); WALK DOCUMENT OK.

## Expected changes, per phase

Every phase, both preflights, icd10cm, passages, license-note and verify included, ends, beside what its bullet says, by
appending one line per one-shot and root-helper run it made to /var/log/cpt-studio/oneshots-<date>.log (root 0600),
through one more root-helper run; the receipt's oneshot_log reads written true. "None" and "nothing changes" below are
apart from this and the receipts.

In numbers, fixed before the act (FEATURES-SPEC 9.3): **web, worker** - new image ids; **migrations** - 0022 to 0028
applied, their tables and indexes valid; **settings** - the four on the line above; **icd10cm** - 3 releases, 294,775
code rows (224,317 valid, 70,458 headers), 3 SecurityEvent rows reference.icd10cm_imported; **contract** - the client
version customer-2026-11-28; **sessions** - 0 ended; **vhost** - quillmd-cpt the revision's stage for 9150 (the
port's flip back), nothing else in it changed; **clinical counts** - unchanged.

- **preflight** (twice: first, and again after converter - always, D-X-78 (b)): none. Its receipt records the baseline
  app and verify compare with: the co-tenants' routing, the quillmd vhost's pinned after state, the containers.
- **image:** builds cpt-studio:04cce3303c02 from `git archive` of the revision, its smoke check loading cptstudio.wsgi and
  the worker's command; nothing serving changes.
- **converter:** starts the converter from the new image (unchanged code since a680d837b: deploy/ and the Word path
  byte-identical); release 2's converter is replaced: its log kept, stopped (80 s) and removed before the new one is
  started and waited for (60 x 2 s). A refusal before the stop leaves release 2's running; a failure from the stop on
  (the new one not healthy in time, or its start failing) leaves no healthy converter, and every Word round fails as
  busy until converter runs again - act_r3.sh's rerun with RERUN_DECISION_FILE after a newer preflight, inside the
  window; a run whose end is unknown is decided by hand (package review of 2026-11-30, safety-0).
- **(pre-app reads: pre_app_r3.sh, not a phase):** none; PRE-APP PASS, or STOP.
- **app:** migrations 0022 to 0028 under the 5 s lock timeout with up to 3 retries (each locks at most one table a running
  release-2 pair reads or writes: section 6), then the blue/green switch S1 to S6 in release 2's coding mode with the
  four settings: S1 the new web on 9150, health and smoke; S2 the old worker parked (`docker stop --time 3600`); S3 the
  upstream switched to 9150, `nginx -t`, a graceful reload; S4 the new worker; S5 the old web drained (130 to 600 s); S6
  the stored states recomputed, the parked pair removed. The receipt records ports 9151 to 9150, every availability
  sample, no session ended, coding live at "high", the migrate attempts, the install counts and the four settings
  (`features`).
- **icd10cm:** the three pinned archives (act_r3.sh's fixed paths, /home/claude/cpt-r3-20261126/release/icd10cm/, their
  download times 2026-11-30T00:28:06+00:00 (FY2026-October), 2026-11-30T00:28:07+00:00 (FY2026-April) and 2026-11-30T00:28:08+00:00 (FY2027), each the retrieved_at of its download receipt beside the archive (FY2026-October.receipt.json, FY2026-April.receipt.json and FY2027.receipt.json: status 200, size and sha256 its pins), as act_r3.sh's three ICD10CM_*_RETRIEVED_AT hold them) each held to its size and sha256, copied into the files volume as
  reference/<sha256>.zip and imported in a one-shot of this revision's image, its answer held to the pins (rows, counts,
  hashes, the expected delta); then the read-back: 2025-09-30 none, 2025-10-01 FY2026-October, 2026-04-01 FY2026-April,
  2026-10-01 FY2027, 2027-10-01 none (9.4 row 8, D-X-49), its lines in the receipt. Idempotent: a rerun verifies and
  writes nothing.
- **passages, license-note:** idempotent, as at every install: nothing changes when the rows are already right.
- **verify:** the release walk's structural checks against the newest preflight; the ICD boundary read-back is
  icd10cm's receipt, read by post_check_r3.sh.

**Database deltas against the baseline:** after app, icd10cm, passages, license-note, verify and the live check, exactly
these, against the reading app ran on (pre_app_r3.sh's kept reading) (post_check_r3.sh's expected-deltas file,
/home/claude/cpt-r3-20261126/release/expected-deltas-20261130.txt, 0600, lines `<key> <before> <after>`, made from
this committed table in the act checkout and never typed, with
`(umask 077; awk '/^[*][*]Database deltas against the baseline:[*][*]/{d=1} /^The rows set aside/{d=0} d && /^    [^ ]/{sub(/^    /,""); print}' /opt/meddoc-pro/.worktrees/cpt-r3-act-20261130/docs/foundation/mutations/20261130-cpt-studio-release-3-install.md > /home/claude/cpt-r3-20261126/release/expected-deltas-20261130.txt)`;
post_check_r3.sh refuses (exit 2) a deltas file, revision, stage digest, start time, pre-app log, features line or
reading that is not this declaration's):

    studio_migrations 21 28
    studio_migration_last 0021_r2_round_sweep 0028_r3_run_lookups
    r3_table studio_diagnosisrelease absent 3
    r3_table studio_diagnosiscode absent 294775
    r3_table studio_foundanswer absent 0
    r3_table studio_foundansweraction absent 0
    r3_table studio_answerhold absent 0
    r3_table studio_answerholdrelease absent 0
    r3_column studio_codinground.diagnoses absent present
    r3_column studio_codinground.diagnosis_reference absent present
    r3_column studio_codinground.answer_result absent present
    r3_column studio_codinground.automatic_from_id absent present
    r3_column studio_codinganswer.replaces_found_id absent present
    r3_column studio_codinganswer.chosen_from_id absent present
    index icd10cm_code_prefix absent valid:studio_diagnosiscode
    index studio_run_round3 absent valid:studio_providerrun
    r3_indexes 0 22

The rows set aside by the comparison are those named under Baseline; every other row of the reading app ran on
unchanged: every count, every account, membership, workspace and category, the password-hash digest, every audit event
count, the encounter states, the jobs and runs, the reference sources and passages, the 0016 tables, release 1's tables
but the five set aside, release 2's five indexes valid, encounters_coded, encounters_round_state_outside_eight 0,
jobs_code_active 0, the tables' rows, r3_indexes_invalid 0, the database container's cgroup and HostConfig rows.
post_check_r3.sh (DECL_FILE the committed declaration in the act checkout; STAGE_9150 and STAGE_9151 above; PRE_APP_LOG
the pre-app log act-r3-app.log names; ACT_STARTED the start line of the act's first image log) judges both directions and
exits non-zero on any finding: /health/ through nginx status ok, database ok and the digest `f6f6038930a525c5` with no
release; the act checkout's co-tenant check; the ingress read back (the quillmd vhost the pinned after state; quillmd-cpt
behind the installer's link naming both hosts on 443 and its sha256 STAGE_9150, cpt-studio-web publishing 127.0.0.1:9150
and app's receipt reading 9151 to 9150 - the port's flip back, D-X-78 (h); release 2's search entry exactly once and every
zone line as release 1's stage declares it; the two CPT hosts served the cpt-studio certificate; app.quillmd.com still
QuillMD's; https://admin.quillmd.com/ 302 to /login/); release 1's controls (statement logging panic and terse; the
converter on this revision's image, sealed; ops-agent holding no standing grant); release 2's reads, kept (0022 to 0028
applied, release 2's five indexes and release 3's two named ones valid on their tables, r3_indexes_invalid 0; the web 1g
with no swap, 128 pids, started at S1, RestartCount 0, not OOMKilled, memory.events oom_kill 0 - 9.8's switch-back
reading; its gunicorn processes one master and four workers, each started by S3 - a younger one a stop until judged;
gunicorn's lines printed, never judged; the worker running this revision since S4, not restarted or killed for memory;
the web's connections, in its first hour exactly 4, after it at most 4, none older than the web; member.list rows naming
their documents; no security event since the Baseline reading but the scheduled maintenance's own and exactly three
reference.icd10cm_imported; the record equation since S4; app's install counts equal to the reading app ran on - the
clinical counts identical, 9.6 -, every availability sample 200, no session ended, coding live at "high"; nginx's logs
since the act began, every rotated file read); release 3's reads (the four settings in app's receipt and in the running
web's and worker's environment, those keys alone, each this declaration's line; the icd10cm receipt of this revision
under this declaration: the three pinned releases, each its sha256, counts and rows, and the read-back selecting the
pinned release for each date, its lines printed); and the phases after app, from the installer's own receipts: the newest
icd10cm, passages, license-note and verify receipts each ok true, in that order after app. Every receipt it reads names
this declaration by its path and sha256 (release 2's ruling R3P-3).

## After the install: the live check (ordinary use, not a phase)

/home/claude/cpt-r3-20261126/release/live_check_r3.py, once, after verify, as
`python3 -I /home/claude/cpt-r3-20261126/release/live_check_r3.py --tree /opt/meddoc-pro/.worktrees/cpt-r3-act-20261130/cpt-studio --revision 04cce3303c025dc825cf7d06dbf56389241164dd --customer-credentials /home/claude/.cpt-studio/agent-credentials.json --encounter 6c450473-ceb7-4f06-8660-d5794a3cb777 --out /home/claude/cpt-r3-20261126/release/act/live-check-20261130`
(the walk's own synthetic review agent; the file is the installer's credentials document, read for the username and
password of its one account, nothing of either printed; the evidence folder must be new). It refuses (exit 2), before
any request, an --encounter that is not one of the walk's two recorded synthetic documents - its WALK_DOCUMENTS, the
same two walk_check_r3.sh pins, one list in two scripts that tests/t_docs.py holds equal (D-X-78 (f); the lead's ruling
R4P-3) - so a document a member uploaded is never read, and its summary names which of the two it read (gi-01 or
gi-02), never an id. The walk document was checked at the Baseline reading, read-only (walk_check_r3.sh, the lead's
rulings Q9 and R3P-5: its id one of the walk's recorded synthetic documents, gi-01
6c450473-ceb7-4f06-8660-d5794a3cb777 or gi-02 255e92ac-c7c0-4702-b2d0-2fa221aaed87 (D361), and the document made by one
of its practice's agent members, never only a document that exists; its place in the Documents list, which the live
check pages five times at most). Every connection is verified against the system's roots and the host name. Its checks
(9.6), each kept as status, header names, cookie names and attributes, location and, for a JSON answer, its key names
and row count - never a body, a title or an id: for each host /health/ 200 with `release_digest` `f6f6038930a525c5` and no
release, no Server version, HSTS; on cpt.quillmd.com /ops/ signed out 404, /login/ and its `__Host-cptstudio_csrf`
cookie, the sign-in and its `__Host-cptstudio_session` cookie, /api/session 200 with release 3's key
diagnosis_acknowledgement; the page shell carrying a session whose keys are GET /api/session's, and naming its hashed
static files (app.js's hash this tree's, each 200 and immutable); the three lists 200 in the new shape; the walk's
document, looked for on the Documents list page by page (at most five), read once when listed, with release 3's keys
present - diagnoses, service_date_corrected and can_correct_date, and on each code row, at least one, diagnoses,
second_check_diagnoses and reference - keys only, never a body; a search for a marker that matches nothing answering an
empty page; release 2's client header (customer-2026-11-26) answering 409 client_outdated on a list and on the search;
/ops/ as the member 404; the sign-out 302 to /login/ and the ended session replayed 401; on admin.quillmd.com, signed
out, / 302 to /login/, /login/ 200 naming the console's four fonts by this tree's hashed names (each 200 and immutable),
/ops/people 302 to the sign-in, /api/session 404. It makes no view read; exit 0 only when every check passes.
<!-- live_check_r3.py: main(), page_ok, key_shape, static_ok, hashed; DETAIL_KEYS_R3, CODE_KEYS_R3, SESSION_KEYS_R3 -->
Its database footprint, by the code: studio_loginattempt +1, last_login set on the review agent, one session row and its
account link made at the sign-in and removed by the sign-out, rate windows for the sign-in's places and one for the
member's later pages and search (list.member), and one AccessRecord per list page, search and detail it read (at least
five); no audit event and no security event. Every row of it is set aside by the comparison; the record equation
counts it.

## The access log, the hour before against the hour after (counts and milliseconds only)

`REV=04cce3303c025dc825cf7d06dbf56389241164dd DECL=docs/foundation/mutations/20261130-cpt-studio-release-3-install.md bash /home/claude/cpt-r3-20261126/release/access_report_r3.sh act`
(its sha256 compared with The package as run first), once S3 + 1 h has passed (it refuses before): the hour before S1
against release 3's web's first hour, from S3 - the switch, when release 3's web starts serving - to S3 + 1 h, both read
from app's own receipt (details.steps.S1 and S3, cut to the second), never typed and never app's end (release 2's review
scripts-7); per host and route template with ids removed, the requests, the 2xx/3xx/4xx/5xx and 429 and 503 counts, the
document view's answers by status (304 among them), each route's p50 and p95 of nginx's own request time; then 9.8's
reading as D-R2-55's COUNT (D-X-78 (d); the lead's ruling R3P-1), stricter than 9.8's "a 5xx rate in the first hour
above the hour before": every 5xx release 3's web answers in its first hour, from S3, to any request other than /health/
- on either host it serves (cpt.quillmd.com and admin.quillmd.com, whose console code release 3 also changes: the
operator's answer holds) or any other host the vhost logged, a member's, a stranger's or the act's own request alike - is
listed (its time, method, route template with ids removed, status), and so is a line whose status cannot be read; ANY one
is STOP AND JUDGE (exit 1): an incident, in which the lead decides switch-back or not, recorded, before anything else. A
count cannot be diluted by traffic (release 2's review rounds 2 and 3). The hour before's 5xx are listed beside it as
context only, never judged; every request to /health/ - the availability record's samples (every 0.5 s from S1 to the
end of S5), verify's, the live check's and the post-check's reads, any monitor - is set aside in both windows by the path
nginx logged, its count and its 5xx printed and each 5xx of it listed (the lead's ruling R2P-1); /health/ is judged only
where the act reads it - the availability record's own samples (S1 to the end of S5, its end printed from app's receipt;
step e of the runbook requires every one of them 200) and the single reads of verify, the live check and the post-check
- so any other /health/ 5xx in the hour after, inside the record's span or after the record's end (a monitor's) is judged
by nothing but that listing: it is read by hand and recorded in the act's report, each one (release 2's review round 3
scripts-3; round 4 scripts-0, safety-1). Every file that holds the windows is read: the live cpt-studio-access.log and its
rotated files by name (.1, .2.gz and on, each number once, none missing; nginx rotates its logs daily at 00:00 UTC,
/etc/logrotate.d/nginx), a .gz passing gunzip -t, back to one last written before the hour before begins; when no line
read is older than the hour before (what was read decides, never a file's time alone), when one does not read whole, or
when a file moved while it was read (each file's inode, and a rotated file's size, read before and after: a rotation), it
says it cannot tell and judges nothing (exit 3, a stop until read whole). Each line is split on its quotes first, so a
path holding a decoded space cannot shift the status. It prints no address, id, query string, user agent or sign-in
reference; a path that is not the application's own route words (ops/install.py ROUTE_WORDS, unchanged since release 2)
and ids, or that has more than seven parts, is "other", and a method outside GET, HEAD, POST, PUT, PATCH, DELETE and
OPTIONS is "OTHER", so no stranger's text is printed; release 3's two operator paths print as /ops/answers/holds and
/ops/answers/release. Its opens reading (release 2's, kept in the script; not run at this install, since no class-c
question is sent: D458, below),
`bash /home/claude/cpt-r3-20261126/release/access_report_r3.sh opens <the question sent> <his answer + 10 min>` reads his
window the same way against the same hour before S1: counts and timings, the routes by status, and a 5xx line that is
counts only (9.8's rule is the first reading's); his window holds every member's requests, so the view's answers are
printed per sign-in too, each numbered in the order it first appears (the sign-in reference nginx logs, which never
leaves the reading). It refuses (exit 2), reading nothing, a window that ends after a switch-back of this revision began -
any switch-back receipt of it started since S3, whatever its outcome, or one whose start cannot be read (the lead's ruling
R4P-2: the question was withdrawn, and his requests may have been served by release 2).

## Then: the owner's own look (class c): not asked at this install (D458, D457)

Release 3's class-c question (FEATURES-SPEC 12: two of his synthetic test notes uploaded and the diagnoses judged by his
eye) is not asked, as release 2's was not (the lead's decisions-11, item 9 (d)): D458, 2026-11-28T16:52:54.735Z,
verbatim, "dotn ask me question" - no question goes to him - and D457, his reply to release 2's install message,
verbatim in part: "ill try it on live and let you know ... i gotta test whole the thigns audit agents speed dictation
everything". After the live check, post_check_r3.sh and `access_report_r3.sh act` (both of 9.8's readings), the
session writes "not asked: D458" with its own id to /home/claude/cpt-r3-20261126/lead/STATE.md, and the act's report
records it; the opens reading (runbook step j) is not run, so no window of his is read and no wake is set. His own word
on release 3, whenever it comes, is recorded verbatim with its time in STATE.md and DECISIONS.md as his words; a no is
the next finding, and an objection is the objection stop's incident. `auto` still waits for his own look and 14 days
with no switch-back (D-F-43): that look is only his own recorded words about his own look, never read from silence or
from D458 (the lead's D-X-107), and `auto` is outside release 3's install - turning it on is a reviewed change and an app
phase under its own declaration, no sooner than 14 days after the install (FEATURES-SPEC 9.9). A switch-back is told to him in one line, told,
not asked (below).

## Must not change

Every encounter and every row of every table apart from the declared rows above (the seven migrations' tables, columns
and indexes, the ICD data icd10cm writes with its three security events, the live check's footprint, the scheduled
maintenance's own records, and a member's own activity, named in the report); every account's kind, activity and
memberships, every workspace and category, every operator grant row and revocation, and every password hash (the
digest); the decisions, coding rounds, answers, exports, reference sources, facts and passages; every release-1 and
release-2 control the post-check reads: the cookie names (`__Host-cptstudio_session`, `__Host-cptstudio_csrf`), the
policy headers (HSTS, no Server version), the console's 404 on the doctors' host, /health/'s digest form (the release
never named through nginx), the database's statement logging (panic and terse), the converter's seal, ops-agent's revoked
grant, the web's limits and processes, the connections' rule, the record equation, the session policy; the database
container (its id, image, ports, capabilities, mounts, limits and cgroup) and its data volume but for the schema's seven
migrations and the ICD data; the files volume but for the three ICD archives copied under reference/; every file in
/etc/cpt-studio/; every nginx vhost but quillmd-cpt (whose bytes become the revision's template rendered for 9150,
byte-identical to release 2's but for the port), the quillmd vhost staying the pinned after state b3ab66023547...;
nginx.conf and conf.d; the route-word map (the two operator paths use words it already holds); every certificate lineage
and renewal conf, and the ACME account; QuillMD's :80 block, its Caddy and its containers; the HTTP answers and
certificates of quillmd.com, www.quillmd.com, app.quillmd.com and pro.quillmd.com, and https://app.quillmd.com/health/;
admin.quillmd.com's console answer (302 to /login/) and its cpt-studio certificate; the co-tenants' routing
(scripts/check-cotenants.sh); every image (nothing is removed; release 2's converter and its parked pair's containers
are, after their logs are kept).

## Validation per phase

Each receipt is read before the next phase (`python3 -I /home/claude/cpt-r3-20261126/release/receipt.py 04cce3303c025dc825cf7d06dbf56389241164dd <phase>`):
preflight exit 0, the coupling after, with the baseline above; image exit 0 with the image id recorded, 0022 to 0028
judged safe, the conversion gate's %PDF- and the converter's self-test line; converter exit 0, state `replaced` (the
replaced container release 2's, its log kept; after a rerun, `replaced` naming the failed attempt's container, or
`started` when none was left: a failed attempt's receipt names neither release 2's container nor its kept log; or `present`, the installer keeping a converter of this image and revision already running sealed and healthy - after a rerun the failed attempt's, healthy only after its 60 x 2 s wait (its receipt's last observation not healthy), on a continuation the first declaration's, the rebuilt image's id unchanged (an id that moved: `replaced` naming that converter, not release 2's): package review of 2026-11-30, round 2, truth-5), the volume root 10151:10150 0o750, healthy; preflight again exit 0;
pre_app_r3.sh ending PRE-APP PASS (its log names its kept reading, with its sha256: the lead's ruling R2P-4); app exit 0
with migrate applying exactly 0022 to 0028 (migrate_attempts 1; 2 to 4, each after a lock timeout alone, are declared
above and named in the report), the install counts equal to the reading pre_app_r3.sh kept, the switch applied
(details.ports 9151 to 9150), no sessions_ended, switch.vhost_sha_before STAGE_9151 and switch.vhost_sha_after
STAGE_9150, the availability record with no sample other than 200, the drain not bounded out, no list state changed,
logs_kept for the web and the worker, coding live at effort "high", the four settings (`features`) the line above;
icd10cm exit 0, its three releases each written (or verified, written 0) to their pins and the read-back as declared;
passages exit 0 (nothing new); license-note exit 0, updated 0; verify exit 0; the live check, every check passed;
post_check_r3.sh with /home/claude/cpt-r3-20261126/release/expected-deltas-20261130.txt exit 0, unexpected
differences 0 (no sooner than S1 + 600 s and S4 + 600 s, app's receipt read first for S1's and S4's times, each
present: the lead's D-X-162 (13)); the access report (after S3 + 1 h), no 5xx from release 3's web in its first
hour to any request but /health/ (any one an incident, judged by the lead and recorded); scripts/check-cotenants.sh.

## Rollback per phase, and its limits

- preflight, verify, image, passages, license-note: nothing to undo (but the log lines every phase appends under
  /var/log/cpt-studio, which stay; the image is kept). icd10cm: nothing to undo - the lists are public reference data,
  kept through every failed phase and every switch-back; a failed import leaves the releases imported before it, and a
  rerun verifies them and writes nothing. By ICD10's value (ICD10 on; the lead's D-X-93): with ICD10 `on`, ICD-10
  stays on through an icd10cm stop - it is not switched off in an incident, which would be a new reviewed change and app
  phase - and the continuation (the rerun with its recorded decision, after a newer preflight) runs at once; a round
  coded meanwhile with no list shows "not installed yet; this code was not checked" and is checked again when read, one
  coded against a partial set keeps the state it was given, and every round coded with ICD-10 on between app's S1 and
  the read-back's end is listed by id by post_check_r3.sh and judged (the stop below). With ICD10 `off`, no round lists
  a diagnosis, and the rerun can wait for its decision.
- converter: not undone by any phase of this declaration (its code is unchanged since a680d837b, so release 2's worker
  and release 3's use it alike). Taking the converter back to release 2's would be release 2's own converter phase, under
  a new declaration. After app, a converter that stays unhealthy fails every Word round as busy and also refuses the
  switch-back (phase_switch_back: 'run --phase converter first'), and act_r3.sh refuses converter once it ended exit
  0: no step of this declaration brings it back (package review of 2026-11-30, safety-0). No converter phase is run by
  hand after app: a converter failure after app takes the declared switch-back (the lead's D-X-162 (6)), which refuses,
  starting and stopping nothing, while no CPT Studio converter runs healthy (the switch-back bullet below), so a
  converter that stays unhealthy leaves release 3 serving, every Word round failing as busy, until a new declaration.
- app before the switch (S1, S2): the incoming web removed and the old worker running again (one whose stop was asked for
  and not finished still runs then, and exits once its stage ends: it is started again by hand, as the receipt says).
  After the switch (S3, S4): when it can finish, the installer's own undo returns release 2's pair, never stopping the
  serving web (ops/INSTALL.md's failure matrix); when a close names a record or the undo cannot finish, the layouts and
  the way back are as in release 2: rollback-app by hand through the door, act_r3.sh refusing it - 
  `(cd /opt/meddoc-pro/.worktrees/cpt-r3-act-20261130 && RULED_ACT_MAX_SECS=9000 bash scripts/run-ruled-mutation.sh --declaration docs/foundation/mutations/20261130-cpt-studio-release-3-install.md -- python3 -B cpt-studio/ops/install.py --phase rollback-app --revision 04cce3303c025dc825cf7d06dbf56389241164dd --receipts /home/claude/cpt-studio-install-20261023)`
  - no worker started by hand but by a decision recorded in words; let nobody reload nginx before the recovery: a reload
  moves traffic to the port the file names; under a new declaration. S5, or a kill once the new worker runs: the new pair
  serves and codes and nothing is undone; S6 (the recompute, a log copy or a removal failing): the same, with the parked
  pair left; the same for an app whose log has no exit line though its receipt says ok (act_r3.sh's shell killed: the
  door's timeout keeps the installer in its own process group). In each, act_r3.sh refuses icd10cm, passages,
  license-note and verify, because act-r3-app.log does not end exit 0, and refuses app again; with ICD10 `on`,
  release 3 therefore codes every round in the scope against no ICD-10-CM list ("not installed yet; this code was not
  checked", checked again when read) until icd10cm runs, not for D-X-93's few minutes; while app's receipt says ok
  false, post_check_r3.sh and access_report_r3.sh refuse (exit 2) for want of a successful app receipt, so 9.8's
  readings are not made, and the installer refuses switch-back ('No successful --phase app receipt'); after an S6
  stop, rollback-app, which the installer's receipt then names as its way back, refuses too, stopping nothing, while
  admin.quillmd.com is moved and the pair quillmd-cpt proxies to runs (phase_rollback_app: 'keep it, or go back with
  --phase switch-back'), so nothing under this declaration then takes release 3 off the live site (package review of
  2026-11-30, round 2, safety-0). No icd10cm is run by hand under this declaration: an app that stops after its switch,
  icd10cm refused, takes the declared incident path, the way back to release 2's pair - rollback-app by hand through the
  door, above, the installer's switch-back refusing while app's receipt says ok false - with the S6 refusal above
  standing (the lead's D-X-160). After any of them the act ends and what is left is cleared by hand as
  ops/INSTALL.md's Recovery notes say, under a new declaration - this package's act_r3.sh cannot run under it once app
  has run (image's continuation refuses), so its steps are by-hand door runs. 0022 to 0028, once applied, stay applied through every failed app, undo and switch-back (migrations
  are not reversed; release 2's pair runs on them unchanged, section 6 and 9.7).
  <!-- install.py: undo_switch_s3, finish_back, phase_rollback_app, keep_layout -->
- After a successful app the incident path is `switch-back` (FEATURES-SPEC 9.7): a fresh preflight, then
  `SWITCH_BACK_DECISION_FILE=/home/claude/cpt-r3-20261126/release/reasons/switch-back-1.txt bash /home/claude/cpt-r3-20261126/release/act_r3.sh switch-back`,
  its decision handed over by the path of the 0600 file in /home/claude/cpt-r3-20261126/release/reasons/ that holds the
  recorded decision (written with an editor or the Write tool and made 0600 with chmod, never on a command line: the
  runbook's incident path; the lead's ruling R2P-3), arguments `--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md` (the pair it replaced, release 2's
  2008ffddc946be142e8b856b4003e4c4959b1dd7, in its own modes): release 2's pair returns on 9151 through this revision's stage for 9151
  (STAGE_9151, byte-identical to release 2's own), at effort "high", and the stage stays.
  - Release 2's web and worker run on 0022 to 0028 unchanged; nothing is dropped; the ICD data stays (9.7).
  - The release-3 converter stays; its code is release 2's. The switch-back needs a CPT Studio converter running
    healthy (phase_switch_back refuses otherwise, nothing started or stopped): one that is not is the converter
    bullet's case above.
  - **The switch's close cancels release 3's queued work** (X4): every code job release 3 queued or started since its
    install, an automatic round's included (A2's, read at the revision: A2_READ), is closed by the close, run in release
    3's image (CLOSE_STAGES, over jobs.PURPOSES,
    close_undone_stages): its round is cancelled (or failed or unknown, by abandoned_outcome); a round with a request in
    flight is failed as unknown and waits for an operator's reconcile. **A round coded with an ICD-10 mode** (its
    context's icd10 `on` or `checker`: with ICD10 `on`, every round release 3 codes in the scope) that is its document's
    latest and stands cancelled or queued - a member's Stop, a round the close itself cancels, a queue left - **is
    failed**, and a coding job still open on it closed: release 2 reads no round's ICD-10 mode, so it offers Retry, a
    fresh round in its own shape (no found answers, no diagnoses), never a Resume that would reuse the round's diagnosis
    reads (the lead's D-X-102: the close keeps such rounds resumable only when the next pair's image says it reads that
    mode, UNRUNNABLE_STAGES' icd10_rounds, and fails them otherwise, whatever kinds the next worker runs - D-X-108 (1) -;
    each is decided in the close's coding loop, its job closed with the ICD-10 note, counted once and named by id in the
    close's `icd10_failed_ids` - D-X-108 (4) and (5); Retry, not Resume, is a recorded limit of the
    incident path: D-X-108 (4)). A round coded with ICD-10 off stays resumable: a
    member's Resume in release 2 codes it without found answers, and asks again what they answered. The switch-back
    receipt's details.closes count them - their `rounds` (how the closed rounds end) and `icd10_failed`, its ids `icd10_failed_ids` - and the act's
    report names those counts and ids.
  - **The four limits of release 2 on release 3's data** (D-X-79), named in the switch-back's own declaration: (1)
    release 2 shows no found answers - a round coded with found answers stays the latest, its codes approvable, with no
    trace of them, and release 2's approved report lists none; the encounters whose latest round rests on a found answer
    (X7), ids and counts only (none at this install: AUTO_ANSWER off since it, so no answer step runs (the lead's D-X-140 (3)); the list is the switch-back receipt's coding_note found_resting (ids only: lane A since 3b5dc7b6d), the holds page the owner's read alone), are named in the switch-back's decision record, and the switch-back
    receipt's coding_note lists them (`found_resting`, ids only, its count in the note: lane A since 3b5dc7b6d;
    release 3's holds page too, a read only the owner's operator account makes: package review of 2026-11-30, round
    2, truth-6); a switch forward shows them again, but one the practice
    answered on release 2's web leaves force before release 3 codes its document again (the lead's D-X-103:
    studio.decisions.replace_unjudged records the CHANGED acts first; until that next round its page may list the found
    answer beside the contrary answer typed on release 2's web, a recorded limit: D-X-108 (6)); (2) release 2 cannot dispose of a searched document - its disposal knows no
    FoundAnswer, so the deferred foreign key aborts the transaction and nothing is deleted (X6); disposals of a searched
    document, or of a practice holding one, wait for a switch forward, and the constraint is never dropped; (3) release 2
    neither shows nor uses a corrected date of service (it reads only user_values['service_date']); (4) release 2's
    ceiling and console ignore answer runs (its PURPOSES are the coder's two; its console lists them as other_runs).
  - Release 2's put-back recomputes every coded encounter's state by its own rules; diagnoses are then ignored. Open
    release-3 pages meet release 2's 409 and reload into release 2's page. Nobody is signed out.
  - WEB_LIMITS gives release 2's web 1g, as release 2's own install did; release 3's installer starts release 2's pair at
    effort "high".
  - It refuses, starting and stopping nothing, while this revision holds records an older revision would act on or show
    wrongly - a coding or answer run whose outcome is unknown and not reconciled (undo_hazards, read with release 3's own
    image, whose jobs.PURPOSES holds the answer runs: R3-11's and D-F-14's requirement, read at the revision by
    `revision_check_r3.py a2`, A2_READ - at the drafting head and at 2dc1ee439 it held the coder's two alone,
    PACKAGE-NOTES.md R3-G7): reconciled on the console first, one operator act - the owner's: platform-operator, his password-and-passkey
    account, is the only standing operator grant (Baseline: ops-agent's ended) and no manage command reconciles, so the
    lead cannot clear it; a switch-back that meets one waits on his reconcile, told to him in one line, not asked
    (D458), and release 3 serves until then; while it waits release 3 may record new ones (a timeout, a lost connection,
    a worker restart), each refusing the rerun until he reconciles it, and nothing under this declaration stops its
    coding sends (an InterpreterHold is set only by a vendor's account refusal, the answer hold leaves coding rounds
    running, and the act has no manage phase), so the switch-back may wait on more than one reconcile and need not
    pass while the cause keeps recording them (a recorded limit of the incident path: package review of 2026-11-30,
    safety-1, and its round 2, safety-1) - and without a
    fresh preflight. A closed practice or a destroyed document does not refuse it: release 2 has studio/disposal.py
    (disposal_refusal refuses only a way back to a revision without it). The receipt's non-refusing note
    (details.not_carried_back, coding_note) is release 1's wording, written for a way back to the pipeline before the
    Fable coding build and byte-identical in releases 1 and 2, release 3's adding the ICD-10 clause of FOUR_TABLES_KEPT (D-X-102, D-X-108 (1)) and
    the `found_resting` sentence (lane A since 3b5dc7b6d) (PACKAGE-NOTES.md R3-G8): on a switch-back to release 2
    its counts are table totals across every release, not release 3's rows, and its "reads none of these tables",
    "shows no code, answer or decision" and "processes none of them" are false - release 2 reads and shows all four
    tables (D-X-79). It records no accepted loss: the accepted loss is D-X-79's four limits above, with X7's list in the
    switch-back's decision record and its receipt's `found_resting`, and the act's report says so beside the note.
  - A switch-back is an incident: short, recorded, and followed by a switch forward under a new declaration (act_r3.sh
    refuses app after a successful switch-back; pre_app_r3.sh would stop on the applied migrations), whose release 3
    re-judges what release 2's web recorded: an answer the practice typed there takes the found answers it answers out of
    force, by CHANGED acts, before release 3 codes that document again (the lead's D-X-103). `auto` is turned on no
    sooner than 14 days after the install with no switch-back (D-F-43), under its own declaration, and only on his own
    recorded words that he has looked (the lead's D-X-107).
  - The owner is told the switch-back in one line, told, not asked (no class-c question is sent at this install: D458,
    the lead's decisions-11, item 9 (d)); a reply of his is recorded as his words.
  <!-- install.py: phase_switch_back, switch_back_target, converter_problem(prev_image), service_args (WEB_LIMITS,
  CODING_EFFORT), undo_hazards, coding_note; act_r3.sh switch-back ARGS -->
- A changing phase whose failure is proven twice (its log records the door's non-zero exit, and the installer's receipt
  written inside that run says ok false) runs again only through act_r3.sh with RERUN_DECISION_FILE naming the 0600 file
  in /home/claude/cpt-r3-20261126/release/reasons/ that holds the recorded decision (a switch-back's rerun names
  SWITCH_BACK_DECISION_FILE as well), after a preflight newer than the failed run (app only when it failed before its
  migrate applied anything: then pre_app_r3.sh again with TAG, which passes only while 0022 to 0028 are all still
  pending); the failed run's log is kept as act-r3-<phase>.attempt-<n>.log. A run whose end is unknown - no exit line,
  no receipt, or a receipt saying ok - is never repeated by act_r3.sh, but icd10cm's continuation (it runs at once, with its recorded decision
  after a newer preflight - the lead's D-X-93 - and verifies each release installed already, writing nothing for it:
  package review of 2026-11-30, safety-4); any other is a stop, its outcome read from the vhost's
  port, the containers and the receipts, and decided by hand.
- The receipts and the images stay. This act makes no copy of live, so it has no restore point (D409, kept); nothing
  here takes back a migration (migrations are additive: release 2's pair runs on them).

## What is not claimed

- Release 3 is **not bench-measured** (D-X-75): its browser speed gate ran (SPEED_GATE) and the rehearsal's memory and
  429 gates ran; the acceptance bench was not run for release 3, and release 2's B measurement describes release 2's tree.
- The paid program's proof is the weaker kind (FEATURES-SPEC 12): six test notes in three pairs, written and answered by
  AI; with six notes and nothing wrong a fault could still hit up to about 4 notes in 10 (one-sided 95%); told in the install message, FEATURES_NOTICE's sentence after "not scored" (D-F-54: package review
  of 2026-11-30, round 3, owner-2), and in its own line among the recorded limits (the lead's D-X-158). One runaway send
  inside a round could pass the ceiling by up to about $3.9 (D-X-77 (5)): not told to the owner with the first pair's
  report, though D-X-77 (5) and D-X-86 have it told there, and told at the install, in the install message's one line
  (the lead's D-X-157: told at the install, in the install message at 2026-11-30T16:51:50.733Z, its one line verbatim as read back from the transcript - "One runaway send could have taken the test spend up to about $3.9 past a cap, which the check before each send could not prevent; it did not happen." - and not told with the pairs before it: D462 (2026-11-29T02:50:26.343Z) carries, verbatim, "One send can run past its reservation by up to about $3.9 before it stops (D-X-77 (5)); the ceiling check counts it." - its reservation, never the owner's $20, and no word that the check cannot prevent it - but the first pair's report the owner received (the session's message of 2026-11-29T02:51:56.920Z) does not carry even that, and the message of 2026-11-29T02:13:55.749Z had told the owner "nothing is sent past the $20 limit"; no later told row (D464, D470, D471, D473, D474, D475) carries it); the spend stayed inside both ceilings (the lead's D-X-143 (5)): the paid total $27.12 ($27.120744) - run 1 $5.98 ($5.975904), run 2 $8.76 ($8.757608), run 3 $12.39 ($12.387232) - against the judge's committed $20 for each run's ledger (inside: $12.39 of $20 (the judge's within_ceiling true on run 3's ledger: running total 12.387232, ceiling 20.00), beside the program's total inside: $27.12 of D463's $40 (every send past $20 for the program checked first by the lead's arithmetic, written down before it in run 3's records and told in D473 and D474), the judge's committed $20 unchanged and its ceiling line read with D463 beside it (D-X-121 (4))).
  Accuracy is measured on GI documents alone: the other specialties' documents are checked to run, by one structural
  pair (S1, sent last: D-X-106 (1)), and not scored (D-X-92). S1 ending short in any way - refused by the ceiling check
  at the pair step, half sent (its second document refused by the ceiling check), or not sent for any other reason - is
  a told limit, not a stop: each specialty with no paid structural check named, its evidence the free suite's
  every-category tests, FEATURE_SPECIALTIES `all` kept (the lead's D-X-106 (2) and D-X-117); S1 failing a structural
  check is never committed with `all` (D-X-106 (3): below).
- The auto-answer is installed off on the live site; its live accuracy is not claimed.
- **An app that stops once its new pair serves** (S5, S6, or a kill), or whose log has no exit line, leaves ICD-10
  serving with no ICD-10-CM list until icd10cm runs under a new declaration, by hand through the door; while its
  receipt says ok false neither of 9.8's readings is made, and after an S6 stop nothing under this declaration takes
  release 3 off the live site (the app bullet under Rollback; package review of 2026-11-30, round 2, safety-0). No
  icd10cm runs by hand under this declaration: the declared incident path is the way back to release 2's pair,
  rollback-app (the lead's D-X-160).
- **The incident path waits on the host's preflight** (package review of 2026-11-30, round 3, safety-1): the switch-back
  and icd10cm's continuation (D-X-93's at once) each follow a newer preflight that ended exit 0. That is the installer's
  whole preflight, including 10 GiB free on / and app.quillmd.com and the check-cotenants.sh hosts answering. While it
  refuses, neither runs, and release 3 keeps serving: with ICD-10 on, a partial list after a partial icd10cm stop, its
  rounds listed by post_check_r3.sh as written. This lasts until a co-tenant's cause ends, or named scratch is reaped
  (no build-cache prune before the act's report), and a preflight under a new TAG passes.
- **Two recorded limits of the switch-back, fixed in the next release** (the lead's D-X-112): (1) a round that carries a
  found answer in a workspace with ICD-10 off is left resumable for release 2 on a switch-back, and release 3's approved
  report would then list the found answer as used - unreachable under the install's constants, since ICD10 and
  AUTO_ANSWER share one scope (`all`), so no categorized workspace has the search on with ICD-10 off; (2)
  answers.found_unjudged is written for an agent's release-2 answer even when a member's later answer in the same judge
  took that found answer out of force - unreachable on the live site while SYNTHETIC_ONLY stands. Both are in the
  install report too.
- **The gate's recorded limits** (the lead's D-X-110 and D-X-113, told with the results: no told row, D462 to D475, carries them, so the formats and the reserve pair are told in the
  install message, FEATURES_NOTICE's sentence after "not scored": package review of 2026-11-30, round 3, owner-2; the
  formats and the 4-in-10 bound again in two lines of their own among the recorded limits: the lead's D-X-158): ICD-10
  families of the
  gate that no scored gate document can show (8.2's cannot-show list: D-X-110's two, set before P1's two documents
  retired, D-X-126, re-measured blind before this declaration's commit, or said here that it was not, the lead's
  D-X-143 (4), measured blind at his D-X-146 (6): re-measured blind at 2026-11-29 ~23:10Z (the lead's decisions-33, D-X-146 (6)): 4, the six scored gate documents carrying neither "a normal screening", "FY2027 version traps", "a date-of-service conflict across 2026-10-01" nor "EUS with pathology pending" (0 of 6 each) - D-X-110's two remain, and P1's retirement (D-X-126) added two), told in the install message in one line
  (the lead's D-X-146 (6)); its documents are five PDF and one text - no
  scan, and no Word document, Word staying covered by release 2's Word tests and the DEV set (D-F-48) - four PDF and two
  text in runs 2 and 3, R1's pair (a PDF and a text) having taken P1's place (the lead's D-X-126 and D-X-131),
  confirmed from run 3's records (the lead's D-X-143 (4): P1 sgi3-c4501146 PDF and sgi3-73521e2d text; P2 sgi3-dac695f3
  and sgi3-1085118b PDF; P3 sgi3-018136ca, the Word slot converted to PDF, and sgi3-85dd9421 text), P1's sgi3-c4501146
  being the other Word slot converted to PDF (D-X-110's R1 short; D-X-113: package review of 2026-11-30, round 3,
  truth-6); one
  reserve pair at first (D-X-110), none left once it did (the lead's D-X-131: the remaining sealed documents retired or
  unused, so a gate pair failing again would have ended the program with that feature off, D-X-105).
- **Three recorded limits of the DX texts** (the lead's D-X-130: the texts final at 0cfce0004, no high or medium left,
  the lows to be told with the results; joined here by D-X-143 (3); told in the install message in one line, as D-X-130
  said: the lead's D-X-146 (3)): aftercare after a recovery phase (hardware removal
  after healing) may read as follow-up; the pain-control exception reads 'direct' where I.C.6.b.1(a) says
  'acceptable'; other-0 (a routine post-operative or recovery-phase visit read as a follow-up after completed
  treatment) narrowed, not closed.
- **Four recorded limits of the agent-off repair** (the lead's D-X-141 (3): its checker's four lows), none of which can
  happen at this install, where the answer step is off from the start and has never been on in production, so no
  found answer exists: (a) after the step is turned on and then off, the record bundle carries the newest stored PDF,
  which may name the step's kinds; (b) turning the step on marks every typed-only approved report "Earlier" with a
  reason naming a decision or round that did not happen; (c) the typed-plus-found case with the step off is pinned
  by no test (an any() mutant survives at exports.py:221); (d) REPAIR.md counts 3 new tests passing on 2ba08eb7e
  where 4 do. (a) to (c) are the first items of the release that turns the step on.
- **A pre-existing risk, told, not fixed in release 3** (the lead's D-X-98): release 2's answers block writes each
  question exactly as the coder asked it, so model text with a line break can shape that block's lines, with the
  features on or off. Fixing it moves release 2's bytes (flags off) and belongs where questions are read (lane C's
  reader): recorded for the next release, and told to the owner (above). The live site is for test data only, by the
  owner's direction, though some uploads were made from real documents (decisions-11's form with D429's flag: the lead's
  D-X-155 (h)).
- X6 and X7 ran by hand in the rehearsal's step 13 and held (REHEARSAL_RESULT), within F9's and F10's limits
  (REHEARSAL.md: X6 with release 2's switch state set in the one-shot as --phase manage sets it, no file in scope; X7
  read through the installer's CODING_MADE, not the holds page, its non-empty case not rehearsed); X7's list is the decision record's (the holds page the owner's read alone) -
  the installer's switch-back record counted no encounter resting on a found answer at the drafting head and lists them
  since lane A's 3b5dc7b6d (coding_note's `found_resting`, ids only), read into the act's report beside it
  (PACKAGE-NOTES.md R3-G1).
- **The live database's memory is read by hand, not by a script of this act** (F2, accepted with the live reading as
  the gate: the lead's D-X-147 (2)): post_check_r3.sh reads none of it; the lead reads cpt-studio-db's memory (docker
  stats --no-stream) and its memory.events oom_kill by hand before window step a and after step g, both into the act's
  report (the lead's D-X-162 (5)).
- That the replacement of a running converter was rehearsed (F4, release 2's rehearsal G2: the stage starts none; the
  lead's D-X-147 (3)). The converter phase is release 2's code byte for byte, and it replaced release 1's converter live
  on 2026-11-28 (package review of 2026-11-30, round 3, truth-0).
- The record equation for the document's view and download holds only for their sum (release 2's G1); a page's poll is
  in no log (release 2's G2); S1 does not verify the web's four processes (release 2's G3: the post-check reads them).
- D-R2-49 (bench-r3), D-R2-51 (the search-word guard rebuilt before any real patient) and D-R2-52 (stale studio/
  docstrings; ops/INSTALL.md's "60 s" against the code's 70 s) stay open at release 3's base (D-X-80).

## ePHI security evaluation (register A28)

**What changes, and its effect on confidentiality, integrity and availability.** More sends of the same document per
round with questions where the search is on (up to 4 token counts and 4 streams per round, against 2 and 2), installed
off on the live site beside D-F-45's line above (D-X-140 (3), settling D-X-90), in the scope FEATURE_SPECIALTIES names
(all: D-X-92); quotes stored in FoundAnswer, disposed with their encounter (after a switch-back,
only once switched forward again: 9.7); a corrected date of service kept beside the typed one; the official ICD-10-CM
lists (public CDC and CMS files, no patient data) stored in two tables; no new vendor, endpoint or feature at Anthropic
(no web search, D-F-17); no access change: agents barred from approving diagnoses on real documents; the operator's
answer holds (a recorded ops.list read when the holds page lists documents, ids only). Availability: the live site stays
online throughout (D401 (b)); coding pauses S2 to S4.

**The ePHI stores and flows touched (named, never their contents).** Stores: the cptstudio database in cpt-studio-db
(release 3's six tables and six columns added), the files volume (the three ICD archives copied under reference/), the
receipts folder, the act's logs. Flows: the coder's sends to Anthropic (unchanged with the features off; with the search
on, the finder and answer checker sends of the same document).

**The residual risk, dated, for the security official** (D411: the owner): 2026-11-30 (the HIPAA line's date): release 2's residual list as it stands at release 3 - its declaration's statement: D417's eight items and D419 (3) to (5); D419 (1)'s nine pre-app dumps and the rehearsal dump, kept by D425 because they may hold the real PDFs of 2026-11-20 (D352); D409's no restore point, the lead's decision, not put to him; page memory up to 6 PDFs a tab; D-R2-49's bench gates weaker than their names and D-R2-51's four test-guard gaps; release 2's class-b Word refusals - with this declaration's What is not claimed, the specification's open items (section 12), and release 3's additions (FEATURES-SPEC 9.3's ePHI evaluation): more sends of the same document where the search is on, installed off at this install (the lead's D-X-140 (3)); quotes stored in FoundAnswer; the corrected date of service kept beside the typed one; D429's flag (uploads made from real charts may hold identifiers; no Anthropic BAA signed); D-X-98's pre-existing answers-block risk, told; D-X-130's and D-X-141 (3)'s recorded limits; never asked (the
lead's decisions-11, item 2; D458), and told in its one line of the install message only where AUTO_ANSWER is not off
(with AUTO_ANSWER off, as at this install, that line does not arise: the lead's D-X-140 (3) and D-X-143 (6)):
not told as a line of its own: with AUTO_ANSWER off, decisions-11 item 2's line does not arise and the install message carries no BAA line (the BAA sentence dropped with the agent's: the lead's D-X-140 (3) and D-X-143 (6)); that message (2026-11-30T16:51:50.733Z) tells D-X-98's risk, the recorded limits and D-X-163 (2)'s two incident-path gaps, not the residual list whole; not asked (D458); the owner's replies since, verbatim: "can you tell me berifly what happening" (2026-11-30T16:53:00.378Z) and "so whats next?" (2026-11-30T16:55:29.086Z), each a question, answered (2026-11-30T16:53:17.684Z and 16:55:35.833Z), neither an acceptance nor a refusal; no acceptance by them is on record.

## Stop conditions

These stop the act before the next phase, or, where written, lead to a switch-back (FEATURES-SPEC 9.8, with release 2's
that still apply: D-X-78, release 2's final rules; "the lead's ruling" below is release 2's lead's, as at the head):
- Any phase exiting non-zero; pre_app_r3.sh ending PRE-APP STOP. A read-only step that stopped is judged; when what
  stopped it lies outside this release and is over (a co-tenant's deploy or restart, an answer that was lost), it runs
  again under a new TAG: preflight; pre_app_r3.sh, after a preflight under the same new TAG (act_r3.sh refuses app on a
  preflight older than an earlier pre-app reading: the lead's ruling R3P-4), but not over a moved row or another count
  (below); verify, after a preflight (TAG), since it compares with the newest one; a verify that stops on CPT Studio's
  own state is decided as a live-check failure is (the last condition). post_check_r3.sh reads icd10cm's, passages',
  license-note's and verify's newest receipts: none of them ok, or out of that order after app, is a finding there too
  (release 2's review scripts-5); a verify that compared with a preflight taken after app ended is named there, and what
  app changed among the items verify alone reads is then judged by hand.
- A pre-app count other than declared: a compared row moved since the Baseline reading is a stop, before any phase when
  the reading taken again before preflight shows it (baseline_diff_r3.sh: BASELINE STOP), and after that at
  pre_app_r3.sh (one upload, decision or export ends it PRE-APP STOP, and a further run with TAG cannot pass; a console
  view of a record does not, since it writes only a read record and session state, rows set aside under Baseline);
  after such a row the act goes on only under a new declaration with the baseline read again, image run again under it
  (the lead's ruling R2P-5). The coding rows (Baseline) are the declared exception: they may move as a member's finished
  coding moves them, each moved row named, and the counts are then judged against the reading pre_app_r3.sh kept (the
  lead's ruling Q7). A host daemon-reload since the reading (db_cgroup memory.swap.max max) is decided under a new
  declaration.
- A table of section 6 (studio_codinground, studio_providerrun, studio_codinganswer, studio_user) more than 100 times its
  declared rows (at most 100 for one declared empty).
- A stored state with a round outside today's eight (encounters_round_state_outside_eight above 0; D-X-78 (d) keeps it).
- A job queued or running, or a send in flight, at baseline_diff_r3.sh (BASELINE WAIT, whatever the declared baseline
  held: the lead's ruling R2P-6) or pre_app_r3.sh: a wait, never a declared pause (D-X-78 (c)) - the same read again once
  it has ended and the window is quiet (a preflight, then pre_app_r3.sh, each under the same new TAG: app compares with
  the newest preflight only after its migrate, and act_r3.sh refuses app on a preflight older than a pre-app reading
  made before the one it runs on - the lead's ruling R3P-4), which can pass when only the coding rows moved, as a
  finished coding moves them (the lead's ruling Q7).
- The web's database connections before app other than release 2's web holds them (D-X-78 (a)): more than 4, one older
  than the web container, or one older than 3,600 s by more than 900 s (PACKAGE-NOTES.md R3-N5: the margin the lead
  confirmed, D-X-85).
- The database's own cgroup reading anything but memory.swap.max 0 and memory.max 536870912 at pre_app_r3.sh (verify
  would refuse after app; this act has no db phase): decided under a new declaration. The Baseline block's db_cgroup rows
  are read with that in mind before the commit.
- pre_app_r3.sh reading any pending migration set other than exactly 0022_r3_icd10cm to 0028_r3_run_lookups (seven), or
  release 3's tables present before app, or migrate in app applying anything else; `migration_verdict` not safe (the
  image phase refuses).
- A migrate failure other than a lock timeout.
- Any non-200 sample in app's availability record (S1 to the end of S5).
- An icd10cm import whose counts or hashes differ from the pins, or a read-back other than declared (9.8): the installer
  stops; the releases imported before it stay imported, and the phase runs again only with its recorded decision
  (RERUN_DECISION_FILE) after a newer preflight - at once with ICD10 `on` (ICD10 on; the lead's D-X-93), which is
  not switched off in an incident (a new reviewed change and app phase would be): the rounds coded meanwhile are judged
  by the next stop.
- **The rounds coded before the read-back** (the lead's D-X-93): post_check_r3.sh lists by id every round coded with
  ICD-10 on whose coding overlaps app's S1 to the end of the newest successful icd10cm run, whose last step is the
  read-back (expected none): any one is a stop and judge - each was checked against no list or a partial set - whose
  remedy is coding those synthetic rounds again after the read-back, recorded in the act's report.
- **Switch-back:** the web or worker restarting within its first 10 minutes (FEATURES-SPEC 9.8), or the web container
  killed for memory (D-X-78 (d)) - post_check_r3.sh's web read: RestartCount, OOMKilled, Running and StartedAt against
  S1, and memory.events oom_kill, only what the kernel and Docker report, never a line a client's text can write (the
  lead's ruling R2P-2); its worker read the same against S4. The web's gunicorn processes from the kernel's process table
  other than one master and four workers, each started by S3: a stop until judged, never a switch-back by itself. The
  worker killed for memory, or restarted, after its first 10 minutes (S4 + 600 s): a stop until judged, the lead's call
  (post_check_r3.sh names both).
- **Stop and judge (9.8's 5xx, as the lead's ruling R3P-1 makes it; D-R2-55's COUNT, D-X-78 (d)):** any 5xx release 3's
  web answered in its first hour, from S3, to a request other than /health/, on either host it serves or any other the
  vhost logged, or a line whose status cannot be read (`access_report_r3.sh act`: a count, never a rate, stricter than
  9.8's "a 5xx rate in the first hour above the hour before"; both windows from app's receipt; the hour before printed as
  context only; every request to /health/ set aside in both windows by the path nginx logged, its count and 5xx printed
  and each 5xx listed (the lead's ruling R2P-1); every rotated file of the log read; the status from the server's own
  field, so a crafted path cannot shift it): an incident, in which the lead decides switch-back or not, recorded, before
  anything else. Its "cannot tell" (exit 3) is a stop until the windows are read whole, never a pass.
- An undeclared difference in the post-check. That is the finding (§2.5's rule), never explained away - apart from a
  member's own activity, identified from the audit events and the record tables and named in the report.
- A changed clinical count: app's install counts other than the reading app ran on (pre_app_r3.sh's kept reading, by
  its path and sha256: the Baseline block's rows but for the set-aside rows and the coding rows its PASS log names; the
  lead's rulings Q7 and R2P-4), or a compared count after.
- The four settings other than the line above in app's receipt, the running web's or the running worker's environment
  (post_check_r3.sh's release-3 reads); act_r3.sh refuses app before it when the revision's constants differ from it.
- AUTO_ANSWER other than off without exactly one line of its own naming D-F-45's confirmation, `D-F-45 confirmation: the
  owner's confirmation at <time> ...` or `... the Anthropic BAA signed at <time> ...` (above) - its time a real one with
  an offset, not in the future and not later than this declaration's last commit (package repair round 2) - or
  AUTO_ANSWER auto at this
  install (D-F-43): act_r3.sh refuses app (exit 9, the door never called) and post_check_r3.sh refuses (exit 2) - the
  lead's D-X-88 (2).
- A phase up to app refused because icd10cm's six arguments would be (a time still a placeholder, not in act_r3.sh's form
  or refused by the installer's own retrieved_at_problem; an archive not a regular file, or not at its ICD10CM_FILES size and sha256 since the
  package review of 2026-11-30, scripts-3: act_r3.sh checks them at
  every preflight while no app has run (the first and step d's after-converter one among them), image, converter and
  app, and at icd10cm itself, exit 10, the door never called - package review round 1, scripts-0): nothing
  has changed; the times are filled again from the download receipts, act_r3.sh's sha256 moves, and the act goes on only
  under a new declaration naming it. `revision_check_r3.py icd10cm` (RUNBOOK-r3.md item 8: the revision's own
  parse_args and act_r3.sh's own form check on each time) ends ICD10CM ARGUMENTS OK before this commit.
  At icd10cm itself the refusal comes after app's switch: ICD-10 serves with no list (D-X-93's gap). No log is written,
  so RERUN_DECISION_FILE is refused ("no earlier run to repeat"), and a new declaration would leave post_check_r3.sh no
  app receipt naming it (exit 2): what the refusal names is put right - an archive back at its ICD10CM_FILES size and
  sha256, the same bytes, so the three times stand and act_r3.sh's sha256 does not move (a time cannot change there
  unseen: act_r3.sh's package-as-run check refuses first, exit 9) - and icd10cm runs again at once, as a first run,
  under this declaration (package review of 2026-11-30, round 3, truth-3).
  A put-back archive keeps its recorded retrieval time - the download receipts' 2026-11-30T00:28:06Z (FY2026-October),
  00:28:07Z (FY2026-April) and 00:28:08Z (FY2027) -: the pins are bytes and sha256, not a clock (the lead's D-X-151).
- An encounter's stored state changing in app.
- The citation not success in both views; a held declaration found and not judged jointly or deferred by name here.
- Preflight BLOCK (the health check), or the installer's preflight refusing. Every run of the health check from this
  declaration's commit to the act's report is report-only: none of its auto-fixes is run (no restart of a QuillMD
  container, no build-cache prune). A QuillMD container it reads unhealthy, or a host it reads 502, 503 or 504, is a stop,
  decided by hand; a yellow flag alone (disk, memory, load, swap) is not. Release 3's QUIET-HOLD stands from before
  window step a until step g has passed (D-X-89's rule; RUNBOOK-r3.md, the window; the lead's D-X-152).
- The door's ceiling reached.
- A script of the package not the one "The package as run" names (sha256, first 16): act_r3.sh refuses a changing phase
  (exit 9) and records the difference in a read-only phase's or a switch-back's log; post_check_r3.sh refuses (exit 2)
  when post_check_r3.sh, live_check_r3.py, access_report_r3.sh or baseline_r3.sh (scripts-2) is not as named; access_report_r3.sh is compared before
  the runbook's steps h and j (release 2's review round 2 truth-8; round 3 truth-1).
- The window (Monday 2026-11-30 20:00 to 21:00 UTC (Monday 2026-11-30 12:00 to 13:00 Pacific, PST), chosen by the lead away from the maintenance's due times read before the hour was told, and
  told to the owner, not asked, in the message of 2026-11-30T16:51:50.733Z whose words name it - the one message that also
  carried the class-b and class-d items - or, when a continuation or the baseline's maintenance rows moved the hour, a
  one-line message of its own, the last of its turn, telling him the new hour (the lead's rulings Q2 and R3P-6; every
  hour told to him for this install, each with its message's time: one hour, never moved: Monday 2026-11-30 20:00 to 21:00 UTC (Monday 2026-11-30 12:00 to 13:00 Pacific, PST), told in the install message of 2026-11-30T16:51:50.733Z, whose When line opens "**When:** Monday 2026-11-30 20:00 to 21:00 UTC (Monday 2026-11-30 12:00 to 13:00 Pacific, PST). The install itself takes about 14 minutes."; the same hour, not moved, in the session's answers to the owner's two questions after it (2026-11-30T16:53:17.684Z: "**Release 3 installs today, 20:00–21:00 UTC.**"; 2026-11-30T16:55:35.833Z: "3. **20:00 UTC:** install release 3, about 14 minutes."); the hour placed by the maintenance read just before the message (2026-11-30T16:50:30Z: last_maintenance_daily 2026-11-29T19:05:50Z, last_maintenance_weekly 2026-11-25T19:04:14Z, jobs 0), which puts no due time inside it (the daily's next 2026-11-30T19:05:50Z, before it; the weekly's next 2026-12-02T19:04:14Z)): no changing phase up to app
  starts after its end (the act then ends and a new declaration names another hour, told to him the same way), but for
  switch-back and rollback-app, the incident paths. Once app has ended exit 0, the phases after it are completed
  whatever the hour. When app has not started within 15 minutes of PRE-APP PASS, preflight and pre_app_r3.sh run again
  first, each under a new TAG, pre_app_r3.sh at once after its preflight (act_r3.sh refuses app on a preflight more than
  900 s older than the pre-app reading it runs on: D-X-78 (b)).
- The told items (above: the features as installed, FEATURES_NOTICE, with the residual risk's one told line where
  AUTO_ANSWER is not off - the lead's decisions-11, item 2; D468's front-page line where AUTO_ANSWER is off (the lead's
  D-X-159); class b - ICD-10's added time, with ICD-10 on, and the
  questions' delay as measured (the one not
  measured said so: the lead's D-X-146 (4)), release 3 not bench-measured, the Excel notice in its one line (no Excel
  download in this release, the export still to come as its own small release: the lead's D-X-146 (2)), no internet
  search and no coding-rules library, D-F-17; the Spending tab's one line (not in this release either, and where it
  comes: the lead's D-X-156);
  class d - the cost per document, the paid program's total against his $20 and D463's $40 past it (the lead's
  D-X-121), the runaway residual's one line (the lead's D-X-157), the throughput change; the recorded limits' four
  lines, D-X-130's three of the DX texts, the gate's ICD-10 families no scored gate document can show and D-X-110's
  two, the judged run's formats and what six AI-checked notes cannot show (the lead's D-X-146 (3) and (6), and his
  D-X-158); D-X-98's
  pre-existing risk) not told to him, on the record, before the commit of this declaration (told, not accepted: class b
  under the recorded standard D428, C10; the paid total under D436 and D463 (D-X-121); the cost per document and the
  throughput under
  D-F-29, told with no question - D458, the lead's decisions-11, item 3 - never D422, the lead's D-X-86); or
  told in a message that did not end its turn, this one or a one-line message
  that told him a moved hour; or carrying anything that asks.
- **The owner objecting** to a told item or the hour when told: the act does not start under this declaration, his words
  recorded, and it waits for his next word under a new declaration (the lead's rulings Q2 and R3P-2). The message needs
  no answer, so his reply can come at any time: an objection that comes once the act has started stops it before the
  next phase up to app, his words recorded. An objection that comes once app has started does not stop the post-install
  readings - icd10cm (data only; a switch-back keeps it), passages, license-note, verify, the live check,
  post_check_r3.sh and access_report_r3.sh act run and judge as written - his words are recorded, and it opens an
  incident in which the lead decides switch-back, recorded in the act's report (no class-c question is sent at this
  install: D458, the lead's decisions-11, item 9 (d)).
- **The residual risk, told:** "The residual risk, dated, for the security official" (above) is never asked (the
  lead's decisions-11, item 2; D458), and told where AUTO_ANSWER is not off: its one told line - switching the agent on before an Anthropic BAA is his risk as
  the security official (FEATURES-SPEC section 12), the live site synthetic-only by his directive and D425 while D429
  flags uploads made from real charts - is then in the install message (FEATURES_NOTICE), and
  its absence is the told items' stop above; no acceptance is sought, so none is a stop (RESIDUAL_RISK_ACCEPTANCE
  records it told and not asked; with AUTO_ANSWER off, as at this install, the line does not arise - the BAA sentence
  dropped with the agent's, the lead's D-X-140 (3) and D-X-143 (6) - and RESIDUAL_RISK_ACCEPTANCE records it not told as
  a line of its own, and not asked); his objecting to it is the objection stop above. Release 2's own rule - put to him, a
  refusal or no answer a stop (release 2's review round 2 owner-4); not put to him, the session's reading of D422, D427,
  and specification section 11, no stop - gives way here to decisions-11.
- The paid revision not standing: `paid_stands_r3.sh` on the revision not ending PAID STANDS (a file other than a
  document changed since the revision the paid program ran on): every recording is replayed through the merge commit,
  free, and the free table run again, before this declaration is committed (D-X-39 step 5; D-X-78 (e)) - after any
  reviewed change item 1 landed, its one replay (the lead's D-X-119).
- **A feature named on without its judge verdict PASS** (the lead's D-X-105, its lines read as his D-X-140 reads them;
  decisions-11, item 9 (a)): the settings
  line naming ICD10 `on` while the judge's own lines, read through the two readings the program's rulings make (the
  lead's D-X-140 (1) and (2)), do not show exactly this - the summary line's ICD-10 verdict PASS, or FAIL whose only
  cause is D-X-138's excluded row, every other ICD-10 gate PASS (it then reads PASS, the row reported apart: D-X-138,
  D-X-120 (3)'s precedent); the format pair PASS, or FAIL whose only reason is A5 not shown (it blocks only the
  auto-answer's A4 and A5, never ICD-10: D-X-120 (1)); invalid documents 0; within the ceiling (the judge's committed
  $20 on run 3's ledger, the program's total inside D463's $40: D-X-121, D-X-135) -; or AUTO_ANSWER `show` while it
  does not read `auto-answer PASS` (that verdict holds A1 to A8 - the format pair's A4 and A5 among them, D-X-120 (1) -,
  the coverage of every decision-point kind - 8.4 step 7
  -, the unmapped rows, the pairs, the slots and INVALID) or while it does not read `ICD-10 PASS` (the lead's D-X-116:
  the auto-answer gates were measured with ICD-10 on, so `show` with ICD-10 off is an untested setting), read through
  D-X-138 as ICD10's is; or either while the format pair is INVALID (D-X-120 (1); D-X-77 (2)'s exit code, 0 only with
  all three PASS within the ceiling, recorded verbatim and never read alone), each read from PAID_VERDICTS, the judge's
  verdict lines verbatim with the two readings named beside them - never from the
  named gates alone, nor through a reading the rulings do not make: any other FAIL (a needed pair not sent among its
  causes), INVALID or INSUFFICIENT is a failed gate, whatever
  I1 to I9 and A1 to A8 read: this declaration is not committed. The remedy is the reviewed change of that constant to
  `off` - of both, when ICD10 does not stand so (D-X-116; D-X-140 (2)) - on the integration branch before runbook item 1's
  merge (D-X-106 (4)), taken straight to the merge: its one replay is paid_stands' through the merge commit, free, with
  the free table run again (PAID_TO_REVISION; the lead's D-X-119); FEATURES_NOTICE, D45_CONFIRMATION and
  HIPAA_SEARCH_STATE then take that feature's gates-failed wording, or D-X-116's (PLACEHOLDERS.md). AUTO_ANSWER is
  `off` so at this install (the lead's D-X-140 (3): its coverage cannot pass, D-X-131 and D-X-137), with that wording.
- **The structural pair, with FEATURE_SPECIALTIES `all`** (the lead's D-X-92, D-X-106 and D-X-117; decisions-11, item 9
  (b)), sent last (D-X-106 (1): the format pair, then the gate pairs as the judge needs them, then S1), booked as pair S1
  in the paid ledger (D-X-104). **S1 refused by the ceiling check** (not sent: report.ceiling_check, the total so far plus
  the costliest pair past $20) is no stop: FEATURE_SPECIALTIES stays `all` (D459, the owner's own words), told as a
  recorded limit - no paid structural check in neurosurgery or orthopedic surgery, their evidence the free suite's
  every-category tests - in PAID_STRUCTURAL_PAIR and FEATURES_NOTICE; nothing past $20 is spent and no question is asked
  (D-X-106 (2)). Since D463 a send past $20 is checked by the lead's arithmetic against a working ceiling of $40, so S1
  is refused by a ceiling only past $40 (the lead's D-X-121 (3)). **Every other way S1 ends short** is no stop either, and no question (the lead's D-X-117): **S1 half
  sent** (its second document refused by the ceiling check before it) or **not sent for any other reason** (an upload
  that failed before it was booked retried once, only if the ceiling check allows it) keeps FEATURE_SPECIALTIES `all`,
  told as a recorded limit naming each specialty with no paid structural check, and a sent document's four structural
  checks are judged and each named. **S1 sent and failing any of its four structural checks** (a round that does not
  end, a reply read as an answer that is not canonical, D-X-83; a diagnosis without its official-list state; a found
  answer without a located citation), a half-sent S1's one document among them, is a defect of the every-category path:
  this declaration is never committed with `all` (D-X-106 (3)) - the remedy is a reviewed fix and a new revision, or,
  with no fix ready for the install, FEATURE_SPECIALTIES `gastroenterology` by a reviewed constant change, told, the
  every-category fix then the next item; either lands on the integration branch and goes straight to the merge, its one
  replay paid_stands' through the merge commit (the lead's D-X-119). **With both features off**, S1 is not needed: no
  stop (D-X-117). Each judged before runbook item 1's merge, any change landed on the integration branch first (D-X-106
  (4)); PAID_STRUCTURAL_PAIR and FEATURES_NOTICE say which branch holds: S1 passed, sent whole in run 3 with its four
  structural checks passed in neurosurgery and orthopedic surgery, so `all` is kept (the lead's D-X-140 (4)).
- The Baseline block without a last_audit row holding a time (RUNBOOK-r3.md item 9; release 2's second rehearsal's G4):
  this declaration is not committed until the lead has decided; post_check_r3.sh lists no audit events without that row.
- The rulings this declaration cites not recorded in the tracked archive (D-F-1 to D-F-55, D-X-35 to
  D-X-163, the lead's decisions-2 to -34: RULINGS_RECORD, under Authority), or
  `revision_check_r3.py rulings` at the revision not ending RULINGS RECORDED - every D-X ruling the revision's cpt-studio
  cites and every one a lead's decisions file holds recorded there - or, for a ruling recorded after the merge, at a
  docs-only commit holding the revision, both commits named in RULINGS_READ (package repair round 2) -, every decisions
  file named (package review round 1, truth-1): this declaration is not committed (RUNBOOK-r3.md item 4).
- `revision_check_r3.py a2` at the revision not ending A2 IN THE REVISION (studio/jobs.py's PURPOSES holding the answer
  purposes, DECIDING_PURPOSES the coder's two, CODE_STALE_SECONDS 5400, the code job reaching the answer step and the
  automatic round's top-level create (since package repair round 2; its guards read not by a2 but by the suite's
  behavioural test of policy P1, which its line cites: repair round 3), ops/install.py's undo and close settling jobs.PURPOSES: the lead's D-X-88 (1), PACKAGE-NOTES.md R3-G7): this
  declaration is not committed, since its sentences about the answer step describe A2 (RUNBOOK-r3.md item 7).
- The browser speed gate not all passed on the revision: `ops/test_viewer_speed.cjs` on the merge commit (runbook item
  1) with `# pass` other than `# tests`, `# tests` under 18 (18 at a680d837b and at 2dc1ee439), or any test failed,
  cancelled, skipped or todo, or run in a worktree whose head was not the merge commit or whose status was not empty, or
  run without release 3's QUIET-HOLD set (D-X-75: package review of 2026-11-30, round 3, truth-2) - a
  run where V16 alone failed allows one re-run, both recorded, and the re-run must pass whole: this declaration is not
  committed (the lead's ruling R4P-1 and decision RH-7; D-X-75). The walk's browser floor not met (F14, D-X-76: at least
  105 tests plus release 3's new ones, 0 failed, 0 skipped): likewise.
- The final full suite on the merge commit (SUITE_RESULT, runbook item 1) without its last run passing whole on a
  quiet host (release 3's QUIET-HOLD set (D-X-40; D-X-75) and no other workflow's program running), or with a run that did not pass
  recorded without its failing test and its cause named from its log: this declaration is not committed (the
  lead's D-X-144; package review of 2026-11-30, round 2, truth-0).
- The walk document not checked: `walk_check_r3.sh` at the Baseline reading not ending WALK DOCUMENT OK - its id one of
  the walk's recorded synthetic documents (D361; D-X-78 (f)) and the document made by one of its practice's agent
  members, never only a document that exists (the lead's ruling R3P-5): the walk's other recorded document is named
  before the commit; if both fail, a new walk document is a package change under a new declaration, walk_check_r3.sh's
  and live_check_r3.py's one list updated - there is no live check without a walk document (the lead's rulings Q9 and
  R4P-3); a document a member uploaded is never a walk document.
- quillmd.com, www.quillmd.com, app.quillmd.com or pro.quillmd.com changing its answer or certificate, or
  app.quillmd.com's health; admin.quillmd.com answering anything but the console's 302 to /login/ with the cpt-studio
  certificate.
- A TLS finding is recorded and reported, never a stop (D27).
- The live check failing, or the post-check finding a difference: judged, then reported. A defect found there is fixed
  and installed under a new declaration, or the site is switched back. It is never patched in place.
