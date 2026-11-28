#!/usr/bin/env bash
# CPT Studio gates: Django system checks, migration drift, the full Django suite
# (discovered from tests/, never an explicit list), every ops unit-test suite, the
# browser walk's own tests and a dependency audit. Synthetic data only; nothing is
# sent to the coding service and no production service or host configuration is
# touched. Needs a disposable PostgreSQL and the CPT_STUDIO_* variables the
# workflow sets.
set -euo pipefail
repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
python=${CPT_STUDIO_CI_PYTHON:-python3}
if [[ "$python" == */* && "$python" != /* ]]; then
  python="$repo_root/$python"
fi

: "${CPT_STUDIO_SECRET_KEY:?Supply a synthetic CI secret}"
: "${CPT_STUDIO_DB_PASSWORD:?Supply the isolated CI database password}"
# CPT_STUDIO_CODING_MODE is the one setting that sends anything (studio/fable/client.py).
if [[ "${CPT_STUDIO_CODING_MODE:-disabled}" != disabled ]]; then
  echo 'The CPT Studio gates run with CPT_STUDIO_CODING_MODE=disabled only.' >&2
  exit 1
fi

cd "$repo_root/cpt-studio"
"$python" manage.py check
"$python" manage.py makemigrations --check --dry-run

# Django and unittest report success when discovery finds nothing, and their
# "Ran N" counts SKIPPED tests too, so a suite that vanished (a renamed package, a
# broken __init__) or whose every test is skipped would pass silently. Each
# runner must show more tests ran than were skipped.
require_ran() {  # <log> <label>
  local count skipped
  count=$(sed -nE 's/^Ran ([0-9]+) tests? in .*/\1/p' "$1" | tail -n 1)
  skipped=$(sed -nE 's/^(OK|FAILED) \(.*skipped=([0-9]+).*\)$/\2/p' "$1" | tail -n 1)
  if [[ -z "$count" || "$count" -le "${skipped:-0}" ]]; then
    echo "$2: no tests ran (ran ${count:-none}, skipped ${skipped:-0})." >&2
    exit 1
  fi
}
log=$(mktemp)
trap 'rm -f "$log"' EXIT
"$python" manage.py test tests --noinput 2>&1 | tee "$log"
require_ran "$log" 'CPT Studio Django tests'
# Release 2 (R2-3, D358): tests/test_request_identity.py pins what the coder is sent and the coding files' blob ids.
# The suite above ran it among the rest; here each of its tests must run and pass with none skipped (this is a git
# checkout, so its blob test reads HEAD too), so the pin cannot leave the gate by vanishing or by a skip. The run is
# judged by its summary - a bare 'OK' rules out a failure, an error, a skip, an expected failure and an unexpected
# success - and each pinned test by its id being in the log: a docstring or a test's own output moves its status off
# the id's line (refutation round 1, gates[4]).
require_request_identity() {  # <log>
  local pinned
  for pinned in TheCoderIsSentWhatRelease1SentTests.test_the_settings_are_those_the_pins_were_measured_at \
      TheCoderIsSentWhatRelease1SentTests.test_each_request_is_release_1_s \
      TheCoderIsSentWhatRelease1SentTests.test_each_request_goes_on_the_wire_as_release_1_s \
      TheCodingFilesKeepTheirBlobsTests.test_each_file_on_disk_is_release_1_s_blob \
      TheCodingFilesKeepTheirBlobsTests.test_git_s_head_names_the_same_blobs \
      TheCoderIsSentRelease3sDiagnosisRequestsTests.test_the_out_of_scope_workspaces_are_sent_release_1_s_requests \
      TheCoderIsSentRelease3sDiagnosisRequestsTests.test_each_request_with_icd10_on_is_pinned \
      TheCoderIsSentRelease3sDiagnosisRequestsTests.test_each_request_with_icd10_on_goes_on_the_wire_as_pinned \
      TheCoderIsSentRelease3sDiagnosisRequestsTests.test_each_request_with_icd10_checker_is_pinned \
      TheCoderIsSentRelease3sDiagnosisRequestsTests.test_each_request_with_icd10_checker_goes_on_the_wire_as_pinned \
      TheCoderIsSentRelease3sDiagnosisRequestsTests.test_with_icd10_checker_and_no_release_installed_each_request_is_icd10_on_s; do
    if ! grep -qF "(tests.test_request_identity.$pinned)" "$1" || ! grep -qx 'OK' "$1"; then
      echo "The request identity pin (R2-3): $pinned did not run and pass, or a test of it failed or was skipped." >&2
      exit 1
    fi
  done
}
PYTHONUNBUFFERED=1 "$python" manage.py test tests.test_request_identity --noinput -v 2 2>&1 | tee "$log"
require_request_identity "$log"

# Release 3 (D-X-42; the lead's decisions-2 U-Q5, decisions-4 "CI must-run" and decisions-5): every lane's pin tests,
# as named in its NEEDS.md, run here by id, and each must run and pass with none skipped, so that no pin leaves the
# gate by vanishing, by a rename or by a skip. The run is judged as require_request_identity judges its own: a bare
# 'OK' summary and each id in the log. Lane C's F2 request pins and its C-Q8 relation are in require_request_identity
# above; lane R's pins are its blob row (held there too) and its real-archive pins test, which skips wherever no
# archive folder is named (decisions-2 R-Q3), as on this runner, so it cannot be required here; lane M's are the
# walk's named tests and eval.test_eval, required below.
release3_pins=(
  # lane C (decisions-3 CONTRACT; lane C NEEDS 7): the round reads lane R's real check_codes answer as built
  tests.test_r3_dx_lists.CheckCodesContractTests.test_a_lookup_keeps_check_codes_answer_and_each_line_gets_its_code_s_fact
  tests.test_r3_dx_lists.CheckCodesContractTests.test_a_round_keeps_lane_r_s_answers_and_its_checker_is_told_lane_r_s_rendering_of_them
  tests.test_r3_dx_lists.CheckCodesContractTests.test_the_job_tests_stand_ins_answer_in_the_shape_lane_r_s_functions_give
  # lane U (decisions-2 U-Q4 and U-Q5, decisions-4 SHAPES, decisions-5 A-Q3; lane U NEEDS): the reports' flags-off
  # identity, lane C's stored shapes, the withdrawal's stop, the features' gate on the page, the static size gates
  tests.test_physician_report_r3.ReleaseTwoParityTests.test_a_report_with_no_release_3_content_is_release_2s_byte_for_byte
  tests.test_physician_report_r3.ReleaseTwoParityTests.test_the_oracle_is_release_2s_own_files
  tests.test_customer_r3.LaneCWriterTests.test_an_l_lines_second_check_pointers_are_read_where_lane_c_stores_them
  tests.test_customer_r3.LaneCWriterTests.test_a_cpt_lines_stored_state_is_read_where_lane_c_stores_it_and_checked_again_on_reading
  tests.test_customer_r3.WithdrawnStopTests.test_a_cancelled_round_carrying_a_withdrawn_answer_is_asked_of_lane_as_rule_with_the_ids_read
  tests.test_customer_r3.WithdrawnStopTests.test_no_other_round_is_and_nothing_is_asked_for_it
  tests.test_customer_r3.WithdrawnStopTests.test_it_is_shown_as_a_failed_round_with_its_sentence_and_release_2s_retry_never_resume
  tests.test_customer_r3.FeatureGateTests.test_without_lane_fs_module_both_features_are_off
  tests.test_customer_r3.FeatureGateTests.test_the_features_are_read_through_lane_fs_scope_only
  tests.test_customer_r3.FeatureGateTests.test_a_round_coded_with_icd10_off_shows_nothing_of_the_diagnoses
  tests.test_customer_r3.FeatureGateTests.test_a_round_coded_with_icd10_on_is_shown_and_decided_by_its_own_mode
  tests.test_customer_r3.FeatureGateTests.test_without_lane_cs_reader_no_round_shows_diagnoses
  tests.test_customer_r3.FeatureGateTests.test_before_a_done_round_the_keys_are_empty
  tests.test_static_weight.StaticWeightGateTests.test_whitenoise_serves_each_file_within_its_binding_gate
  tests.test_static_weight.StaticWeightGateTests.test_the_instrument_is_whitenoises_own
  # lane A (decisions-5 L-12/A-15, one rule one name, A-Q3; lane A NEEDS 21): the action list and the approval agree,
  # the withdrawn-answer rule has one name, a withdrawal-cancelled round is failed with Retry
  tests.test_answer_holds.WithdrawnRoundApprovalTests.test_the_action_list_never_offers_an_agent_the_approval_record_refuses
  tests.test_answer_holds.WithdrawnRoundApprovalTests.test_the_rule_has_one_name_and_every_reader_calls_it
  tests.test_answer_holds.WithdrawnRoundTests.test_the_page_shows_a_round_the_withdrawal_cancelled_as_failed_with_retry_and_never_resume
  # lane F (F1; lane F NEEDS 1 and 2): the test package's own category is outside the features' scope, and only
  # studio.features reads the switches
  tests.test_features.ForWorkspaceTests.test_the_test_packages_own_category_is_outside_the_scope
  tests.test_features.OnlyFeaturesReadsTheSwitchesTests.test_the_reader_finds_every_form_a_read_takes
  tests.test_features.OnlyFeaturesReadsTheSwitchesTests.test_the_reader_finds_the_reads_in_studio_features
  tests.test_features.OnlyFeaturesReadsTheSwitchesTests.test_no_other_module_reads_the_switches_or_their_scope
)
require_release3_pins() {  # <log>
  local pinned
  for pinned in "${release3_pins[@]}"; do
    if ! grep -qF "($pinned)" "$1" || ! grep -qx 'OK' "$1"; then
      echo "Release 3's pin (D-X-42): $pinned did not run and pass, or a test of the run failed or was skipped." >&2
      exit 1
    fi
  done
}
PYTHONUNBUFFERED=1 "$python" manage.py test "${release3_pins[@]}" --noinput -v 2 2>&1 | tee "$log"
require_release3_pins "$log"

# Installer, sign-in verifier, customer-scanner, verification and browser-walk unit
# tests: no Docker or sudo. Every suite must show that it ran: a count floor per
# runner, and at least one PASSING test in each named ops module (a module whose
# tests are all skipped prints its test lines too, ending '... skipped').
# ops/verification has no __init__.py, so `discover -s ops` never reaches it; it
# is discovered on its own.
require_module_passed() {  # <log> <module> <label>
  if ! grep -qE "\\($2\\.[^)]*\\) \\.\\.\\. ok\$" "$1"; then
    echo "$3 did not run: no test in it passed." >&2
    exit 1
  fi
}
"$python" -B -m unittest discover -s ops -p 'test_*.py' -v 2>&1 | tee "$log"
require_ran "$log" 'ops unit tests'
# Release 3 (R3-1, D-X-44): test_install_release3 holds the installer's four release-3 settings in every container.
# Release 3 (the lead's decision 5): each new ops test module joins this list in the commit that creates it - lane R's
# test_install_icd10cm (the icd10cm phase, its pins and 0022's verdict).
# Release 3 (decisions item 5, F15): ops/eval is a package (its __init__.py), so the same discovery reaches the
# evaluation tools' tests as eval.test_eval - the scorer's planted-error self-test and its per-kind mutants among them -
# and that module must show a passing test like the others.
for module in test_install test_install_coding test_verify_login test_verify_scan_customer test_install_release3 \
    test_install_icd10cm test_install_fk_targets eval.test_eval; do
  require_module_passed "$log" "$module" "The ops suite $module"
done
"$python" -B -m unittest discover -s ops/verification -p 'test_*.py' -v 2>&1 | tee "$log"
require_ran "$log" 'verification generator tests'
require_module_passed "$log" test_generate 'The verification generator suite test_generate'
# node counts a test FILE that registers no tests as one passing test, so a count alone proves nothing:
# require the TAP summary, a pass floor, '# fail 0', and three named tests: one guards the customer surface's
# denylist (no vendor or model name reaches a customer), two the operator gate (release 1: the console lives on the
# admin host and no operator reads an encounter on the doctors' site, A11 and D10, so the doctors' side and the
# gate's own control are two tests; the old name, with 'and the operator reads the encounter', is gone with that
# guarantee). Release 2 (R2-1): the floor is the 59 tests that need no browser; the browser tests are skipped where
# Playwright is not installed, as on this runner, and a skip for any other reason fails here, so no test leaves the
# gate by being skipped. Nor by failing as TODO: '# todo 0' is required and no line may carry a TODO directive
# (refutation round 1, gates[0]). Where Playwright is installed the same file is the local browser gate (at least 104
# tests, none failed, none skipped: a release gate, run on the host). Release 3 (D-X-76): the non-browser floor rises
# with every non-browser test the walk gains - 60 with the shared quote-match vectors, which hold the walk's copy of
# the viewer's rule to the file the evaluation scorer is held to (FEATURES-SPEC R3-18), and which is named here so it
# cannot leave the gate by vanishing; 77 with phase M2's seventeen (the release-3 JSON and page, the answer step, the
# diagnosis approval, the answers file, the change of a found answer, record.json from the bundle, the practice
# export, I7 and A5, the reports' diagnoses, the scorer's PDF reading), two of which are named here; 78 with the bundle
# never downloaded on live (decisions-3 M-Q2); 80 at release 3's test wave 1, which counted 79 on the integrated tree
# and added the view read as it draws the round served (an automatic round the page did not start); the browser gate's
# floor (F14) is at least 105 plus every new walk test: 128 with lane M's twenty-three (one in M1, seventeen and three
# browser tests in M2, one after decisions-3, one in test wave 1).
require_walk_passed() {  # <log>
  local passed failed todo todo_lines skipped_otherwise
  passed=$(sed -nE 's/^# pass ([0-9]+)$/\1/p' "$1" | tail -n 1)
  failed=$(sed -nE 's/^# fail ([0-9]+)$/\1/p' "$1" | tail -n 1)
  todo=$(sed -nE 's/^# todo ([0-9]+)$/\1/p' "$1" | tail -n 1)
  todo_lines=$(grep -cE ' # TODO( |$)' "$1" || true)
  skipped_otherwise=$(grep -E ' # SKIP' "$1" | grep -cvE ' # SKIP no Playwright at ' || true)
  if [[ -z "$passed" || "$passed" -lt 80 || "$failed" != 0 || "$todo" != 0 || "$todo_lines" != 0 \
        || "$skipped_otherwise" != 0 ]] \
      || ! grep -qE '^ok [0-9]+ - the denylist scan finds exactly what every vector of customer-denylist\.json says, as its other readers do$' "$1" \
      || ! grep -qE "^ok [0-9]+ - the shared quote-match vectors: the walk's own copy of the viewer's rule gives every case's answer$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 3 on the page \(R3-16; D-X-74, D-X-76\): the diagnoses outside the codes list, the pointers, found answers with nothing picked, the earlier answers, the date and the banner$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 3 \(D-X-76; decisions-2 Q9\): the answers file goes in one send - every found answer used, the file's answers typed, the corrected date - and its round lists them$" "$1" \
      || ! grep -qE "^ok [0-9]+ - every /ops/ path is 404 to the customer and never 200 to nobody, its POSTs with the session's CSRF token$" "$1" \
      || ! grep -qE "^ok [0-9]+ - the operator gate's control needs no operator: the admin gate, the doctors' 404, the member refused \(A11\)$" "$1"; then
    echo "Browser-walk tests: passed ${passed:-none}, failed ${failed:-unknown}, todo ${todo:-unknown} (${todo_lines} TODO lines), ${skipped_otherwise} skipped for a reason other than no Playwright, or a named test did not run." >&2
    exit 1
  fi
}
node --test --test-reporter=tap ops/test_walk.cjs 2>&1 | tee "$log"
require_walk_passed "$log"

cd "$repo_root"
"$python" -m pip_audit -r cpt-studio/requirements.txt -r cpt-studio/requirements-dev.txt
