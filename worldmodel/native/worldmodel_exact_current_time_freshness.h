#ifndef WORLDMODEL_EXACT_CURRENT_TIME_FRESHNESS_H
#define WORLDMODEL_EXACT_CURRENT_TIME_FRESHNESS_H

#include "worldmodel_exact_scale_coverage_temporal_join.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_EXACT_CURRENT_TIME_FRESHNESS_ABI_VERSION UINT32_C(126)
#define WM_EXACT_FRESHNESS_CURRENT UINT32_C(1)
#define WM_EXACT_FRESHNESS_EXPIRED UINT32_C(2)
#define WM_EXACT_FRESHNESS_ABSTAINED UINT32_C(3)

typedef struct wm_current_clock_observation {
  uint32_t struct_size, abi_version, proposal_only, observation_revision;
  uint32_t reserved0, reserved1;
  uint64_t observation_evidence_hash, observation_id, observation_provenance_hash;
  uint64_t clock_domain_id, current_tick;
} wm_current_clock_observation;

typedef struct wm_exact_maximum_age_policy {
  uint32_t struct_size, abi_version, proposal_only, policy_revision;
  uint32_t reserved0, reserved1;
  uint64_t policy_evidence_hash, policy_id, policy_provenance_hash;
  uint64_t maximum_age_numerator, maximum_age_denominator;
} wm_exact_maximum_age_policy;

typedef struct wm_exact_current_time_freshness_request {
  uint32_t struct_size, abi_version, proposal_only, freshness_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t freshness_evidence_hash, freshness_id, freshness_provenance_hash;
  uint64_t expected_proposal_identity, expected_observation_identity, expected_policy_identity;
  const wm_exact_scale_coverage_temporal_join_certificate* proposal;
  const wm_current_clock_observation* observation;
  const wm_exact_maximum_age_policy* policy;
} wm_exact_current_time_freshness_request;

typedef struct wm_exact_current_time_freshness_certificate {
  uint32_t struct_size, abi_version, accepted, status, current, expired, abstained;
  uint32_t freshness_revision, control_mode, channel_count, time_unit;
  uint32_t clock_match, exact_age_verified, threshold_match, observation_authenticity_proven;
  uint32_t oscillator_truth_proven, iid_proven, reserved0;
  uint64_t freshness_evidence_hash, freshness_id, freshness_provenance_hash;
  uint64_t proposal_identity, proposal_join_id, observation_identity, observation_id;
  uint64_t policy_identity, policy_id, candidate_id, robust_context_identity;
  uint64_t embodiment_id, action_space_id, live_state_identity, clock_domain_id;
  uint64_t live_sample_time, current_tick, age_ticks;
  uint64_t seconds_numerator, ticks_denominator;
  uint64_t age_seconds_numerator, age_seconds_denominator;
  uint64_t maximum_age_numerator, maximum_age_denominator;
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
} wm_exact_current_time_freshness_certificate;

typedef struct wm_exact_current_time_freshness_summary {
  uint32_t struct_size, abi_version, status, accepted, current, expired, abstained;
  uint32_t proposal_only, control_mode, channel_count, exact_age_verified;
  uint32_t observation_authenticity_proven, oscillator_truth_proven, iid_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t freshness_id, candidate_id, embodiment_id, action_space_id;
  uint64_t live_state_identity, clock_domain_id, live_sample_time, current_tick;
  uint64_t age_seconds_numerator, age_seconds_denominator;
} wm_exact_current_time_freshness_summary;

WM_KIN_API uint32_t wm_evaluate_exact_current_time_freshness(
    const wm_exact_current_time_freshness_request*,
    wm_exact_current_time_freshness_certificate*,
    wm_exact_current_time_freshness_summary*);

#ifdef __cplusplus
}
#endif
#endif
