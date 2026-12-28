#!/usr/bin/env bash
# CPT Studio gates: Django system checks, migration drift, the full Django suite
# (discovered from tests/, never an explicit list), every ops unit-test suite, the
# browser walk's own tests and a dependency audit. Synthetic data only; nothing is
# sent to the coding service and no production service or host configuration is
# touched. Needs a disposable PostgreSQL and the CPT_STUDIO_* variables the
# workflow sets.
# CPT_STUDIO_CI_PART chooses among it, for machines that share the work: unset, everything, as by hand; k/n, part k of
# n of the Django suite and nothing else; rest, everything but the Django suite.
set -euo pipefail
repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
python=${CPT_STUDIO_CI_PYTHON:-python3}
if [[ "$python" == */* && "$python" != /* ]]; then
  python="$repo_root/$python"
fi

: "${CPT_STUDIO_SECRET_KEY:?Supply a synthetic CI secret}"
: "${CPT_STUDIO_DB_PASSWORD:?Supply the isolated CI database password}"
# The key stored files are sealed with (studio/file_crypto.py): 32 random bytes made here, for this run alone. They
# open nothing anywhere, are never printed, and go with the run.
unset CPT_STUDIO_FILES_KEK_FILE
CPT_STUDIO_FILES_KEK=$(head -c 32 /dev/urandom | base64)
export CPT_STUDIO_FILES_KEK
# CPT_STUDIO_CODING_MODE is the one setting that sends anything (studio/fable/client.py).
if [[ "${CPT_STUDIO_CODING_MODE:-disabled}" != disabled ]]; then
  echo 'The CPT Studio gates run with CPT_STUDIO_CODING_MODE=disabled only.' >&2
  exit 1
fi

part=${CPT_STUDIO_CI_PART:-all}
unset CPT_STUDIO_CI_PART  # what runs below is told nothing of it but its own --part

cd "$repo_root/cpt-studio"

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
# A part finds the whole suite too, prints which of its modules and how many of its tests it runs, and refuses a k/n
# that is no part (tests/support/parts.py). That each module is in exactly one part, and that the workflow runs every
# part, is held by tests/test_suite_parts.py: in the suite, and again among the pins below, which the rest runs.
if [[ "$part" != all && "$part" != rest ]]; then
  "$python" manage.py test tests --noinput --testrunner tests.support.parts.PartRunner --part "$part" 2>&1 | tee "$log"
  require_ran "$log" "CPT Studio Django tests, part $part"
  exit 0
fi
"$python" manage.py check
"$python" manage.py makemigrations --check --dry-run
if [[ "$part" == all ]]; then
  "$python" manage.py test tests --noinput 2>&1 | tee "$log"
  require_ran "$log" 'CPT Studio Django tests'
fi
# Release 2 (R2-3, D358): tests/test_request_identity.py pins what the coder is sent and the coding files' blob ids.
# The suite above ran it among the rest; here each of its tests must run and pass with none skipped (this is a git
# checkout, so its blob test reads HEAD too), so the pin cannot leave the gate by vanishing or by a skip. The run is
# judged by its summary - a bare 'OK' rules out a failure, an error, a skip, an expected failure and an unexpected
# success - and each pinned test by its id being in the log: a docstring or a test's own output moves its status off
# the id's line (refutation round 1, gates[4]).
# Release 3 (the lead's decisions-4 and -5, every lane's pin tests): beside release 2's five, lane C's diagnosis
# request pins and their guard, lane F's flags-off pins held in a practice inside the features' scope (lane F
# NEEDS 20), lane A's corrected-date pins (lane A NEEDS 26) and lane A's phase A2 pins (D-X-42: the finder's and the
# answer checker's requests, the coder's carrying a found block, with and without a corrected date, and F1's
# practices outside the features' scope never searched), and the lead's D-X-123 pins (lane DX fix: the requests
# told the codes the release in force added, with ICD10=on and with ICD10=checker, and on the wire).
# The codes of 2027 and of late 2026: the requests of a round told a code year's sheet, dated in late 2026, in 2027 and
# undated, and on the wire; and of one dated before the first sheet, told none.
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
      TheCoderIsSentRelease3sDiagnosisRequestsTests.test_with_icd10_checker_and_no_release_installed_each_request_is_icd10_on_s \
      TheCoderIsSentRelease3sDiagnosisRequestsTests.test_the_checker_pins_never_move_with_another_test_module_s_fixture \
      TheCoderIsSentRelease3sDiagnosisRequestsTests.test_each_request_with_icd10_checker_and_the_archive_installed_is_pinned \
      TheCoderIsSentRelease3sDiagnosisRequestsTests.test_each_request_with_icd10_checker_and_the_archive_installed_goes_on_the_wire_as_pinned \
      TheCoderIsSentWhatRelease1SentTests.test_each_request_in_the_features_scope_is_release_1_s \
      TheCoderIsSentWhatRelease1SentTests.test_each_request_in_the_features_scope_goes_on_the_wire_as_release_1_s \
      TheCoderIsSentWhatRelease1SentTests.test_each_clean_word_file_in_the_features_scope_is_sent_as_release_1_sent_it \
      TheCoderIsToldTheCorrectedDateTests.test_each_request_tells_the_coder_the_corrected_date_and_is_pinned \
      TheCoderIsToldTheCorrectedDateTests.test_each_request_goes_on_the_wire_as_pinned \
      TheDocumentSearchIsPinnedTests.test_the_document_searchs_requests_are_pinned \
      TheDocumentSearchIsPinnedTests.test_the_document_searchs_requests_go_on_the_wire_as_pinned \
      TheDocumentSearchIsPinnedTests.test_with_a_corrected_date_each_request_is_pinned \
      TheDocumentSearchIsPinnedTests.test_with_a_corrected_date_each_request_goes_on_the_wire_as_pinned \
      TheDocumentSearchIsPinnedTests.test_a_practice_outside_the_features_scope_is_never_searched \
      TheCoderIsToldTheReleaseInForceTests.test_with_icd10_on_each_request_is_told_the_release_in_force_and_is_pinned \
      TheCoderIsToldTheReleaseInForceTests.test_with_icd10_on_each_request_goes_on_the_wire_as_pinned \
      TheCoderIsToldTheReleaseInForceTests.test_with_icd10_checker_each_request_is_told_the_release_in_force_and_is_pinned \
      TheCoderIsToldTheReleaseInForceTests.test_with_icd10_checker_each_request_goes_on_the_wire_as_pinned \
      TheCoderIsToldTheCodesOf2027Tests.test_a_round_dated_before_the_first_sheet_is_asked_as_if_there_were_none \
      TheCoderIsToldTheCodesOf2027Tests.test_a_round_dated_in_late_2026_is_told_its_sheet_and_is_pinned \
      TheCoderIsToldTheCodesOf2027Tests.test_a_round_dated_in_2027_is_told_the_sheet_and_is_pinned \
      TheCoderIsToldTheCodesOf2027Tests.test_a_round_with_no_date_is_told_the_sheet_and_is_pinned \
      TheCoderIsToldTheCodesOf2027Tests.test_each_goes_on_the_wire_with_the_count_and_the_send_every_request_has; do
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
  # the lead's D-X-101 (lane INT's refutation round 1, coding-0): a HCPCS line that also reads as an ICD-10-CM code is
  # never said to be no HCPCS code - on the page, in both PDFs and in record.json
  tests.test_customer_r3.HcpcsShapedLineTests.test_a_hcpcs_line_that_also_reads_as_an_icd10cm_code_is_never_said_to_be_no_hcpcs_code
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
  # lane C (refutation round 1; lane C NEEDS, "The lead" 1): an answer with no diagnosis section reads as release
  # 2 reads it, the facts follow the round's own mode across a flag change and a resume, the state counts the
  # diagnosis lines, an agent's diagnosis approval on real documents, the console's lists with a round's diagnoses
  tests.test_r3_dx_parity.ReplayParityTests.test_every_answer_without_a_diagnosis_section_reads_as_release_2_reads_it
  tests.test_r3_dx_job.RoundModeTests.test_a_reader_never_sent_is_sent_as_first_built_after_the_flag_moves
  tests.test_r3_dx_job.RoundModeTests.test_the_facts_follow_the_round_s_own_mode_across_a_resume
  tests.test_r3_dx_decisions.StateWithDiagnosesTests.test_a_checker_found_diagnosis_counts_as_a_code_line
  tests.test_r3_dx_decisions.StateWithDiagnosesTests.test_the_state_reads_a_diagnosis_s_final_status_not_its_listed_one
  tests.test_r3_dx_decisions.AgentOnRealDocumentsTests.test_an_agents_diagnosis_approval_is_refused_on_real_documents_and_accepted_on_synthetic_ones
  tests.test_r3_dx_result.ConsoleListTests.test_an_id_a_diagnosis_line_defines_names_a_question_and_a_reference_to_it_is_never_listed
  tests.test_r3_dx_result.ConsoleListTests.test_what_diagnosis_lines_and_reviews_name_that_is_no_question_is_listed
  tests.test_r3_dx_result.ConsoleListTests.test_a_checker_reference_to_an_id_only_a_diagnosis_review_defines_is_never_listed
  tests.test_r3_dx_result.ConsoleListTests.test_shared_ids_count_the_ids_diagnosis_lines_and_reviews_define
  # lane C (refutation round 2, D-X-83; lane C NEEDS, "The lead" 4): the diagnosis section reader fails closed, and
  # a round coded with ICD-10 off reads as release 2 after the flag goes on
  tests.test_r3_dx_result.SectionsFailClosedTests.test_the_exact_answers_read_and_file_under_their_lines
  tests.test_r3_dx_result.SectionsFailClosedTests.test_one_planted_case_per_normalization_leaves_the_sections_unread
  tests.test_r3_dx_result.SectionsFailClosedTests.test_a_repeated_or_out_of_order_marker_leaves_the_sections_unread
  tests.test_r3_dx_result.SectionsFailClosedTests.test_a_marker_naming_another_line_or_code_leaves_the_sections_unread
  tests.test_r3_dx_result.SectionsFailClosedTests.test_the_checker_s_unread_sections_leave_the_whole_round_unread
  tests.test_r3_dx_result.SectionsFailClosedTests.test_prose_led_by_no_section_s_word_keeps_the_sections_read
  tests.test_r3_dx_result.SectionsFailClosedTests.test_every_line_before_the_final_answer_is_read_and_none_after_its_start
  tests.test_r3_dx_result.SectionsFailClosedTests.test_combine_sends_every_diagnosis_line_to_review_when_the_sections_are_unread
  tests.test_r3_dx_job.SectionsFailClosedJobTests.test_the_exact_reply_is_read_and_filed
  tests.test_r3_dx_job.SectionsFailClosedJobTests.test_one_planted_case_per_normalization_sends_every_diagnosis_line_to_review
  tests.test_r3_dx_job.SectionsFailClosedJobTests.test_the_checker_s_malformed_reply_does_the_same
  tests.test_r3_dx_job.RoundModeTests.test_a_round_made_with_icd10_off_reads_its_answers_as_release_2_after_the_flag_goes_on
  tests.test_r3_dx_job.RoundModeTests.test_the_round_s_own_mode_reads_its_diagnosis_sections_across_a_resume
  # the lead's D-X-134 (decisions-27, lane CF): in a round whose diagnosis sections are unread, a D line the reader
  # ruled not_supported stays not_supported (the reader's own reply read exactly) and every other D and E line goes
  # to a person - in the combination, through the job, on the page and in the scorer's reading of it
  tests.test_r3_dx_result.UnreadSectionsKeepTheReadersRulingTests.test_the_stop_s_shape_keeps_the_lines_both_reads_ruled_out_not_supported
  tests.test_r3_dx_result.UnreadSectionsKeepTheReadersRulingTests.test_a_line_the_reader_ruled_not_supported_stays_so_whatever_the_unread_check_says
  tests.test_r3_dx_result.UnreadSectionsKeepTheReadersRulingTests.test_every_other_line_of_an_unread_round_goes_to_a_person
  tests.test_r3_dx_job.UnreadSectionsKeepARuledOutLineJobTests.test_the_stop_s_shape_through_the_job_the_page_and_the_scorer
  # the adversarial pass over D-X-134 (lane CF repair, clinical-0): the reader's ruling out stands only where the
  # reader's own reply read exactly - when it is the reply that cannot be read, the line is what an exact read makes
  # it - in the combination, through the job, on the page and in the scorer's reading of it
  tests.test_r3_dx_result.UnreadSectionsKeepTheReadersRulingTests.test_a_ruling_out_in_the_reader_s_own_unread_reply_never_gives_less_review_than_an_exact_read
  tests.test_r3_dx_job.UnreadSectionsKeepARuledOutLineJobTests.test_a_ruling_out_in_the_reader_s_own_unread_reply_is_offered_where_an_exact_read_offers_it
  # lane A (refutation round 1; lane A NEEDS 26): the answers endpoint waits for a reconcile, a withdrawal's races
  # with a resume, and no round marked for a person is ever cut from the holds list
  tests.test_answers_api.ReconcileFirstTests.test_a_corrected_date_waits_for_the_reconcile_as_retry_and_resume_do
  tests.test_answers_api.ReconcileFirstTests.test_not_right_and_a_change_wait_for_the_reconcile
  tests.test_answer_holds.WithdrawalRaceTests.test_a_resume_in_flight_commits_first_and_the_withdrawal_cancels_the_round_it_queued
  tests.test_answer_holds.WithdrawalRaceTests.test_a_resume_after_the_withdrawal_read_its_queue_waits_for_it_and_reads_it
  tests.test_answer_holds.WithdrawnRoundApprovalTests.test_no_round_marked_for_a_person_is_ever_cut_from_the_list
  # lane A (refutation round 2, D-X-83; lane A NEEDS 34): the replies' sections are read exactly or not at all, a
  # release's races with a withdrawal owed, the round card's corrected date, the correction in force reaching a
  # round coded without it
  tests.test_answers.SectionGrammarTests.test_prose_naming_a_line_and_a_code_ends_no_section
  tests.test_answers.SectionGrammarTests.test_a_marker_in_the_wrong_case_or_shape_is_no_section_and_the_reply_files_nothing
  tests.test_answers.SectionGrammarTests.test_the_control_two_exact_sections_in_order_file_each_question_its_own_passage
  tests.test_answers.SectionGrammarTests.test_d_x_83_one_planted_case_per_normalization_and_the_reply_files_nothing
  tests.test_answers.SectionGrammarTests.test_d_x_83_a_repeated_marker_and_markers_out_of_order_file_nothing
  tests.test_answers.SectionGrammarTests.test_a_repeat_gives_no_question_the_labels_after_it
  tests.test_answers.SectionGrammarTests.test_every_marker_form_the_refutation_found_makes_the_reply_unusable
  tests.test_answers.SectionGrammarTests.test_end_written_as_a_model_may_write_it_makes_the_reply_unusable
  tests.test_answers.SectionGrammarTests.test_a_label_no_line_rule_sees_leaves_its_question_no_section_and_the_reply_files_nothing
  tests.test_answers.SectionGrammarTests.test_a_shifted_numbering_or_a_question_left_out_files_nothing
  tests.test_answers.SectionGrammarTests.test_prose_whose_first_word_is_no_section_word_reads_as_prose
  tests.test_answers.SectionGrammarTests.test_the_cost_is_a_false_refusal_never_a_false_acceptance
  tests.test_answers.SectionGrammarTests.test_a_heading_a_rule_or_bold_text_inside_a_section_ends_nothing
  tests.test_answers.SectionGrammarTests.test_end_and_a_fence_end_a_section
  tests.test_answers.SectionGrammarTests.test_nothing_after_the_final_answer_is_read_as_a_section
  tests.test_answers.SectionGrammarTests.test_the_checkers_sections_are_its_verify_markers_read_exactly
  tests.test_answer_holds.ReleaseRaceTests.test_withdraw_them_now_reads_the_hold_again_under_its_lock
  tests.test_answer_holds.ReleaseRaceTests.test_a_holds_first_withdrawal_reads_the_hold_again_under_its_lock
  tests.test_answer_holds.HoldLockTests.test_a_release_refuses_while_a_holds_withdrawal_is_owed_and_releases_once_it_has_run
  tests.test_answer_holds.RoundCardDateTests.test_the_card_names_the_corrected_date_its_round_was_coded_with
  tests.test_answers_api.CorrectedDateTests.test_the_correction_in_force_reaches_a_latest_round_coded_without_it
  # lane U (refutation round 1; lane U NEEDS, "The lead" 2): the member's view of diagnoses and pointers, Retry as
  # retry_offered, a stored report's currency, release 2's bytes for stored rows, the draft's found answers
  tests.test_customer_r3.MemberViewTests.test_a_pointer_in_another_letter_case_or_with_white_space_names_its_diagnosis_everywhere
  tests.test_customer_r3.MemberViewTests.test_a_single_pointer_is_one_and_the_second_check_differs_only_by_what_it_names
  tests.test_customer_r3.MemberViewTests.test_a_diagnosis_review_no_line_holds_is_a_note_everywhere_and_each_line_says_how_it_was_reached
  tests.test_customer_r3.MemberViewTests.test_an_earlier_review_offers_no_correction_of_the_date_which_its_endpoint_refuses_there
  tests.test_customer_r3.RetryNowTests.test_retry_is_retry_offered_in_every_state
  tests.test_customer_r3.RetryNowTests.test_the_a_q3_page_a_stopped_round_and_a_failed_round_read_within_their_statement_gates
  tests.test_customer_r3.RetryNowTests.test_the_round_says_how_many_found_answers_it_was_coded_with_a_withdrawn_one_included
  tests.test_physician_report_r3.StoredReportCurrencyTests.test_a_withdrawal_after_a_report_marks_it_earlier_and_the_next_request_prints_it
  tests.test_physician_report_r3.StoredReportCurrencyTests.test_a_release_installed_after_a_report_whose_note_is_checked_again_marks_it_earlier
  tests.test_physician_report_r3.ReleaseTwoParityStoredRowsTests.test_a_typed_answer_beside_found_answers_never_shown_is_release_2s_byte_for_byte
  tests.test_physician_report_r3.ReleaseTwoParityStoredRowsTests.test_the_control_a_found_answer_in_force_is_release_3s
  tests.test_physician_report_r3.DraftFoundAnswersTests.test_the_draft_lists_what_the_round_offers_only_where_the_page_shows_it
  # lane U (refutation round 2, D-X-84; lane U NEEDS, "The lead" 6): every report carries the state it was made
  # from, and a withdrawal or an install in flight never leaves a stale report current
  tests.test_physician_report_r3.ReportStateTests.test_each_report_records_the_state_it_was_made_from
  tests.test_physician_report_r3.ReportStateTests.test_a_report_stored_before_its_state_was_recorded_is_made_again_with_the_line
  tests.test_physician_report_r3.ReportStateTests.test_a_state_that_cannot_be_read_makes_the_report_again
  tests.test_physician_report_r3.DraftAnswerStepTests.test_a_draft_made_before_the_answer_step_is_switched_is_made_again
  tests.test_physician_report_r3.DraftAnswerStepTests.test_a_switch_that_changes_nothing_a_draft_prints_leaves_it_current
  tests.test_physician_report_r3.InFlightWithdrawalTests.test_a_shape_reports_made_while_the_withdrawal_is_held_after_its_act
  tests.test_physician_report_r3.InFlightWithdrawalTests.test_b_shape_an_untouched_withdrawal_while_the_approved_report_draws
  tests.test_physician_report_r3.InFlightWithdrawalTests.test_b_shape_an_untouched_withdrawal_while_the_draft_draws
  tests.test_physician_report_r3.InFlightWithdrawalTests.test_c_shape_a_withdrawal_committed_between_the_snapshot_and_the_report
  tests.test_physician_report_r3.InFlightWithdrawalTests.test_e_shape_an_act_inserted_before_another_and_committed_after_it
  tests.test_physician_report_r3.InFlightInstallTests.test_a_shape_a_draft_made_inside_an_open_install
  tests.test_physician_report_r3.InFlightInstallTests.test_d_shape_an_install_committed_while_the_draft_draws
  # lane A, phase A2 (R3-11, R3-12; D-X-57, D-X-58, D-X-60, D-X-62): the answer step's guards its mutation proofs read -
  # a skipped round written as release 2 writes it, rule 4, every early end leaving the round done, the hold read
  # again before the acceptance, never a paid answer read sent twice, policy P1 never vacuous and its order, the
  # context's found key, and the purposes split's indexes and plans
  tests.test_answer_step.RuleTests.test_with_auto_answer_off_the_round_is_written_once_as_release_2_writes_it
  tests.test_answer_step.RuleTests.test_a_typed_answer_on_the_revision_skips_the_step
  tests.test_answer_step.RuleTests.test_a_rejection_or_a_change_on_the_revision_skips_the_step
  tests.test_answer_step.EndsEarlyTests.test_a_failed_count_never_fails_the_round
  tests.test_answer_step.EndsEarlyTests.test_no_free_slot_ends_the_step_and_never_queues_the_round_again
  tests.test_answer_step.EndsEarlyTests.test_a_stop_during_the_finders_send_sends_no_checker
  tests.test_answer_step.EndsEarlyTests.test_a_sigterm_during_the_finders_send_sends_no_answer_checker
  tests.test_answer_step.EndsEarlyTests.test_a_write_the_guard_cannot_make_either_is_left_to_the_sweep_never_failed
  tests.test_answer_step.HoldBetweenTests.test_a_hold_set_between_the_checkers_reply_and_the_acceptance_leaves_nothing_accepted
  tests.test_answer_step.NeverResendTests.test_the_finder_succeeded_then_the_worker_died_resume_never_sends_it_again
  tests.test_answer_step.NeverResendTests.test_both_succeeded_then_it_died_before_done_resume_sends_nothing_and_writes_one_row_per_question
  tests.test_answer_step.NeverResendTests.test_an_answer_run_that_did_not_succeed_skips_the_step_on_resume
  tests.test_answer_step.NeverResendTests.test_abandoned_outcome_and_awaiting_reconcile_read_the_deciding_sends_only
  tests.test_answer_step.NeverResendTests.test_spend_the_sweep_and_the_console_count_the_answer_runs
  tests.test_answer_step.AutomaticRoundTests.test_every_question_found_starts_exactly_one_automatic_round
  tests.test_answer_step.AutomaticRoundTests.test_a_cpt_studio_question_open_and_every_askable_question_found_starts_none
  tests.test_answer_step.AutomaticRoundTests.test_the_rule_is_never_vacuous
  tests.test_answer_step.AutomaticRoundTests.test_the_automatic_rounds_acts_are_written_before_it_is_made
  tests.test_answer_step.ContextTests.test_found_is_in_the_context_only_while_a_found_answer_is_in_force
  tests.test_models.R3RunIndexTests.test_the_index_is_declared_over_the_four_coding_purposes
  tests.test_models.R3RunPlanTests.test_every_lookup_of_a_rounds_runs_reads_a_round_index
  tests.test_answer_step.RuleTests.test_rules_that_cannot_be_read_skip_the_step_and_never_fail_the_round
  tests.test_answer_step.AutomaticRoundTests.test_an_automatic_round_that_cannot_be_queued_keeps_the_rows_and_starts_none
  tests.test_answer_step.AutomaticRoundTests.test_the_console_labels_the_automatic_round
  tests.test_answer_step.TypedAnswerRaceTests.test_an_answer_in_flight_commits_first_and_the_withdrawal_cancels_the_round_it_queued_with_f
  tests.test_answer_step.TypedAnswerRaceTests.test_an_answer_after_the_withdrawal_waits_for_it_and_its_round_reads_f_withdrawn
  # lane INT's refutation round 1, falsegreen-3: the encounter-row lock the withdrawal takes, for an act with no hold lock
  tests.test_answer_step.TypedAnswerRaceTests.test_a_corrected_date_alone_in_flight_takes_no_hold_lock_and_the_encounters_row_serializes_it
  # every category (the owner's D459; the lead's D-X-92): the scope 'all' - what release 3 installs - is every workspace
  # category, present and future, and nothing else; under it, with both features on (the answer step as a reviewed
  # change would turn it on: release 3 installs it off, D-X-140), a neurosurgery, an orthopedic-surgery and a later
  # category's practice are coded with ICD-10 and the answer step and shown both; a scope of gastroenterology alone
  # still leaves the others release 2's (the gate itself)
  tests.test_r3_every_category.EveryCategoryTests.test_a_neurosurgery_practice_is_coded_with_icd10_and_the_answer_step_and_shown_both
  tests.test_r3_every_category.EveryCategoryTests.test_an_orthopedic_surgery_practice_is_coded_with_icd10_and_the_answer_step_and_shown_both
  tests.test_r3_every_category.EveryCategoryTests.test_a_practice_of_a_category_added_later_gets_both
  tests.test_r3_every_category.EveryCategoryTests.test_the_control_a_scope_of_gastroenterology_alone_leaves_the_others_release_2s
  tests.test_features.ForWorkspaceTests.test_the_scope_all_is_every_category_present_and_future
  tests.test_features.ForWorkspaceTests.test_all_beside_a_slug_in_another_case_spaced_or_beside_an_empty_member_is_refused
  tests.test_features.SettingsTests.test_the_scope_takes_all_alone_as_every_category
  tests.test_features.SettingsTests.test_the_scope_refuses_all_beside_a_slug_in_another_case_spaced_or_beside_an_empty_member
  tests.test_features.SpecialtyParityTests.test_all_is_no_specialtys_slug
  # the switch-back (the lead's D-X-102; lane INT's refutation round 1, records-0): the close never hands release 2 a
  # resumable round coded with an ICD-10 mode - failed, so release 2 offers Retry, never a Resume reusing its
  # diagnosis reads, which release 2's reader files under the last CPT line; a pair of this design keeps them
  tests.test_r3_switch_back.CloseFailsIcd10RoundsForReleaseTwoTests.test_a_stopped_round_coded_with_icd10_is_failed_so_release_2_offers_retry
  tests.test_r3_switch_back.CloseFailsIcd10RoundsForReleaseTwoTests.test_a_round_the_close_itself_cancels_is_failed_too
  tests.test_r3_switch_back.CloseFailsIcd10RoundsForReleaseTwoTests.test_a_close_for_a_pair_that_reads_the_icd10_mode_keeps_both_resumable
  tests.test_r3_switch_back.CloseFailsIcd10RoundsForReleaseTwoTests.test_only_the_latest_resumable_round_coded_with_icd10_is_failed
  tests.test_r3_switch_back.ReleaseTwoReadsNoDxSectionTests.test_release_2s_reader_files_a_stored_dx_answers_diagnosis_passages_under_the_last_cpt_line
  tests.test_r3_switch_back.TheNextPairsReadingTests.test_this_designs_image_says_it_reads_a_rounds_icd10_mode
  tests.test_r3_switch_back.TheNextPairsReadingTests.test_stage_kinds_of_hands_the_close_the_flag_and_fails_closed
  # the lead's D-X-108 (1) and (5): the close fails those rounds whatever kinds it is given (stage_kinds_of's fallback,
  # rollback-app with no parked pair); a round it would cancel is decided in its coding loop, counted once; a member's
  # Stop keeps its time; no job of a failed round says "Resume"; INSTALL.md (a) and (b) say the exception
  tests.test_r3_switch_back.FailsClosedWhateverTheNextImageAnswersTests.test_the_fallback_kinds_fail_a_stopped_and_a_close_cancelled_icd10_round
  tests.test_r3_switch_back.FailsClosedWhateverTheNextImageAnswersTests.test_a_round_the_close_would_cancel_is_failed_in_its_coding_loop_with_the_icd10_note_counted_once
  tests.test_r3_switch_back.FailsClosedWhateverTheNextImageAnswersTests.test_a_round_a_member_stopped_keeps_its_finish_time_and_its_job_never_says_resume
  tests.test_r3_switch_back.FailsClosedWhateverTheNextImageAnswersTests.test_a_job_retired_after_an_earlier_close_failed_its_round_keeps_its_own_words
  tests.test_r3_switch_back.FailsClosedWhateverTheNextImageAnswersTests.test_install_md_a_and_b_state_the_d_x_102_exception
  # the lead's D-X-108 (4): the close names the rounds it failed (icd10_failed_ids), and every undo that hands the rows
  # back to this revision's pair names them in its message (they keep Retry, not Resume)
  tests.test_r3_switch_back.TheCloseNamesTheRoundsItFailedTests.test_the_close_names_each_round_it_failed_and_none_it_kept_resumable
  tests.test_r3_switch_back.TheCloseNamesTheRoundsItFailedTests.test_every_undo_that_hands_the_rows_back_names_them
  # the switch forward (the lead's D-X-103; records-1): a typed answer release 2's web recorded takes the found
  # answers it answers out of force before release 3 snapshots a round's context again, at every place one is made
  tests.test_r3_switch_back.SwitchForwardJudgesReleaseTwosAnswersTests.test_a_his_answer_on_release_2_to_the_same_question_takes_the_found_answer_out_of_force
  tests.test_r3_switch_back.SwitchForwardJudgesReleaseTwosAnswersTests.test_b_the_x4_resume_then_any_round_release_3_starts
  tests.test_r3_switch_back.SwitchForwardJudgesReleaseTwosAnswersTests.test_release_3s_own_answers_are_judged_once_and_never_again
  tests.test_r3_switch_back.SwitchForwardJudgesReleaseTwosAnswersTests.test_on_real_documents_an_agents_answer_on_release_2_replaces_nothing_and_is_listed
  tests.test_r3_switch_back.EveryNewRoundIsJudgedFirstTests.test_every_round_made_with_a_new_context_judges_release_2s_answers_before_its_snapshot
  # the lead's D-X-108 (2): the approved report lists a found answer as used only when the round's own context carried
  # it (jobs.found_named) - a round release 2 coded lists none, before and after the switch forward's judge; lane U's
  # reader and its release-2 parity over stored rows
  tests.test_r3_switch_back.SwitchForwardJudgesReleaseTwosAnswersTests.test_a_the_approved_report_of_a_round_release_2_coded_lists_no_found_answer_as_used
  tests.test_physician_report_r3.ReportContentTests.test_a_found_answer_its_round_was_not_coded_with_is_not_listed_as_used
  tests.test_physician_report_r3.ReleaseTwoParityStoredRowsTests.test_the_approved_report_of_a_round_release_2_coded_beside_a_found_answer_in_force_is_release_2s
  # the lead's D-X-108 (3): on real documents an agent's release-2 answer that replaces nothing is recorded where a
  # person sees it (answers.found_unjudged on the encounter, ids and counts only, once); synthetic-only, it replaces
  tests.test_r3_switch_back.AnAgentsUnjudgedAnswerIsRecordedTests.test_on_real_documents_the_round_start_records_the_agents_unjudged_answer_once
  tests.test_r3_switch_back.AnAgentsUnjudgedAnswerIsRecordedTests.test_the_control_on_a_synthetic_only_site_it_replaces_and_records_no_unjudged_row
  # lane A, phase A2 (refutation round 1): the guards the round's repairs and proofs read - the found block's values,
  # and a chosen passage, each on its own line (guess-3, compliance-1); the search's count claiming only a result it
  # reached (compliance-0, guess-4, stop-1); rule 5 never searching a question again - in force, already read on the
  # revision, withdrawn
  # (falsegreen-1, money-0, guess-2); his typed answer replacing the found answer it answers (guess-0); nothing written
  # over a round settled meanwhile (stop-0, falsegreen-0); the savepoint, the ceiling with spent deciding, a worst case
  # that cannot be read, the lock order, the hold read under its lock, the log, the stale seconds' rule and the sweep's
  # plan (falsegreen-2, money-1, money-2, falsegreen-3, -4, -5, stop-4, falsegreen-6); and the guards already proven
  # that no id named (stop-3): rules 2, 3 and 4 since the revision, the guard's write, a kept run made for another
  # request, the automatic round never started stopped, closed, destroyed, held or over the ceiling, jobs.work and
  # jobs.drain holding their should_stop, the found block's order and words
  tests.test_answer_step.ContextTests.test_no_value_of_the_found_block_starts_a_line_of_its_own
  tests.test_answer_step.AutomaticRoundTests.test_the_automatic_rounds_found_block_keeps_each_value_on_its_own_line
  tests.test_answer_step.ChosenPassageTests.test_a_chosen_passage_reaches_the_next_coder_on_one_line
  tests.test_answer_step.ChosenPassageTests.test_every_structure_line_a_chosen_passage_holds_stays_inside_its_answer
  # lane INT's refutation round 1, records-3: a chosen passage stored on one line, for release 2's answers block
  tests.test_answer_step.ChosenPassageTests.test_a_chosen_passage_is_stored_on_one_line_for_release_2_and_still_shown_everywhere
  tests.test_answer_step.SearchedCountTests.test_a_search_that_reached_no_result_claims_none
  tests.test_answer_step.SearchedCountTests.test_a_search_that_reached_its_result_says_so
  tests.test_answer_step.SearchedCountTests.test_a_question_its_replies_gave_no_outcome_or_no_verdict_is_never_counted
  tests.test_answer_step.RuleTests.test_a_question_whose_found_answer_is_in_force_is_never_searched_again
  tests.test_answer_step.RuleTests.test_a_question_this_revisions_search_already_read_is_never_searched_again
  tests.test_answer_step.RuleTests.test_in_mode_auto_no_automatic_round_comes_of_a_second_search
  tests.test_answer_step.RuleTests.test_a_question_whose_found_answer_was_withdrawn_is_never_searched_again
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_his_answer_to_the_question_the_automatic_round_asked_again_replaces_the_found_answer
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_his_answer_after_his_use_and_a_round_that_asks_again_replaces_the_found_answer
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_release_3s_send_replaces_it_too_and_keeps_the_answer_it_uses
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_his_answer_to_a_re_worded_re_ask_replaces_the_found_answer
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_a_later_rounds_question_naming_its_line_or_code_replaces_it_and_one_naming_neither_does_not
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_any_question_of_a_round_whose_context_carried_it_replaces_it
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_on_real_documents_an_agents_answer_that_would_replace_a_found_answer_is_refused_before_any_write
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_his_replacing_answer_takes_the_holds_lock_before_the_encounters_row
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_a_found_answer_his_send_acts_on_itself_is_not_replaced_too
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_his_change_of_a_found_answer_takes_every_found_answer_it_answers_out_of_force
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_his_change_takes_out_what_its_question_answers_in_its_round_and_never_what_it_does_not
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_a_found_answer_two_of_his_answers_in_one_send_answer_leaves_force_once
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_his_change_of_a_found_answer_takes_a_later_rounds_found_answer_on_its_line_or_code_out_of_force
  tests.test_answer_step.TypedAnswerReplacesFoundTests.test_his_change_of_a_found_answer_takes_its_rounds_other_found_answer_on_its_line_or_code_out_of_force
  tests.test_answer_step.EndsEarlyTests.test_a_round_settled_while_the_answer_checker_sends_gets_nothing_of_the_step
  tests.test_answer_step.AutomaticRoundTests.test_a_round_settled_while_the_answer_checker_sends_starts_no_automatic_round
  tests.test_answer_step.AutomaticRoundTests.test_a_worst_case_that_cannot_be_read_starts_none
  tests.test_answer_step.HoldBetweenTests.test_the_hold_lock_is_taken_before_the_encounters_row_and_the_rows_are_written
  tests.test_answer_step.HoldBetweenTests.test_a_hold_committed_while_the_step_waits_for_the_lock_leaves_nothing_accepted
  tests.test_answer_step.EndsEarlyTests.test_a_guard_that_cannot_write_logs_no_error_message
  tests.test_answer_step.StopSignalTests.test_the_stale_seconds_cover_a_rounds_sends_with_the_quote_check_off_and_on
  tests.test_models.R3RunPlanTests.test_the_sweep_settles_an_open_rounds_runs_on_an_index
  tests.test_answer_step.RuleTests.test_a_standing_answer_hold_skips_the_step
  tests.test_answer_step.RuleTests.test_an_automatic_round_never_searches
  tests.test_answer_step.RuleTests.test_an_act_on_an_earlier_revisions_found_answer_made_since_this_revision_skips_the_step
  tests.test_answer_step.PathTests.test_a_nul_in_a_reply_never_fails_the_round
  tests.test_answer_step.EndsEarlyTests.test_an_exception_inside_the_step_never_fails_the_round
  tests.test_answer_step.NeverResendTests.test_a_kept_run_made_for_another_request_is_never_read_nor_sent_again
  tests.test_answer_step.AutomaticRoundTests.test_stopped_closed_destroyed_held_or_at_the_ceiling_starts_none
  tests.test_answer_step.AutomaticRoundTests.test_the_automatic_round_searches_nothing_and_carries_the_found_block
  tests.test_answer_step.ContextTests.test_found_answers_are_listed_oldest_first_by_round_then_question
  tests.test_answer_step.ContextTests.test_the_found_block_puts_the_passages_apart_from_the_readings
  tests.test_answer_step.StopSignalTests.test_work_and_drain_hold_their_should_stop_as_the_stop_signal
  # the lead's D-X-123 (lane DX repair, request-0 and falsegreen-0): a later pass that reuses a round's paid reader tells
  # its checker the block that reader was told, across a release install, and fails closed on a stored text that is not
  # the round's; every round after the first - an answers round, a Retry, a corrected date - is told its own date's block
  tests.test_r3_dx_release.AcrossAnInstallTests.test_a_resumed_checker_is_told_its_reader_s_block_after_an_april_update_with_icd10_on
  tests.test_r3_dx_release.AcrossAnInstallTests.test_a_resumed_checker_is_told_its_reader_s_block_after_an_april_update_with_icd10_checker
  tests.test_r3_dx_release.AcrossAnInstallTests.test_a_requeued_checker_is_told_its_reader_s_block_after_an_april_update
  tests.test_r3_dx_release.AcrossAnInstallTests.test_a_resumed_checker_keeps_its_reader_s_name_of_the_release_the_april_update_renames
  tests.test_r3_dx_release.AcrossAnInstallTests.test_a_reader_told_no_block_gives_its_checker_none_after_a_release_before_it_is_installed
  tests.test_r3_dx_release.AcrossAnInstallTests.test_a_reused_reader_whose_stored_text_is_not_this_round_s_fails_the_round_before_its_checker
  tests.test_r3_dx_release.LaterRoundsAreToldTests.test_an_answers_round_is_told_the_release_in_force
  tests.test_r3_dx_release.LaterRoundsAreToldTests.test_a_retry_is_told_the_release_in_force
  tests.test_r3_dx_release.LaterRoundsAreToldTests.test_a_date_corrected_with_the_answers_chooses_the_next_round_s_release
  # release 3.2, the accuracy plan's logic fixes (D-R32-1, D-R32-5, D-R32-6; D-X-42): each fix's failing-first tests,
  # mirrors and census, run by id so none leaves the gate by vanishing, a rename or a skip. Fix 1 (D-R32-1): Fable's own
  # hold signals reach the line in a round coded with ICD-10 on, and the ICD-10-on leg's one declared difference
  tests.test_r3_dx_result.HoldSignalTests.test_an_agreeing_review_stating_another_field_holds_a_ready_line
  tests.test_r3_dx_result.HoldSignalTests.test_a_question_naming_a_ready_line_holds_it
  tests.test_r3_dx_result.HoldSignalTests.test_a_review_s_own_question_holds_its_ready_line
  tests.test_r3_dx_result.HoldSignalTests.test_a_line_s_own_reference_naming_no_question_holds_it
  tests.test_r3_dx_result.HoldSignalTests.test_a_ready_diagnosis_line_holds_on_the_same_signals
  tests.test_r3_dx_result.HoldSignalTests.test_a_not_supported_line_an_agreeing_review_supports_goes_to_a_person
  tests.test_r3_dx_result.HoldSignalTests.test_two_agreeing_reviews_one_contrary_show_the_contrary_one
  tests.test_r3_dx_result.HoldSignalTests.test_a_modifier_on_a_line_whose_modifiers_were_not_given_holds_it
  tests.test_r3_dx_result.HoldSignalTests.test_units_on_a_line_whose_units_were_not_given_hold_it
  tests.test_r3_dx_result.HoldSignalMirrorTests.test_a_contrary_code_alone_never_moves_a_not_supported_line
  tests.test_r3_dx_result.HoldSignalMirrorTests.test_a_question_naming_a_not_supported_line_never_moves_it
  tests.test_r3_dx_result.HoldSignalMirrorTests.test_an_equivalent_or_unwritten_field_keeps_a_ready_line_ready
  tests.test_r3_dx_result.HoldSignalMirrorTests.test_needs_answer_m_and_e_lines_are_untouched
  tests.test_r3_dx_result.HoldSignalMirrorTests.test_a_line_d_r32_1_does_not_hold_shows_the_review_release_3_shows
  tests.test_r3_dx_result.HoldSignalMirrorTests.test_a_question_naming_only_another_line_leaves_a_ready_line_ready
  tests.test_r3_dx_result.HoldSignalMirrorTests.test_a_pointer_only_difference_under_agree_keeps_a_ready_line
  tests.test_r3_dx_result.HoldSignalCensusTests.test_a_line_moves_exactly_where_the_rule_says
  tests.test_r3_dx_result.HeldCheckOnThePageTests.test_the_held_line_shows_cpt_studio_s_sentence_in_place_of_agrees
  # fix 5 (D-R32-5): the official list fails closed on a ready diagnosis line, and the second check's own valid code
  # reaches a line the list rejects; every list state classified once
  tests.test_r3_dx_job.ListsHoldReadyTests.test_a_ready_line_whose_code_the_list_rejects_goes_to_a_person
  tests.test_r3_dx_job.ListsHoldReadyTests.test_the_control_a_code_the_list_confirms_stays_ready
  tests.test_r3_dx_job.ListStateCensusTests.test_every_state_is_classified_exactly_once
  tests.test_r3_dx_job.ListStateCensusTests.test_a_ready_agreed_line_stays_ready_exactly_when_the_state_confirms_its_code
  tests.test_r3_dx_job.CorrectionReachesTheLineTests.test_the_second_check_s_valid_code_reaches_the_line_the_list_rejects
  tests.test_r3_dx_job.CorrectionReachesTheLineTests.test_the_control_a_correction_the_list_does_not_confirm_is_never_adopted
  tests.test_r3_dx_job.CorrectionReachesTheLineTests.test_nothing_is_adopted_through_the_job_on_unread_sections
  tests.test_r3_dx_job.CorrectionCensusTests.test_adoption_happens_exactly_where_the_rule_says
  tests.test_r3_dx_job.CorrectionCensusTests.test_nothing_is_adopted_outside_the_rule
  tests.test_r3_dx_job.CorrectionCensusTests.test_an_adopted_line_keeps_its_reviews_placed_by_the_code_it_listed
  tests.test_r3_dx_job.IcdOnTests.test_the_lists_never_change_a_code_or_a_status_of_a_code_they_confirm
  # fix 6 (D-R32-6): one dispute, one hold - the release, every hold it must leave alone, and the page
  tests.test_r3_dx_result.OneDisputeOneHoldTests.test_a_line_whose_only_dispute_is_a_diagnosis_the_check_disputes_is_ready
  tests.test_r3_dx_result.OneDisputeOneHoldTests.test_the_header_and_its_child_with_the_line_review_disagreeing_is_ready
  tests.test_r3_dx_result.OneDisputeOneHoldTests.test_a_reader_primary_the_check_disputes_moves_with_its_diagnosis
  tests.test_r3_dx_result.OneDisputeOneHoldTests.test_a_diagnosis_disputed_by_an_agreeing_review_that_states_another_code_carries_the_line
  tests.test_r3_dx_result.OneDisputeOneHoldTests.test_a_disputed_line_one_list_leaves_out_is_carried_wherever_it_stands
  tests.test_r3_dx_result.OneDisputeOneHoldMirrorTests.test_every_hold_it_does_not_carry_stays
  tests.test_customer_r3.OneDisputeOneHoldPageTests.test_a_released_line_reads_ready_with_its_disagreeing_check_and_the_encounter_waits_for_the_diagnosis
  # release 3.2's instruction fixes (the accuracy plan's fixes 2 to 4; D-R32-T1 to D-R32-T3, on their branch): the DX
  # texts are release 3's with exactly the owner's trimmed sentences (release 3's own rebuilt, by its sha256), each
  # from one constant and none in release 2's texts; fix 2's ask sentence, and the ICD-10-on checker given the reader's
  # documentation problems while the ICD-10-off listing and text stay release 2's
  tests.test_r3_dx_prompts.DiagnosisTextsAreReleaseTwosRebuiltTests.test_the_readers_text_is_release_2_s_with_exactly_its_icd10_parts
  tests.test_r3_dx_prompts.DiagnosisTextsAreReleaseTwosRebuiltTests.test_the_checkers_text_is_release_2_s_with_exactly_its_icd10_parts
  tests.test_r3_dx_prompts.DiagnosisTextsAreReleaseTwosRebuiltTests.test_release_3_s_texts_are_the_rebuild_without_release_3_2_s_parts
  tests.test_r3_dx_prompts.AskSentenceTests.test_the_constant_is_the_owner_s_sentence
  tests.test_r3_dx_prompts.AskSentenceTests.test_both_dx_texts_take_it_from_the_one_constant_and_no_copy
  tests.test_r3_dx_prompts.AskSentenceTests.test_the_reader_s_two_ask_sentences_are_replaced_in_their_place
  tests.test_r3_dx_prompts.AskSentenceTests.test_the_checker_asks_after_its_question_rule
  tests.test_r3_dx_prompts.AskSentenceTests.test_release_2_s_texts_hold_none_of_it
  tests.test_r3_dx_prompts.AskSentenceTests.test_it_names_no_code_holds_no_digit_and_gives_no_example
  tests.test_r3_dx_prompts.DiagnosisCheckerInstructionTests.test_the_checker_is_shown_the_reader_s_documentation_problems_after_its_questions
  tests.test_r3_dx_prompts.DiagnosisCheckerInstructionTests.test_the_problems_block_reads_what_the_reader_wrote_in_every_shape
  tests.test_r3_dx_prompts.DiagnosisCheckerInstructionTests.test_the_block_holds_only_the_reader_s_problems_with_non_ascii_escaped
  tests.test_r3_dx_prompts.DiagnosisCheckerInstructionTests.test_no_problem_the_reader_wrote_starts_a_line_of_its_own
  tests.test_r3_dx_prompts.DiagnosisCheckerInstructionTests.test_a_round_coded_with_icd10_off_is_given_release_2_s_listing_and_text
  # fix 3's claim sentences, a paragraph of their own in both DX texts, the checker's worst-outcome sentence release 2's
  tests.test_r3_dx_prompts.ClaimSentencesTests.test_the_constant_is_the_owner_s_sentences
  tests.test_r3_dx_prompts.ClaimSentencesTests.test_both_dx_texts_take_them_from_the_one_constant_and_no_copy
  tests.test_r3_dx_prompts.ClaimSentencesTests.test_a_paragraph_of_their_own_before_the_diagnosis_paragraph
  tests.test_r3_dx_prompts.ClaimSentencesTests.test_the_checker_s_worst_outcome_sentence_stays_release_2_s
  tests.test_r3_dx_prompts.ClaimSentencesTests.test_release_2_s_texts_hold_none_of_it
  tests.test_r3_dx_prompts.ClaimSentencesTests.test_they_name_no_code_hold_no_digit_and_give_no_example
  # fix 4's diagnosis sentences and the merged clause out (D-X-127 extended from sequencing to choosing, the principle's
  # own words unchanged), the texts' pinned growth bound over release 3's, and the new acceptance file's template pins
  tests.test_r3_dx_prompts.DiagnosisSentencesTests.test_the_constant_is_the_owner_s_sentences
  tests.test_r3_dx_prompts.DiagnosisSentencesTests.test_both_dx_texts_take_them_from_the_one_constant_and_no_copy
  tests.test_r3_dx_prompts.DiagnosisSentencesTests.test_the_reader_s_specificity_sentence_is_replaced_in_its_place
  tests.test_r3_dx_prompts.DiagnosisSentencesTests.test_the_checker_takes_them_after_its_agreement_sentence
  tests.test_r3_dx_prompts.DiagnosisSentencesTests.test_the_merged_clause_leaves_the_release_in_force_and_its_sentence_stays
  tests.test_r3_dx_prompts.DiagnosisSentencesTests.test_the_principle_s_own_words_are_unchanged
  tests.test_r3_dx_prompts.DiagnosisSentencesTests.test_release_2_s_texts_hold_none_of_it
  tests.test_r3_dx_prompts.DiagnosisSentencesTests.test_they_name_no_code_hold_no_digit_and_give_no_example
  tests.test_r3_dx_prompts.GrowthBoundTests.test_each_dx_text_grows_by_at_most_its_pinned_bound_over_release_3_s
  tests.test_r3_dx_prompts.AcceptanceFileTests.test_its_template_pins_are_the_texts_this_tree_sends
  tests.test_r3_dx_prompts.AcceptanceFileTests.test_only_the_dx_texts_moved_from_release_3_s_final_file
  # the acceptance file stays a draft in a lane commit (round-2 finding I-r2-2-1)
  tests.test_r3_dx_prompts.AcceptanceFileTests.test_it_is_a_draft_until_the_lead_finalizes_it
  # and against release 3's texts, the sentences gained are exactly the owner's, those lost exactly what they replace
  tests.test_r3_dx_prompts.OnlyTheOwnersSentencesTests.test_each_text_gains_the_owner_s_sentences_and_loses_only_what_they_replace
  # release 3's rules that pointed against the owner's diagnosis sentences are out of both DX texts, each a deletion
  # (D-R32-T3 (d) as amended again, and (e); round-2 findings I-r2-0-0 and I-r2-0-1)
  tests.test_r3_dx_prompts.ConventionsOverRelease3RulesTests.test_no_dx_text_disagrees_with_a_code_more_specific_than_the_document
  tests.test_r3_dx_prompts.ConventionsOverRelease3RulesTests.test_no_dx_text_holds_the_link_rule
  # fix 2's sentence as the lead's D504 amended it and the round-3 repair left it: the owner's trimmed sentence
  # with exactly one sentence of release after the sentence that asks (D-R32-T3 (a), amended a third and a
  # fourth time); the release only once the office has nothing to add, and no result a code depends on
  # exempted from the ask (round-3 findings I-r3-0-1 and I-r3-0-0)
  tests.test_r3_dx_prompts.AskSentenceTests.test_it_is_the_trimmed_sentence_with_the_release_after_nothing_to_add
  tests.test_r3_dx_prompts.AskSentenceTests.test_the_question_is_released_only_once_the_office_has_nothing_to_add
  tests.test_r3_dx_prompts.AskSentenceTests.test_a_result_a_code_depends_on_is_asked_about_though_not_yet_known
  # the procedure-codes sentence ends at the payer's rules: no payer choice held against the release after
  # "nothing to add" (D-R32-T3, amended a fourth time; D-X-127; round-3 finding I-r3-0-3)
  tests.test_r3_dx_prompts.RepairPartsKeptTests.test_the_procedure_codes_sentence_ends_at_the_payer_s_rules
  # the link sentence (the lead's D507; D-R32-T3, amended a fifth time; round-3 finding I-r3-0-2): one constant,
  # right after the diagnosis sentences in both DX texts and in neither of release 2's, no code, digit or
  # example, and none of release 3's link rule's words
  tests.test_r3_dx_prompts.LinkSentenceTests.test_the_constant_is_the_sentence_the_lead_decided
  tests.test_r3_dx_prompts.LinkSentenceTests.test_both_dx_texts_take_it_from_the_one_constant_and_no_copy
  tests.test_r3_dx_prompts.LinkSentenceTests.test_it_follows_the_diagnosis_sentences_in_each_dx_text
  tests.test_r3_dx_prompts.LinkSentenceTests.test_release_2_s_texts_hold_none_of_it
  tests.test_r3_dx_prompts.LinkSentenceTests.test_it_names_no_code_holds_no_digit_and_gives_no_example
  # release 3.2, the reference facts (D503; the owner's D499; D-X-42): the checker alone told CMS's facts for the codes
  # and modifiers the first coder wrote, only with CMS_FACTS checker and only in a round coded with ICD-10 on, release
  # 2's context and requests kept, the reader's request unchanged, a Resume's checker request the one first built,
  # each key exactly as written, a pair's rows read by date, no CPT modifier's definition, nothing but labels and stored
  # values, a size bound, and no module but studio.jobs reading the facts
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_the_block_sits_in_the_facts_slot_after_the_diagnoses_and_before_the_questions
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_with_icd10_checker_the_block_follows_the_icd10_facts_after_a_blank_line
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_the_reader_s_request_and_the_combination_are_the_same_with_the_facts_or_without
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_with_nothing_found_the_checker_is_sent_what_it_is_sent_today
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_with_icd10_off_the_context_and_both_requests_stay_release_2_s
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_a_resume_sends_its_checker_the_request_first_built_whatever_was_installed_or_set_since
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_a_kept_entry_of_another_shape_fails_the_round_before_its_checker_is_sent
  tests.test_cms_facts.LookupTests.test_the_three_code_block_is_pinned
  tests.test_cms_facts.LookupTests.test_keys_match_exactly_as_written
  tests.test_cms_facts.LookupTests.test_a_deleted_edit_is_not_told_and_a_pair_s_rows_are_each_read_by_the_date
  tests.test_cms_facts.LookupTests.test_no_cpt_modifier_definition_is_ever_told_even_if_a_row_held_one
  tests.test_cms_facts.LookupTests.test_the_block_holds_nothing_but_labels_and_stored_values
  tests.test_cms_facts.LookupTests.test_the_block_is_bounded_and_one_too_long_is_not_sent_at_all
  tests.test_cms_facts.HcpcsModifierImportTests.test_a_modifier_of_cpt_s_shape_refuses_the_whole_file_and_writes_nothing
  tests.test_cms_facts.NothingButTheCheckerReadsTheFactsTests.test_only_studio_jobs_imports_the_module_and_no_decision_reads_the_facts
  tests.test_no_rule_engine.NoRuleSetTests.test_the_reference_facts_hold_no_code_and_read_no_range_of_codes
  # release 3.2's refutation round 1 (F-r1-0-0, F-r1-0-2): Medicare's NCCI tables only on a Medicare claim
  tests.test_cms_facts.LookupTests.test_only_a_medicare_claim_keeps_medicare_s_tables
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_another_payer_s_claim_is_told_the_modifiers_alone_never_a_medicare_table
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_another_payer_s_claim_with_no_level_ii_modifier_is_sent_what_it_is_sent_today
  # release 3.2's refutation round 1 (F-r1-1-0): the PTP edits as CMS's newest version states them, for every date
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_an_earlier_quarter_s_round_is_told_the_edits_as_the_newest_ptp_version_states_them
  tests.test_cms_facts.PtpNewestVersionTests.test_an_edit_the_newest_version_deleted_back_to_its_first_day_is_never_told
  tests.test_cms_facts.PtpNewestVersionTests.test_a_changed_modifier_indicator_is_told_as_the_newest_version_states_it
  tests.test_cms_facts.PtpNewestVersionTests.test_a_date_no_installed_version_s_quarter_holds_is_answered_by_the_rows_own_dates
  # release 3.2's refutation round 2 (F-r2-0-1, F-r2-1-0; it took back round 1's F-r1-0-1): a modifier told by its long
  # descriptor, CMS's definition, as CMS wrote it - never its short one; a row of any other shape fails closed
  tests.test_cms_facts.HcpcsModifierImportTests.test_a_modifier_is_told_by_its_long_descriptor_as_cms_wrote_it_never_its_short_one
  tests.test_cms_facts.LookupTests.test_a_modifier_row_of_any_other_shape_fails_closed_never_told
  # release 3.2's refutation round 2 (F-r2-0-0): an MUE of 0, Medicare's non-payment, told on no line - the Medicare
  # bone graft lines ready or not supported and a GY line its must-not-move controls
  tests.test_cms_facts.LookupTests.test_an_mue_of_0_is_never_told_and_names_no_source
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_a_medicare_fusion_s_bone_graft_lines_ready_or_not_supported_are_told_no_mue_of_0
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_a_gy_line_whose_code_s_mue_is_0_is_told_its_modifier_alone
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_a_round_whose_only_facts_would_be_mues_of_0_is_sent_what_it_is_sent_today
  # release 3.2's refutation round 2 (F-r2-1-1): every PTP part CMS's file of the declared version, or nothing imported
  tests.test_cms_facts.PtpImportTests.test_each_part_must_be_the_declared_release_s_own_file_or_nothing_is_imported
  # release 3.2, the merged fix's refutation round 1 (merged/r1, F-r1-0-0; not the reference facts' round-1 ids of
  # that form): D-R32-5 (b) as amended - a correction its review marks needs_answer is never adopted, with ICD10
  # 'checker' as the merged fix installs it; the same correction marked ready is, as before
  tests.test_r3_dx_job.UndecidedCorrectionTests.test_a_correction_its_review_marks_needs_answer_is_not_adopted
  tests.test_r3_dx_job.UndecidedCorrectionTests.test_the_control_the_same_correction_marked_ready_is_adopted
  # (merged/r1, F-r1-0-2): D-R32-1 (a) as amended - a question of the round that names no line holds every line the
  # reader listed ready, D-R32-6 releasing none while it is open; lines not ready and the missed lines untouched
  tests.test_r3_dx_result.UnnamedQuestionHoldTests.test_a_reader_that_asks_naming_no_line_and_leaves_every_line_ready
  tests.test_r3_dx_result.UnnamedQuestionHoldTests.test_every_way_a_question_names_no_line_holds_the_ready_lines
  tests.test_r3_dx_result.UnnamedQuestionHoldTests.test_one_dispute_one_hold_releases_no_line_while_such_a_question_is_open
  tests.test_r3_dx_result.UnnamedQuestionHoldTests.test_lines_not_ready_and_the_missed_lines_are_untouched
  tests.test_r3_dx_result.UnnamedQuestionHoldTests.test_the_control_a_round_whose_every_question_names_a_line_holds_only_those
  # (merged/r1, F-r1-0-1 and F-r1-2-0; the lead's D510, D-R32-T3 amended a sixth time): the link sentence names any
  # link a guideline requires documented, never only one between two conditions - the fifth amendment's sentence
  # with exactly " between two conditions" deleted (LINK_D510, a constant); the text sent is held to its opening only
  tests.test_r3_dx_prompts.LinkSentenceTests.test_it_names_any_link_a_guideline_requires_never_only_one_between_two_conditions
  # release 3.2, the merged fix's refutation round 2 (merged/r2, F-r2-0-1): D-R32-5 (b) as amended again - a correction
  # whose review writes a question, or a reference to one, on itself is never adopted, though it says ready
  tests.test_r3_dx_job.UndecidedCorrectionTests.test_a_correction_whose_review_asks_is_not_adopted_though_it_says_ready
  # (merged/r2, F-r2-0-0, with F-r2-1-2's pin): D-R32-1 (a) as amended again - a question a review placed nowhere
  # names by an id, or writes on itself with one, holds no line of the other kind (D-X-52); one nothing names still
  # holds every ready line
  tests.test_r3_dx_result.UnnamedQuestionHoldTests.test_a_question_a_review_placed_nowhere_names_holds_no_line_of_the_other_kind
  # release 3.2, the final fix (the lead's D511 (1); D-R32-T3 amended a seventh time; the merged fix's round-1
  # findings F-r1-2-3 and F-r1-2-2): the link sentence asks nothing itself - the sixth amendment's sentence with
  # exactly "; otherwise ask" deleted, no text holding "otherwise ask", the ask fix 2's sentence's alone
  tests.test_r3_dx_prompts.LinkSentenceTests.test_it_asks_nothing_itself_its_ask_is_the_ask_sentence_s
  # (the lead's D511 (2); D-R32-T3 amended a seventh time, (g); the merged fix's round-1 finding F-r1-0-3):
  # READER_SYSTEM_DX's needs_answer meaning ends at "nothing to add", its seven words _ASK's release joined by
  # "until"; READER_SYSTEM, release 2's, byte for byte (D-X-41), and no other text holds the words
  tests.test_r3_dx_prompts.NeedsAnswerMeaningTests.test_the_reader_s_dx_meaning_ends_where_the_ask_sentence_releases
  tests.test_r3_dx_prompts.NeedsAnswerMeaningTests.test_release_2_s_reader_text_keeps_its_meaning_byte_for_byte
  tests.test_r3_dx_prompts.NeedsAnswerMeaningTests.test_no_other_text_holds_the_seven_words
  # release 3.2, the final fix's refutation (the lead's D519): D-R32-1 (a) as amended again - a question the reader
  # writes that names no line holds every line the reader listed ready, whatever review names it (a review placed
  # nowhere naming it by its id, writing its text on itself, naming an id both answers carry; the mirror)
  tests.test_r3_dx_result.UnnamedQuestionHoldTests.test_the_reader_s_question_naming_no_line_holds_every_ready_line_whatever_review_names_it
  # (the final fix's refutation, V7; the lead's D519): D-R32-5 (b) as amended again - a correction is never adopted
  # on a line the round asks about (combine's asked_about, the lines its asks() holds), through the job path and the
  # census; combine's asked_about pinned against the hold
  tests.test_r3_dx_job.AskedLineCorrectionTests.test_a_correction_on_a_line_the_round_asks_about_is_not_adopted
  tests.test_r3_dx_job.AskedLineCorrectionTests.test_the_controls_a_correction_on_a_line_the_round_does_not_ask_about_is_adopted
  tests.test_r3_dx_job.CorrectionCensusTests.test_nothing_is_adopted_on_a_line_the_round_asks_about
  tests.test_r3_dx_result.AskedAboutTests.test_asked_about_is_every_line_the_hold_holds
  tests.test_r3_dx_result.AskedAboutTests.test_a_line_the_round_asks_about_is_listed_whatever_its_status
  # release 4.1, the accuracy follow-up's instruction fixes (D-R41-1 to D-R41-3; the lead's D564), as the lead's D604
  # leaves them: D-R41-1 (the reader's site sentence) and D-R41-2 (the bilateral sentence) reverted for release 4.1 -
  # D601's fallback after four rounds each found an over-reach - so each DX text is main's byte for byte with exactly
  # D-R41-3's interpretation paragraph, the reader's "List each code once." main's again, no version or word of the
  # reverted sentences in either read or in any string of prompts.py, and the shapes a paid probe must measure before
  # they return sent neither; D-R41-3 from one constant, no code, digit or example, asking nothing, in neither of release
  # 2's texts; release 3.2's texts the 3.2 rebuild by their sha256, release 4.1's growth bounded over them; the review's
  # four cases and other members of each class through the job path, every category, payer and ICD-10 mode, the lines
  # as the replayed reads wrote them; no module but prompts.py naming D-R41-3's constant
  tests.test_r3_dx_prompts.DiagnosisTextsAreReleaseTwosRebuiltTests.test_release_3_2_s_texts_are_the_rebuild_without_release_4_1_s_parts
  tests.test_r3_dx_prompts.GrowthBoundTests.test_release_4_1_grows_each_dx_text_by_its_pinned_bound_alone
  tests.test_r41_accuracy.RevertedSentencesTests.test_prompts_holds_neither_constant_and_no_string_of_it_holds_their_words
  tests.test_r41_accuracy.RevertedSentencesTests.test_each_dx_text_is_main_s_byte_for_byte_with_exactly_the_interpretation_paragraph
  tests.test_r41_accuracy.RevertedSentencesTests.test_the_reader_lists_each_code_once_as_main_does
  tests.test_r41_accuracy.RevertedSentencesTests.test_release_2_s_texts_keep_list_each_code_once_byte_for_byte
  tests.test_r41_accuracy.RevertedSentencesTests.test_no_version_of_either_sentence_nor_any_of_their_words_reaches_either_read
  tests.test_r41_accuracy.LinesParagraphTests.test_the_constants_are_the_decided_sentences
  tests.test_r41_accuracy.LinesParagraphTests.test_both_dx_texts_take_them_from_their_constants_and_no_copy
  tests.test_r41_accuracy.LinesParagraphTests.test_a_paragraph_of_their_own_after_the_claim_paragraph_before_the_icd10_paragraph
  tests.test_r41_accuracy.LinesParagraphTests.test_release_2_s_texts_hold_none_of_it
  tests.test_r41_accuracy.LinesParagraphTests.test_the_interpretation_sentence_s_reach_and_limits
  tests.test_r41_accuracy.LinesParagraphTests.test_they_name_no_code_hold_no_digit_give_no_example_and_ask_nothing
  tests.test_r41_accuracy.OnlyRelease41SentencesTests.test_each_text_gains_release_4_1_s_sentences_and_loses_only_what_they_replace
  tests.test_r41_accuracy.ReviewCasesTests.test_each_review_case_s_reads_are_told_what_release_4_1_sends_and_the_round_holds_what_they_answered
  tests.test_r41_accuracy.GeneralRuleTests.test_every_member_of_each_class_in_every_category_payer_and_mode_is_told_the_same_sentences
  tests.test_r41_accuracy.GeneralRuleTests.test_a_round_coded_with_icd10_off_is_sent_release_2_s_texts_with_none_of_them
  tests.test_r41_accuracy.RevertedShapesTests.test_the_shapes_for_the_paid_probe_are_sent_neither_sentence_and_kept_as_replayed
  tests.test_r41_accuracy.NoCodeReadsThemTests.test_no_module_but_prompts_names_the_constants_or_holds_their_words
  # the section-word sentence (2026-12-19; the lead's D1129, after the anesthesia texts' D1060): both DX texts name the
  # words the shared section reader takes for a section marker's - exactly the reader's own, read from result.py -
  # and forbid them at the start of any line before the final JSON, one sentence from one constant, right after the
  # heading rule, in neither of release 2's texts; each DX text release 4.1's byte for byte with exactly that sentence;
  # every category's round coded with ICD-10 on or checker sent it, a round with ICD-10 off release 2's texts; the
  # reader unchanged (the kept sightings still fail closed, their obeying rewrites read exactly)
  tests.test_r3_dx_prompts.DiagnosisTextsAreReleaseTwosRebuiltTests.test_release_4_1_s_texts_are_the_rebuild_without_the_section_word_sentence
  tests.test_r3_dx_prompts.GrowthBoundTests.test_the_section_word_sentence_grows_each_dx_text_by_its_pinned_bound_alone
  tests.test_section_words.TheWordsAreTheReadersTests.test_the_sentence_names_exactly_the_reader_s_words_each_once
  tests.test_section_words.TheWordsAreTheReadersTests.test_the_words_are_the_marker_constants_in_the_order_the_texts_introduce_them_and_diagnosis_last
  tests.test_section_words.TheWordsAreTheReadersTests.test_the_list_is_read_from_the_constants_and_written_nowhere_else
  tests.test_section_words.TheWordsAreTheReadersTests.test_each_named_word_leading_a_line_is_one_the_reader_takes_for_a_marker_and_an_ordinary_word_is_not
  tests.test_section_words.TheWordsAreTheReadersTests.test_each_kept_sighting_is_a_line_the_sentence_forbids_and_its_rewrite_one_it_does_not
  tests.test_section_words.TheWordsAreTheReadersTests.test_a_longer_word_that_begins_with_a_marker_word_is_named_and_the_reader_takes_it_with_a_label
  tests.test_section_words.TheSentenceTests.test_the_constants_are_the_decided_words
  tests.test_section_words.TheSentenceTests.test_its_parts
  tests.test_section_words.TheSentenceTests.test_it_names_no_code_holds_no_digit_gives_no_example_and_asks_nothing
  tests.test_section_words.TheTextsTests.test_both_dx_texts_hold_it_once_from_its_constant_after_the_heading_rule_before_the_json
  tests.test_section_words.TheTextsTests.test_each_dx_text_is_release_4_1_s_with_exactly_the_sentence
  tests.test_section_words.TheTextsTests.test_release_2_s_texts_the_answer_step_s_and_the_specialty_check_s_hold_none_of_it
  tests.test_section_words.TheTextsTests.test_no_module_but_prompts_holds_its_words_or_names_its_constants
  tests.test_section_words.TheRoundsAreToldItTests.test_a_round_coded_with_icd10_on_or_checker_in_every_category_sends_both_reads_the_sentence
  tests.test_section_words.TheRoundsAreToldItTests.test_a_round_coded_with_icd10_off_or_out_of_the_scope_is_sent_release_2_s_texts_without_it
  tests.test_section_words.TheReaderIsUnchangedTests.test_each_sighting_leaves_the_round_unread_and_the_obeying_line_reads_exactly
  # release 4.1, the ICD-10 follow-up (the lead's D569, on the owner's D568: code only retrieves official data), as
  # D-R41-6 stands after the lead's D592 and REPAIR-1: with ICD10 checker the second check is given the Official
  # Guidelines' sections and the Tabular List's notes on every code the first coder proposed that the release's list
  # holds - the owner's eleven cases and the rule beyond them, the lines as the replayed reads wrote them; the Index
  # lookup and the reader's index_entry deferred (D592); nothing with ICD10 on, no release in force, or no pinned
  # archive (the guidelines alone, under a heading that says so); the guidelines files from CMS's PDFs; only
  # studio.jobs imports the module
  tests.test_r41_icd_official.ElevenCasesTests.test_each_of_the_eleven_cases_s_checker_is_given_the_official_text_it_turns_on
  tests.test_r41_icd_official.BeyondTheElevenTests.test_every_member_of_the_class_is_given_the_same_retrieval_and_kept_lines_stay
  tests.test_r41_icd_official.IndexLookupDeferredTests.test_the_reader_is_asked_for_no_index_entry_and_the_checker_s_texts_are_unchanged
  tests.test_r41_icd_official.IndexLookupDeferredTests.test_no_index_text_reaches_the_checker_whatever_index_entry_the_reader_writes
  tests.test_r41_icd_official.IndexLookupDeferredTests.test_the_archive_is_read_for_its_tabular_list_alone
  tests.test_r41_icd_official.HeadingTests.test_with_no_archive_installed_nothing_claims_tabular_text
  tests.test_r41_icd_official.HeadingTests.test_with_notes_following_the_heading_says_so_and_names_no_index
  tests.test_r41_icd_official.HeadingTests.test_no_diagnosis_the_list_holds_gives_the_guidelines_heading
  tests.test_r41_icd_official.WhenNothingIsGivenTests.test_a_round_coded_with_icd10_on_is_given_none_of_it
  tests.test_r41_icd_official.WhenNothingIsGivenTests.test_a_first_lookup_that_found_no_release_in_force_gives_none_of_it
  tests.test_r41_icd_official.WhenNothingIsGivenTests.test_no_archive_installed_or_one_not_pinned_gives_the_guidelines_alone
  tests.test_r41_icd_official.GuidelinesFilesTests.test_each_fiscal_year_s_file_names_cms_s_pdf_and_holds_every_section_from_its_heading
  tests.test_r41_icd_official.GuidelinesFilesTests.test_only_studio_jobs_imports_the_module
  # REPAIR-1, the refutation's findings: nothing the reader wrote in the block but a code the release's list holds
  # (ID-1, RET-6), the diagnoses as result reads them (RET-10), the seventh character's meanings (RET-11); a level
  # given above only when its notes are in the block, the bound holding with its left-out line (RET-9, ID-4); the
  # archive read once a process and never kept as missing (INST-4, INST-3); a Resume sent the request first built,
  # a kept archive gone failing the round (ID-2)
  tests.test_r41_icd_official.OfficialBlockHoldsNoReaderTextTests.test_a_code_written_with_line_breaks_never_enters_the_official_block
  tests.test_r41_icd_official.OfficialBlockHoldsNoReaderTextTests.test_a_code_the_list_does_not_hold_or_of_any_length_is_left_out
  tests.test_r41_icd_official.OfficialBlockHoldsNoReaderTextTests.test_an_index_entry_the_reader_writes_anyway_never_reaches_the_checker
  tests.test_r41_icd_official.ReaderAsResultReadsItTests.test_a_diagnoses_written_as_one_object_is_d1
  tests.test_r41_icd_official.SeventhCharacterTests.test_a_seventh_character_s_note_comes_with_its_characters_meanings
  tests.test_r41_icd_official.GivenAboveAndBoundTests.test_a_level_is_named_given_above_only_when_its_notes_are_in_the_block
  tests.test_r41_icd_official.GivenAboveAndBoundTests.test_the_block_with_its_left_out_line_never_passes_its_bound
  tests.test_r41_icd_official.GivenAboveAndBoundTests.test_the_diagnoses_left_out_are_named_in_one_line
  tests.test_r41_icd_official.ArchiveReadOnceTests.test_four_threads_reaching_a_cold_archive_together_parse_it_once
  tests.test_r41_icd_official.ArchiveReadOnceTests.test_an_archive_placed_after_the_worker_first_looked_is_read_on_the_next_request
  tests.test_r41_icd_official.ArchiveReadOnceTests.test_a_read_that_failed_once_is_tried_again
  tests.test_r41_icd_official.ArchiveReadOnceTests.test_an_archive_that_is_not_the_pinned_file_is_read_again_only_once_its_file_changes
  tests.test_r41_icd_official.ResumeKeepsTheBlockTests.test_the_archive_present_on_both_passes_gives_the_request_first_built
  tests.test_r41_icd_official.ResumeKeepsTheBlockTests.test_an_archive_installed_between_the_passes_leaves_the_request_first_built
  tests.test_r41_icd_official.ResumeKeepsTheBlockTests.test_an_archive_the_round_kept_and_gone_fails_the_round_before_its_checker
  # REPAIR-2 (round 2's BLK-R2-1): a Resume that reuses the paid checker sends nothing and never fails on the archive
  tests.test_r41_icd_official.ReusedCheckerSendsNothingTests.test_a_resume_that_sends_nothing_ends_done_with_the_kept_archive_gone
  tests.test_r41_icd_official.ReusedCheckerSendsNothingTests.test_a_resume_that_sends_nothing_ends_done_when_the_archive_reads_badly_once
  # REPAIR-2 (BLK-R2-1 to its class): the CMS facts' kept sources likewise, and still fail closed for a checker sent
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_a_resume_that_reuses_the_paid_checker_is_never_failed_by_a_kept_source_it_would_not_send
  tests.test_cms_facts.TheCheckerIsToldTheFactsTests.test_a_kept_source_not_as_kept_still_fails_a_resume_that_sends_its_checker
  # the switch to Claude Opus 5.6 (D1259, D1260): what the installed models send beside release 4.8's requests
  tests.test_coding_models.InstalledModelsTests.test_installed_env_is_what_the_installer_writes
  tests.test_coding_models.RoundModelTests.test_a_documents_own_round_takes_each_sends_own
  tests.test_coding_models.RoundModelTests.test_a_later_rounds_reader_and_checker_take_the_answered_model
  tests.test_coding_models.RoundModelTests.test_every_send_of_an_anesthesia_round_takes_the_anesthesia_model_answered_or_not
  tests.test_coding_models.MovedRequestsTests.test_with_icd10_off
  tests.test_coding_models.MovedRequestsTests.test_with_icd10_on
  tests.test_coding_models.MovedRequestsTests.test_with_icd10_checker_as_installed
  tests.test_coding_models.MovedRequestsTests.test_told_the_release_in_force
  tests.test_coding_models.MovedRequestsTests.test_they_go_on_the_wire_stored_and_priced_as_the_model_they_name
  tests.test_coding_models.MovedRequestsTests.test_an_anesthesia_round
  tests.test_coding_models.MovedRequestsTests.test_an_answered_round
  tests.test_coding_models.MovedRequestsTests.test_a_round_told_a_corrected_date
  tests.test_coding_models.SpecialtyCheckTests.test_its_three_reads_are_moved_by_their_models_name_alone
  tests.test_coding_models.SpecialtyCheckTests.test_an_install_between_two_passes_pays_for_no_read_twice
  tests.test_coding_models.SpecialtyCheckTests.test_a_read_that_may_have_been_billed_is_not_sent_again_on_the_new_model
  tests.test_coding_models.KeptCheckTests.test_one_that_answered_then_one_that_may_have_been_billed_then_the_newest
  tests.test_coding_models.QuoteCheckTests.test_a_documents_own_is_moved_by_its_models_name_alone
  tests.test_coding_models.QuoteCheckTests.test_an_install_between_two_rounds_buys_no_second_one
  tests.test_coding_models.QuoteCheckTests.test_one_that_may_have_been_billed_is_not_sent_again_on_the_new_model
  tests.test_coding_models.FinishedOnTheModelItBeganWithTests.test_an_install_between_two_passes_moves_neither_way
  # the codes of 2027 and of late 2026: which rounds are told which sheet, both reads always the same one, in every
  # round and pass of a document; each sheet the pinned file; and every other round asked as before
  tests.test_code_year.TheYearTests.test_a_year_begins_on_its_first_day_and_there_is_none_before_the_first
  tests.test_code_year.TheYearTests.test_the_next_year_is_one_more_row_and_one_more_file
  tests.test_code_year.TheSheetTests.test_each_year_s_sheet_is_the_real_one_in_plain_text
  tests.test_code_year.TheSheetTests.test_a_file_that_is_not_the_pinned_one_is_refused
  tests.test_code_year.TheRoleTextsTests.test_each_is_today_s_text_with_the_year_and_one_sentence_more
  tests.test_code_year.TheRoleTextsTests.test_a_text_that_names_its_year_elsewhere_or_not_at_all_is_not_changed_by_halves
  tests.test_code_year.TheRequestTests.test_the_sheet_stands_first_in_a_block_of_its_own_that_is_always_marked
  tests.test_code_year.TheRequestTests.test_with_none_the_request_is_what_it_was
  tests.test_code_year.TheDateChoosesTests.test_both_reads_are_told_each_sheet_from_its_first_day_on_and_none_a_day_before_the_first
  tests.test_code_year.TheDateChoosesTests.test_with_no_date_or_one_that_is_none_the_document_s_own_is_read_with_the_sheet
  tests.test_code_year.TheDateChoosesTests.test_a_corrected_date_stands_before_the_typed_one
  tests.test_code_year.TheDateChoosesTests.test_with_icd10_off_a_round_stays_release_2_s
  tests.test_code_year.TheDateChoosesTests.test_the_year_leaves_nothing_in_the_round_s_context
  tests.test_code_year.EveryRoundOfADocumentTests.test_each_is_told_by_the_date_it_is_made_with
  tests.test_code_year.CodedAgainWithTheAddendumTests.test_that_round_is_told_by_the_document_s_date_too
  tests.test_code_year.ALaterPassTests.test_a_reader_paid_here_and_its_checker_are_told_the_very_same_sheet
  tests.test_code_year.ALaterPassTests.test_a_reader_release_6_8_paid_was_told_no_sheet_and_neither_is_its_checker
  tests.test_code_year.ALaterPassTests.test_a_reader_told_another_release_s_sheet_gives_its_checker_that_one
  tests.test_code_year.ALaterPassTests.test_a_reader_of_another_mode_or_an_unknown_year_ends_the_round_with_no_checker
  tests.test_code_year.AChangedSheetTests.test_it_ends_a_round_of_the_year_before_anything_is_counted_or_sent_and_no_other
  tests.test_code_year.TheJudgeTests.test_a_round_s_texts_are_those_named_with_its_own_year_and_no_other_s
  tests.test_code_year.WhatItCostsTests.test_the_run_cards_and_the_money_count_what_was_written_and_read
  tests.test_code_year.WhatItCostsTests.test_the_worst_case_is_never_under_what_can_be_billed
  # what CMS's file says of a HCPCS code the first coder wrote that is not in force on the day (HE-1 to HE-5): the file
  # read whole or refused, no CPT or dental word in it; the newest one begun on the day; the ruling's words, for exactly
  # those codes and the ones that began the day after, a day's all or none; told to the second check alone, whoever
  # pays, by the corrected date, and nothing but its words moved; the request as before where every code is in force and
  # the one first built on every pass, and none sent on a changed file; no round paid again for a file installed since;
  # the page's sentence, and a draft stored without it made again
  tests.test_hcpcs_codes.ImportTests.test_each_code_is_kept_by_its_long_words_and_its_days_and_nothing_else_of_its_record
  tests.test_hcpcs_codes.ImportTests.test_a_file_that_is_not_as_cms_lays_it_out_is_refused_whole
  tests.test_hcpcs_codes.ImportTests.test_one_zip_is_loaded_once_as_modifiers_and_once_as_codes_and_never_twice_as_one_kind
  tests.test_hcpcs_codes.TheFileOfTheDayTests.test_the_newest_file_begun_on_the_day_is_the_round_s
  tests.test_hcpcs_codes.TheWordsTests.test_the_words_letter_for_letter
  tests.test_hcpcs_codes.TheWordsTests.test_the_day_s_three_forms
  tests.test_hcpcs_codes.TheWordsTests.test_a_code_is_told_on_every_day_it_is_not_in_force_and_on_no_other
  tests.test_hcpcs_codes.TheWordsTests.test_the_codes_that_began_the_day_after_are_told_while_they_are_in_force
  tests.test_hcpcs_codes.TheWordsTests.test_only_a_code_exactly_as_written_is_looked_up_and_no_other_is_told
  tests.test_hcpcs_codes.TheWordsTests.test_a_day_s_codes_that_would_pass_sixty_thousand_characters_are_left_out_whole
  tests.test_hcpcs_codes.TheWordsTests.test_a_file_or_a_row_that_is_not_as_kept_fails_closed
  tests.test_no_rule_engine.NoRuleSetTests.test_an_entry_is_found_by_the_code_written_or_its_first_day_and_nothing_else
  tests.test_hcpcs_codes.TheRoundTests.test_the_second_check_is_told_after_the_cms_facts_and_before_the_official_text
  tests.test_hcpcs_codes.TheRoundTests.test_every_payer_s_claim_is_told_and_only_its_second_check
  tests.test_hcpcs_codes.TheRoundTests.test_a_corrected_date_chooses_the_file
  tests.test_hcpcs_codes.TheRoundTests.test_nothing_but_the_words_moves_where_both_coders_find_the_ended_code_ready
  tests.test_hcpcs_codes.TheRoundTests.test_a_round_whose_codes_are_all_in_force_is_asked_as_without_the_file
  tests.test_hcpcs_codes.TheRoundTests.test_a_later_pass_builds_the_request_first_built_though_a_newer_file_came_between
  tests.test_hcpcs_codes.TheRoundTests.test_a_file_no_longer_as_kept_ends_the_round_before_its_second_check_is_counted
  tests.test_hcpcs_codes.TheRoundTests.test_a_pass_whose_second_check_is_paid_reads_no_file
  tests.test_answers_api.CorrectedDateTests.test_the_correction_in_force_is_refused_though_a_file_of_cms_s_codes_was_installed_since
  tests.test_hcpcs_codes.WhatItWouldReportTests.test_the_sentence
  tests.test_hcpcs_codes.WhatItWouldReportTests.test_no_sentence
  tests.test_hcpcs_codes.WhereItIsPrintedTests.test_a_draft_stored_without_it_is_made_again_once
  # the console says in time that a file of codes runs out (TW-1 to TW-3): every kind a round reads and no other; its
  # last day in the daily record, after what that held before; the borders to the day, and of each what is true of it;
  # no day silent before a round lacks one, a quarter left out included; and the operator's page alone, from the record
  # alone, whatever that holds
  tests.test_tables_watch.WhatIsWatchedTests.test_each_kind_a_round_reads_by_its_date_and_no_other
  tests.test_tables_watch.WhatIsWatchedTests.test_the_last_day_of_each_kind_s_newest_file_and_of_the_newest_sheet_in_one_statement
  tests.test_tables_watch.WhatIsWatchedTests.test_a_quarter_left_out_ends_its_kind_until_the_later_file_begins
  tests.test_tables_watch.TheRecordTests.test_the_daily_record_holds_the_last_days_after_all_it_held_before
  tests.test_tables_watch.TheRecordTests.test_the_card_reads_what_the_daily_run_wrote_of_every_file_of_a_quarter
  tests.test_tables_watch.TheCardTests.test_a_file_of_cms_is_warned_of_from_thirty_days_before_its_last_day_until_a_newer_one_is_installed
  tests.test_tables_watch.TheCardTests.test_files_that_end_on_one_day_stand_in_one_line_which_says_of_each_what_is_true_of_it
  tests.test_tables_watch.TheCardTests.test_the_yearly_sheet_is_warned_of_from_sixty_days_before_its_year_ends
  tests.test_tables_watch.NoDayIsSilentTests.test_every_day_to_march_2028_with_live_s_files_and_with_release_6_10_s
  tests.test_tables_watch.NoDayIsSilentTests.test_a_quarter_left_out_is_warned_of_on_each_of_its_days_and_nothing_is_that_no_round_lacks
  tests.test_tables_watch.ThePageTests.test_the_operator_reads_a_warning_marked_and_the_quiet_sentence_plain
  tests.test_tables_watch.ThePageTests.test_days_written_in_another_form_are_said_not_to_be_read_and_the_page_still_answers
  tests.test_tables_watch.ThePageTests.test_the_two_cards_take_one_statement_and_the_page_reads_no_table_of_codes
  tests.test_tables_watch.ThePageTests.test_nobody_else_is_told
  # the date of service nobody typed, read by the specialty check's first two reads (DA-1 to DA-6 of the ruling
  # 2026-12-27-cpt-studio-date-by-agents.md): both questions the pinned ones, and neither answer ever read as the other;
  # a typed date, a bulk file and ICD-10 off asked and kept as before, and the referee told of no date; a settled
  # document coded byte for byte like the same one with that date typed, and in every later round; no date where a
  # guard refuses it, where one stands, once the first coder is paid, or after an error, and the document coded all the
  # same; no read paid for twice; and where the date came from said by the page, the report and the console
  tests.test_first_reading.TextTests.test_both_long_texts_are_pinned_and_end_with_todays
  tests.test_first_reading.TextTests.test_the_question_of_the_date_is_the_bulk_uploads_but_for_one_sentence
  tests.test_first_reading.RequestTests.test_everything_but_the_question_is_todays
  tests.test_first_reading.RequestTests.test_the_referee_is_told_of_no_date
  tests.test_first_reading.ReplyTests.test_the_date_is_read_or_there_is_none_and_the_verdict_stands_or_its_read_is_missing
  tests.test_first_reading.AskedTests.test_a_typed_date_a_bulk_file_and_icd_10_off_are_asked_and_kept_as_today
  tests.test_first_reading.AskedTests.test_an_undated_document_is_asked_both_questions_and_its_referee_what_it_is_asked_today
  tests.test_first_reading.SettledTests.test_a_settled_document_is_coded_byte_for_byte_like_the_same_with_that_date_typed
  tests.test_first_reading.SettledTests.test_a_round_given_its_date_keeps_what_one_made_with_it_keeps
  tests.test_first_reading.SettledTests.test_every_later_round_of_the_document_is_made_with_the_date
  tests.test_first_reading.LeftOpenTests.test_whichever_guard_refuses_the_date_the_document_is_coded_as_one_with_none
  tests.test_first_reading.LeftOpenTests.test_an_error_at_any_step_codes_the_document_as_one_with_none
  tests.test_first_reading.LeftOpenTests.test_nothing_is_written_over_a_date_or_into_a_document_that_is_gone
  tests.test_first_reading.LeftOpenTests.test_a_date_never_reaches_a_round_whose_first_coder_was_paid_without_it
  tests.test_first_reading.OnceTests.test_a_stop_during_either_read_asks_each_once_and_settles_once
  tests.test_first_reading.OnceTests.test_a_worker_lost_between_the_date_and_the_record_asks_nothing_again
  tests.test_first_reading.OnceTests.test_a_pass_that_finds_the_date_given_by_another_of_its_round_goes_on_with_it
  tests.test_first_reading.OnceTests.test_a_retry_asks_only_what_was_not_paid
  tests.test_first_reading.OnceTests.test_a_read_of_unknown_end_is_no_answer_and_is_never_sent_again
  tests.test_first_reading.ShownTests.test_every_kind_of_upload_settles_and_says_where_its_date_came_from
  tests.test_first_reading.ShownTests.test_the_words_kept_hold_no_hidden_mark_and_say_that_they_were_cut
  tests.test_first_reading.ShownTests.test_where_the_date_came_from_is_told_once_no_review_runs
  tests.test_first_reading.ShownTests.test_a_corrected_date_is_shown_beside_where_the_first_came_from
  # the suite in parts (CPT_STUDIO_CI_PART): the workflow runs every part once, and every test that discovery finds is
  # in exactly one of them. Here as well as in the suite, where a part left out could take these tests along with it
  tests.test_suite_parts.WorkflowTests.test_the_workflow_runs_each_part_once_and_the_rest_and_lets_none_be_skipped
  tests.test_suite_parts.RealSuiteTests.test_every_test_found_is_in_exactly_one_part
  # what --phase db-update asks the database, asked of the app's own tables: what is under way, which loops of the
  # worker beat, and the rows of every table with those that were there before a moment
  tests.test_db_update.DatabaseUpdateReadsTests.test_a_job_or_a_request_counts_while_it_has_not_ended_and_only_then
  tests.test_db_update.DatabaseUpdateReadsTests.test_a_recording_counts_until_ten_minutes_after_it_was_last_heard_from
  tests.test_db_update.DatabaseUpdateReadsTests.test_the_worker_s_loops_that_beat_since_a_moment
  tests.test_db_update.DatabaseUpdateReadsTests.test_every_table_is_counted_and_what_was_there_before_a_moment_apart
  tests.test_db_update.DatabaseUpdateReadsTests.test_the_server_counts_what_was_changed_and_what_was_removed_and_no_row_that_was_added
  tests.test_db_update.DatabaseUpdateReadsTests.test_who_beats_is_who_the_installer_waits_for
  # which packages of an image wait for an update (cpt-studio-packages.sh): a list is whole or not printed, and read with
  # no network; what waits is named; a question that nobody answered is never "nothing waits"; the advisories set aside
  # are those of this script's own audit; and the workflow that asks every week cancels nothing and is red for what waits
  tests.test_system_packages.ListTests.test_it_names_the_image_and_its_revision_and_then_every_package_installed_in_order
  tests.test_system_packages.ListTests.test_the_image_is_read_with_no_network_no_secret_and_nothing_mounted
  tests.test_system_packages.ListTests.test_an_image_that_others_make_is_named_by_its_pin_and_has_no_revision
  tests.test_system_packages.ListTests.test_a_list_that_is_not_whole_is_not_printed
  tests.test_system_packages.CheckTests.test_nothing_waits_is_said_of_a_list_that_debian_and_pypi_were_asked_about_whole
  tests.test_system_packages.CheckTests.test_a_newer_version_in_the_security_archive_is_named_with_what_is_installed_and_what_mends_it
  tests.test_system_packages.CheckTests.test_an_advisory_about_a_python_package_is_named_once_with_the_version_that_mends_it
  tests.test_system_packages.CheckTests.test_the_advisories_set_aside_are_those_of_the_gate_s_own_audit_and_no_other
  tests.test_system_packages.CheckTests.test_a_question_that_nobody_answered_is_never_nothing_waits
  tests.test_system_packages.CheckTests.test_a_list_whose_form_is_wrong_is_refused_before_anybody_is_asked
  tests.test_system_packages.CheckTests.test_what_waits_for_an_image_s_maker_is_named_and_red_only_once_it_was_built_anew
  tests.test_system_packages.CheckTests.test_the_registry_is_asked_only_when_it_decides_and_must_name_both_builds
  tests.test_system_packages.CheckTests.test_the_database_s_image_is_asked_about_at_alpine_and_at_postgresql
  tests.test_system_packages.CheckTests.test_an_older_minor_and_a_major_that_is_mended_no_more_are_named_first
  tests.test_system_packages.CheckTests.test_a_package_of_alpine_is_named_once_with_the_newest_version_that_mended_its_source
  tests.test_system_packages.CheckTests.test_the_helper_s_image_is_asked_about_at_the_debian_it_is_of
  tests.test_system_packages.CheckTests.test_a_question_about_the_database_that_nobody_answered_is_never_nothing_waits
  tests.test_system_packages.CheckTests.test_a_list_of_another_s_image_whose_form_is_wrong_is_refused_before_anybody_is_asked
  tests.test_system_packages.CheckTests.test_used_in_another_way_it_says_how_it_is_used
  tests.test_system_packages.WorkflowTests.test_it_asks_every_week_about_the_image_that_serves_and_cancels_nothing
  tests.test_system_packages.WorkflowTests.test_what_waits_is_red_but_on_a_pull_request_and_what_cannot_be_told_is_red_there_too
  tests.test_system_packages.WorkflowTests.test_the_lists_of_the_images_that_others_make_are_those_of_the_installer_s_pins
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

# Release 4 (lane S0's contract, section 10; the lead's R4-1 to R4-6): lane S0's scaffold runs here whole - billing's
# settings, every hook inert while off and each in its place, the routes and their stubs' markers, the contract's
# billing entries - and must run and pass with none skipped, judged as the pins above are: a bare 'OK' summary, and
# each of its test classes named in the log by a passing test, so no class of it leaves the gate by vanishing, by a
# rename or by a skip. Each lane's own pins join release4_pins at integration, as its NEEDS.md names them.
release4_pins=(
  tests.test_r4_scaffold
)
release4_classes=(SettingsTests SourceTests OffTests SettleHookTests UploadHookTests RestartHookTests
  AnswersRestartHookTests SessionHookTests SweepHookTests ConsoleSlotTests RouteTests ContractTests)
require_release4_pins() {  # <log>
  local class
  if ! grep -qx 'OK' "$1"; then
    echo "Release 4's pins: a test of the run failed or was skipped." >&2
    exit 1
  fi
  for class in "${release4_classes[@]}"; do
    if ! grep -qE "\\(tests\\.test_r4_scaffold\\.${class}\\.[A-Za-z0-9_]+\\) \\.\\.\\. ok$" "$1"; then
      echo "Release 4's pin: tests.test_r4_scaffold.${class} did not run and pass." >&2
      exit 1
    fi
  done
}
PYTHONUNBUFFERED=1 "$python" manage.py test "${release4_pins[@]}" --noinput -v 2 2>&1 | tee "$log"
require_release4_pins "$log"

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
# Release 3 (lane A, phase A2): test_install_answer_step (the close settles the answer runs; X7's list).
# Release 3.2 (D503): test_install_cms_facts (the CMS files the reference facts read, pinned).
# The switch to Claude Opus 5.6 (D1259): test_install_coding_models (the model of each coding send in every container).
# Release 4 (lane RL): test_install_release4 (billing's mode and price in every container, --billing, the receipt,
# preflight and verify, manage billing-grant, the vhost admitting billing's routes) and test_walk_contract (the
# two contract readers held to each other, the billing answers among them).
# The accuracy test of Dictation's agents (ops/eval_dictation): test_eval_dictation (its cap, its ledger, how the
# judge's answers are counted).
# The database's container replaced on its data (--phase db-update): test_install_db_update (every refusal, the way back
# from every failure, and never two servers on the one volume).
for module in test_install test_install_coding test_verify_login test_verify_scan_customer test_install_release3 \
    test_install_icd10cm test_install_fk_targets test_install_answer_step eval.test_eval test_install_release4 \
    test_install_cms_facts test_install_icd10cm_tables test_install_coding_models \
    test_walk_contract test_eval_dictation test_install_db_update; do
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
# browser tests in M2, one after decisions-3, one in test wave 1). Release 4 (lane RL): 97 with fifteen new non-browser
# tests - six of the dev preview's billing (its two static files, billing off, every state against the contract and
# its figures, the CSV, cents, the owner's acts) and nine of the walk's billing (the console's billing paths, the
# funded practice, the summary and the CSV, the one charge, the price line, the Billing view, money and CSV reading,
# the run's reads, the ledger's wait) - three of which are named here; the browser gate's floor 143. Release 4's
# round 1 (lane RL): 101 with four more - the menu views measured once their route drew them, the price line and the
# Billing view read as rendered, a run's billing-off sidebar line, the preview charging an upload - two of which are
# named here; and two browser tests, the billing readers on pages of their own and the billing steps on the preview
# with billing on (which runs only where lane CU's page and lane CB's billing.js are on the branch: the integration
# head), so the browser gate's floor is 149. Release 4's round 2 (lane RL): 105 with four more - the answers-file run
# judging its later round's billing, main() never stopping that run for money, the activity CSV read around the
# upload and held to J3 row by row, the price line and the Billing view read only as seen - two of which are named
# here; and one browser test, the SEEN reading on pages of its own, so the browser gate's floor is 154. Release 4's
# round 3 (lane RL): 108 with three more - the answers-file run counting the document's charges on every page of J2
# back to its upload before and after its round, and its wait for a first charge still on its way, and the Billing
# view listing the walk's document only by its own row - two of which are named here; and one browser test, that
# row read on pages of its own, so the browser gate's floor is 158. Release 4's round 4 (lane RL): 113 with five
# more - the activity CSV's refusal scanned as an API answer is (its reader, and main() whole), the credit phrases
# taking node's own white space between their words, and the page's uncaught errors as the run check page.errors
# (its check, and main() whole) - three of which are named here; and one browser test, page.errors on pages of its
# own, so the browser gate's floor is 164. The Excel download (D437; carried onto release 4's main, D544): 119 with the
# Excel lane's six non-browser tests - the walk's reader of the approved Excel file (stored or deflated, each fault its
# own check: the markers, the AMA line, the fourteen headers, the approved codes, the third sheet's approved diagnoses),
# one Excel file a run, the export dialog read on every export, each download kept as one file inside --out at 0600, and
# every document's folder under --out's own documents folder (two tests) - one of which is named here; and one browser
# test, each download one file at 0600 in a browser launched as main launches it, so the browser gate's floor is
# 171.
require_walk_passed() {  # <log>
  local passed failed todo todo_lines skipped_otherwise
  passed=$(sed -nE 's/^# pass ([0-9]+)$/\1/p' "$1" | tail -n 1)
  failed=$(sed -nE 's/^# fail ([0-9]+)$/\1/p' "$1" | tail -n 1)
  todo=$(sed -nE 's/^# todo ([0-9]+)$/\1/p' "$1" | tail -n 1)
  todo_lines=$(grep -cE ' # TODO( |$)' "$1" || true)
  skipped_otherwise=$(grep -E ' # SKIP' "$1" | grep -cvE ' # SKIP no Playwright at ' || true)
  if [[ -z "$passed" || "$passed" -lt 119 || "$failed" != 0 || "$todo" != 0 || "$todo_lines" != 0 \
        || "$skipped_otherwise" != 0 ]] \
      || ! grep -qE '^ok [0-9]+ - the denylist scan finds exactly what every vector of customer-denylist\.json says, as its other readers do$' "$1" \
      || ! grep -qE '^ok [0-9]+ - the walk reads an Excel download as the server lays it out, stored or deflated, and each fault fails its own check$' "$1" \
      || ! grep -qE "^ok [0-9]+ - the shared quote-match vectors: the walk's own copy of the viewer's rule gives every case's answer$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 3 on the page \(R3-16; D-X-74, D-X-76\): the diagnoses outside the codes list, the pointers, found answers with nothing picked, the earlier answers, the date and the banner$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 3 \(D-X-76; decisions-2 Q9\): the answers file goes in one send - every found answer used, the file's answers typed, the corrected date - and its round lists them$" "$1" \
      || ! grep -qE "^ok [0-9]+ - every /ops/ path is 404 to the customer and never 200 to nobody, its POSTs with the session's CSRF token$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(R4-2\): a document is charged once, minus its price, when its first round is written done, and never when it failed or was stopped$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(section R\): the console's billing pages, its export, the spending export and the five billing acts are probed 404 to the customer$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(J1, J2\): every billing state of the preview holds to the contract and adds up as the server's figures do$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(round 1, RL-r1-0-3\): the preview charges a document uploaded while billing is on once its first round settles - and no frozen row names an upload$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(round 1, RL-r1-0-6\): while billing is off a run reads the sidebar line where the page stands, and money there fails billing.view$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(round 2, RL-r2-0-1\): the answers-file run judges the later round it makes - never a second charge, the Billing view listing the document the ledger names$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(round 2, RL-r2-0-3\): the activity CSV is J3's row by row, and is read again once the upload settled - one new charge row, minus the price as J3 writes it$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(round 3, RL-r3-0-0\): the answers-file run counts the document's charges on every page of J2 back to its upload, before its round and after it - the same count wanted, so the walk's round charges a never-billable document nothing and a second charge is seen wherever the first sits$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(round 3, RL-r3-0-1\): the Billing view lists the walk's document only by its own row - a row of an earlier document of the same title, drawn where this one's is not, fails billing\.view$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(round 4, RL-r4-0-0\): the activity CSV's answer is scanned whatever its status - a refusal's body as an API answer is, so a leak in billing off's 404 fails scan\.billing as one in GET /api/billing's does$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(round 4, RL-r4-0-3\): main\(\) records every uncaught page error as the run check page\.errors, which fails the run whatever the billing mode$" "$1" \
      || ! grep -qE "^ok [0-9]+ - release 4 \(round 4, RL-r4-0-4\): the credit phrases take node's own white space between their words and nothing else - the set ops/scan_customer\.py is held to$" "$1" \
      || ! grep -qE "^ok [0-9]+ - the operator gate's control needs no operator: the admin gate, the doctors' 404, the member refused \(A11\)$" "$1"; then
    echo "Browser-walk tests: passed ${passed:-none}, failed ${failed:-unknown}, todo ${todo:-unknown} (${todo_lines} TODO lines), ${skipped_otherwise} skipped for a reason other than no Playwright, or a named test did not run." >&2
    exit 1
  fi
}
node --test --test-reporter=tap ops/test_walk.cjs 2>&1 | tee "$log"
require_walk_passed "$log"

cd "$repo_root"
# One advisory is set aside, by name; any other fails this step as before (D1266). CVE-2026-137940 (GHSA-rr9w-vmjp-9cg9,
# published 2026-12-22): ImageMath's integer divide and modulo crash in every Pillow before 13.1.0, which is not released
# yet. Nothing here imports ImageMath. tests/test_r46_formats.py (PinTests) holds that, and holds this line to the pin
# pillow==13.0.0: the exception goes when 13.1.0 is pinned. .github/workflows/test.yml says the same of the rebuild, and
# cpt-studio-packages.sh, which asks about the image that serves, reads its exceptions from this line.
"$python" -m pip_audit --ignore-vuln CVE-2026-137940 -r cpt-studio/requirements.txt -r cpt-studio/requirements-dev.txt
