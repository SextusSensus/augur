#ifndef WORLDMODEL_COVERAGE_QUALIFIED_TEMPORAL_REPLAY_H
#define WORLDMODEL_COVERAGE_QUALIFIED_TEMPORAL_REPLAY_H

#include "worldmodel_coverage_qualified_calibrated_proposal.h"
#include "worldmodel_timestamp_derived_temporal_replay.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_COVERAGE_QUALIFIED_TEMPORAL_REPLAY_ABI_VERSION UINT32_C(124)
#define WM_COVERAGE_TEMPORAL_REPLAY_VALID UINT32_C(1)
#define WM_COVERAGE_TEMPORAL_REPLAY_ABSTAINED UINT32_C(2)

typedef struct wm_coverage_qualified_temporal_replay_request {
  uint32_t struct_size, abi_version, proposal_only, join_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t expected_qualified_proposal_identity, expected_temporal_replay_identity;
  const wm_coverage_qualified_calibrated_proposal_certificate* qualified_proposal;
  const wm_timestamp_derived_temporal_replay_certificate* temporal_replay;
} wm_coverage_qualified_temporal_replay_request;

typedef struct wm_coverage_qualified_temporal_replay_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, abstained;
  uint32_t join_revision, control_mode, channel_count, time_unit;
  uint32_t coverage_qualified, temporal_feasible, lineage_match, current_freshness_proven;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t qualified_proposal_identity, qualification_id;
  uint64_t temporal_replay_identity, replay_id;
  uint64_t calibration_identity, calibration_id, candidate_id, robust_context_identity;
  uint64_t embodiment_id, action_space_id, live_state_identity;
  uint64_t clock_domain_id, previous_sample_time, live_sample_time, elapsed_ticks;
  uint64_t audit_dataset_id, audit_split_id, audit_partition_id, sensor_id;
  uint64_t assumption_declaration_id;
  uint64_t family_delta_numerator, family_delta_denominator;
  uint64_t threshold_numerator, threshold_denominator, limiting_axis_id;
  double seconds_per_tick, duration_seconds;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double proposed_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double previous_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double maximum_slew_rates[WM_MAX_ROBUST_ACTION_CHANNELS];
  double feasible_lower[WM_MAX_ROBUST_ACTION_CHANNELS];
  double feasible_upper[WM_MAX_ROBUST_ACTION_CHANNELS];
  double weakest_lower_bound, evidence_margin;
} wm_coverage_qualified_temporal_replay_certificate;

typedef struct wm_coverage_qualified_temporal_replay_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, abstained, proposal_only;
  uint32_t control_mode, channel_count, coverage_qualified, temporal_feasible;
  uint32_t current_freshness_proven, iid_proven, controller_authorized, runtime_active;
  uint32_t hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t join_id, candidate_id, embodiment_id, action_space_id;
  uint64_t live_state_identity, clock_domain_id, live_sample_time;
} wm_coverage_qualified_temporal_replay_summary;

WM_KIN_API uint32_t wm_join_coverage_qualified_temporal_replay(
    const wm_coverage_qualified_temporal_replay_request*,
    wm_coverage_qualified_temporal_replay_certificate*,
    wm_coverage_qualified_temporal_replay_summary*);

#ifdef __cplusplus
}
#endif
#endif

