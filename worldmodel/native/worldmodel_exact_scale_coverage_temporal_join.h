#ifndef WORLDMODEL_EXACT_SCALE_COVERAGE_TEMPORAL_JOIN_H
#define WORLDMODEL_EXACT_SCALE_COVERAGE_TEMPORAL_JOIN_H

#include "worldmodel_coverage_qualified_temporal_replay.h"
#include "worldmodel_exact_clock_scale_receipt.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_EXACT_SCALE_COVERAGE_TEMPORAL_JOIN_ABI_VERSION UINT32_C(125)
#define WM_EXACT_SCALE_COVERAGE_TEMPORAL_VALID UINT32_C(1)
#define WM_EXACT_SCALE_COVERAGE_TEMPORAL_ABSTAINED UINT32_C(2)

typedef struct wm_exact_scale_coverage_temporal_join_request {
  uint32_t struct_size, abi_version, proposal_only, join_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t expected_temporal_identity, expected_scale_receipt_identity;
  const wm_coverage_qualified_temporal_replay_certificate* temporal;
  const wm_exact_clock_scale_receipt_certificate* scale_receipt;
} wm_exact_scale_coverage_temporal_join_request;

typedef struct wm_exact_scale_coverage_temporal_join_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, abstained;
  uint32_t join_revision, control_mode, channel_count, time_unit;
  uint32_t coverage_qualified, temporal_feasible, exact_duration_verified;
  uint32_t current_freshness_proven, oscillator_truth_proven, reserved0;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t temporal_identity, temporal_join_id;
  uint64_t scale_receipt_identity, scale_receipt_id, scale_identity, scale_id;
  uint64_t replay_identity, replay_id, calibration_identity, calibration_id;
  uint64_t candidate_id, robust_context_identity, embodiment_id, action_space_id;
  uint64_t live_state_identity, clock_domain_id, previous_sample_time, live_sample_time;
  uint64_t elapsed_ticks, seconds_numerator, ticks_denominator;
  uint64_t elapsed_seconds_numerator, elapsed_seconds_denominator;
  uint64_t audit_dataset_id, audit_split_id, audit_partition_id, sensor_id;
  uint64_t assumption_declaration_id, family_delta_numerator, family_delta_denominator;
  uint64_t threshold_numerator, threshold_denominator, limiting_axis_id;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double proposed_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double previous_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double maximum_slew_rates[WM_MAX_ROBUST_ACTION_CHANNELS];
  double feasible_lower[WM_MAX_ROBUST_ACTION_CHANNELS];
  double feasible_upper[WM_MAX_ROBUST_ACTION_CHANNELS];
  double weakest_lower_bound, evidence_margin;
} wm_exact_scale_coverage_temporal_join_certificate;

typedef struct wm_exact_scale_coverage_temporal_join_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, abstained, proposal_only;
  uint32_t control_mode, channel_count, exact_duration_verified;
  uint32_t current_freshness_proven, oscillator_truth_proven, iid_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t join_id, candidate_id, embodiment_id, action_space_id;
  uint64_t live_state_identity, clock_domain_id, live_sample_time;
  uint64_t elapsed_seconds_numerator, elapsed_seconds_denominator;
} wm_exact_scale_coverage_temporal_join_summary;

WM_KIN_API uint32_t wm_join_exact_scale_coverage_temporal(
    const wm_exact_scale_coverage_temporal_join_request*,
    wm_exact_scale_coverage_temporal_join_certificate*,
    wm_exact_scale_coverage_temporal_join_summary*);

#ifdef __cplusplus
}
#endif
#endif
