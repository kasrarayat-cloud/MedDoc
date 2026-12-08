# CPT Studio release 4 (706f9221a313 to 10120c4399f6): the install of 2026-12-02 and the live check

Release 4 — the owner's new customer dashboard and operator console in their designs, release 3.1's AMA line and
D481's first-password fix, and billing ($8.00 a document, payments recorded by an operator, no payment company) built
and installed **OFF** — was installed on cpt.quillmd.com and admin.quillmd.com on 2026-12-02 between 22:24Z and
22:53Z, by the lead (session 799ffbc5), under the ruled declaration
`docs/foundation/mutations/20261202-cpt-studio-release-4-install.md` (committed `7f93158ef` at 21:59:44Z, merged as
`ead47e5f`, PR #1553). Every phase ran through `scripts/run-ruled-mutation.sh` from the detached act checkout
`cpt-r4-act-20261202`. The blue/green switch took 2 min 31 s with 291 availability samples, none other than 200; no
session ended; the post-check found no unexpected difference; no 5xx in the first hour.

**Not asked: D458.** The owner was told, not asked, at 20:41:58Z (the window, billing off and why, the AMA line and what
holding it costs, the first-password fix, the switch-back and its reconcile case, the upload span, the held billing
limits); no reply was on record before the commit.

## The revision and its citations

- Release: `10120c4399f64029656106fc668859cb72cb3e20`, PR #1551's merge commit (main at `78a1073e` merged in: release
  3.2 carried unchanged), image `cpt-studio:10120c4399f6` (`sha256:8a763b1870b8…`), replacing release 3.2's pair
  (`706f9221a313`, image `f1510e4bb15b…`, kept for the switch-back).
- Migration `0029_r4_billing` alone: five new tables, their constraints and indexes (migration_safety: 24 migrations,
  all safe; 0029 safe for its 19 reasons). `studio/jobs.py` and `studio/fable/**` byte-identical to release 3.2's.
- Settings: `CPT_STUDIO_ICD10=checker`, `AUTO_ANSWER=off`, `ANSWER_EFFORT=high`, `FEATURE_SPECIALTIES=all` (release
  3.2's); `CPT_STUDIO_BILLING=off`, `CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`; payment mode none; no `CPT_STUDIO_CMS_FACTS`.
- Citations, each read by full sha and by branch: the revision `10120c43` — `cpt-studio` success (46956857613), `CI`
  success (46956858110), `secrets-scan` success (46956857644); the declaration's merge `ead47e5f` — `CI` success
  (46984507495), `secrets-scan` success (46984507525), read to completion before pre_app.

## Measured before the declaration

- **The rehearsal** on the PR's head `c536981ec` (standing for the merge commit: `cpt-studio` and `scripts` identical):
  PASS — 18 gates, 0 failed; billing 10 of 10; back and again clean; every load sample 200; by hand, R4_INDEXES_AFTER
  23 and the walk reading's 67 statements; `--billing off` itself was not rehearsed (its forward ran enforce).
- **The final full suite** on the merge commit, three runs under suite slot 2: run 1 lost nine browser launches to the
  lead's harness copy (its `bin/node` shim, which lifts the 6 GiB address-space cap for node and its browsers, was not
  copied); run 2 met one pre-existing race (`test_second_factor`'s concurrent failures deadlocking in
  `session_store.lock_accounts`, code unchanged since release 1); run 3 passed whole — Django 118 modules, 3,054 tests;
  ops 1,333 (serial, as CI runs it); verification 41; app 283; billing 105; the browser walk 166 of 166; the CI
  script's checks 19 of 19.
- **The package:** 662 of 662 checks and 79 of 79 mutants; five review rounds, the last with no high or medium.
- **Two independent read-only checkers** (PLAN 6.4) read the filled declaration: nothing blocking; their minor points
  were amended in its prose before the commit.

## Before the first phase

The test copies were already down (no `cptg-*` running); the expected-deltas file made by the post-check's own reader
(12 rows); the health check report-only (yellow disk 83% and swap, no stop); release 4's QUIET-HOLD set; both suite
slots free. The database's swap limit read `0` / `536870912`, and `baseline_diff_r4.sh` ended **BASELINE PASS** (240
rows exactly; nothing moved since the declared baseline of 21:42:58Z but the clock).

## The act, phase by phase (UTC, the logs' own times)

| phase | start | end | exit |
|---|---|---|---|
| preflight | 22:24:45 | 22:24:57 | 0 — tree "descendant-without-runtime-change" |
| image | 22:25:09 | 22:25:36 | 0 — `cpt-studio:10120c4399f6` |
| converter | 22:25:45 | 22:25:57 | 0 — replaced, healthy, no network |
| preflight (`after-converter`) | 22:26:03 | 22:26:14 | 0 |
| — the declaration merge's CI read to completion (22:49:02Z); the after-converter preflight then over 900 s old — | | | |
| preflight (`before-app`) | 22:49:21 | 22:49:32 | 0 |
| pre_app_r4.sh (`before-app`) | 22:49:32 | 22:49:36 | **PRE-APP PASS** |
| app | 22:49:48 | 22:52:39 | 0 — S1 22:50:01.5, S2 22:50:05.0, S3 22:50:06.8, S4 22:50:10.6, S5 22:50:20.3, S6 22:52:31.2; 9151 → 9150; 291 samples, 0 not 200; migrate one attempt |
| passages | 22:52:52 | 22:53:08 | 0 |
| license-note | 22:53:08 | 22:53:19 | 0 |
| verify | 22:53:20 | 22:53:31 | 0 — co-tenants and app.quillmd.com unchanged; billing off; TLS policy's two standing findings (D27), as release 3.2's |

No billing-grant ran (billing off).

## The scan and the live check (steps 11.7 and 11.8), and the two judgments

- **The scan, judged.** As the runbook wrote it, `ops/scan_customer.py` was given the walk agent's installer
  credentials document, whose one account sits in an `accounts` list; the scanner takes a flat `username`/`password`
  file and exited 2 before making any request. A defect in the runbook's argument, not a live finding. It ran with the
  same account's flat document (the one the 2026-11-22 physician-PDF release's scan used): **"customer scan of
  https://cpt.quillmd.com as review-agent: pass"** (22:55:43Z), GET only, no document opened. The live check holds the
  scan's signed-in account to its own, so another account could not have passed.
- **The live check, judged.** `live_check_r4.py --billing off` (no upload): **60 of 61** passed. The one failure — "the
  page shell names this tree's billing.js" — is the check's own defect: its static-address pattern drops the extension,
  so the billing stylesheet `billing.7d46e2381f04.css` is counted beside `billing.27bb41769d71.js` and the list can
  never equal one name. Reproduced with the check's own pattern on the page's four addresses; the md5 of the tree's
  `billing.js` is `27bb41769d71`, the script the page names and the server answers 200. No incident; release 4 stands.
  (`live_check_r4.py` was not edited: the post-check holds its sha256.)

## The post-check (step 11.9)

`post_check_r4.sh` at 23:00:30Z (after S1 and S4 plus 600 s): **exit 0, unexpected differences 0** — comparison,
health, co-tenants, ingress, release-1 controls, release-2/3/4 reads, counts, the record equation and phases each exit
0. Health ok, serving the revision (digest `d0b226dd999f0105`); quillmd-cpt the revision's stage for 9150; the database
container as declared (`1c5498b3aacc…`, no restart); 0029 applied, 23 indexes on release 4's five tables, none
invalid; the web started at S1 and the worker at S4, no restart, `oom_kill 0`; the declared feature and billing
settings in the receipt, the web and the worker; release 3.2's image kept; app's clinical counts equal to the reading
it ran on (226 encounters, 137 coded); `studio_billingaccount` 0 (billing off writes nothing).

## The first hour (step 11.10)

Release 4's QUIET-HOLD lifted at 23:00:52Z. `access_report_r4.sh act` after S3 + 1 h (23:50:30Z): **no 5xx** from
release 4's web in its first hour to any request but `/health/` (the hour before: 0, context only); `/health/` after
the availability record: 0.

## Rollback

Not needed. The switch-back (release 3.2's pair in its own modes, its web back on 9151) stays available; its limits are
the declaration's.

## Notes for the next release

- **The scan's credentials:** the runbook should name the walk agent's flat credentials document for
  `scan_customer.py` (the installer's document is the live check's).
- **The live check's billing.js check:** match the `.js` extension, so the billing stylesheet is not counted.
- **The binding "package as run" paragraph** says "a difference a stop"; `act_r4.sh` stops changing phases and records
  NOT-AS-DECLARED for read-only ones (the Stop conditions section is exact) — reword it in the next draft.
- **The final suite's harness:** copy a harness whole (its `bin/node` shim included), and check every path its
  environment script names before launching.
- **Pre-existing, for the pending list:** the second-factor deadlock under concurrent failures of one pending sign-in
  (a lock-order fix in the session store, its own release).
- **Billing on** is its own declared act once a money round ends with every verified finding LOW (R4-26 (3)).
