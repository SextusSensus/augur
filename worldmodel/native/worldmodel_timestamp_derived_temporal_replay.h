#ifndef WORLDMODEL_TIMESTAMP_DERIVED_TEMPORAL_REPLAY_H
#define WORLDMODEL_TIMESTAMP_DERIVED_TEMPORAL_REPLAY_H

#include "worldmodel_robust_calibrated_axis_transform.h"
#include "worldmodel_robust_live_state_revalidation.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_TIMESTAMP_DERIVED_TEMPORAL_REPLAY_ABI_VERSION UINT32_C(110)
#define WM_TIMESTAMP_REPLAY_FEASIBLE UINT32_C(1)
#define WM_TIMESTAMP_REPLAY_ABSTAINED UINT32_C(2)
#define WM_TIMESTAMP_REPLAY_TIME_UNIT_SECOND UINT32_C(1)

typedef struct wm_timestamped_previous_command_state {
  uint32_t struct_size, abi_version, proposal_only, state_revision;
  uint32_t channel_count, time_unit, reserved0, reserved1;
  uint64_t state_evidence_hash, state_id, state_provenance_hash;
  uint64_t clock_domain_id, sample_time, embodiment_id, action_space_id;
  double seconds_per_tick;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_timestamped_previous_command_state;

typedef struct wm_timestamp_derived_temporal_replay_request {
  uint32_t struct_size, abi_version, proposal_only, replay_revision;
  uint32_t channel_count, reserved0, reserved1, reserved2;
  uint64_t replay_evidence_hash, replay_id, replay_provenance_hash;
  uint64_t expected_previous_identity, expected_calibration_identity;
  uint64_t expected_mapping_identity, expected_revalidation_identity;
  double maximum_slew_rates[WM_MAX_ROBUST_ACTION_CHANNELS];
  const wm_timestamped_previous_command_state* previous;
  const wm_robust_calibrated_axis_transform_certificate* calibration;
  const wm_robust_embodiment_axis_mapping_certificate* mapping;
  const wm_robust_live_state_revalidation_certificate* revalidation;
} wm_timestamp_derived_temporal_replay_request;

typedef struct wm_timestamp_derived_temporal_replay_certificate {
  uint32_t struct_size, abi_version, accepted, status, feasible, abstained;
  uint32_t replay_revision, control_mode, channel_count, time_unit;
  uint32_t mapping_verified, clock_verified, time_monotonic, reserved0;
  uint64_t replay_evidence_hash, replay_id, replay_provenance_hash;
  uint64_t previous_identity, previous_state_id, calibration_identity, calibration_id;
  uint64_t mapping_identity, mapping_id, revalidation_identity, revalidation_id;
  uint64_t candidate_id, context_identity, source_embodiment_id, source_action_space_id;
  uint64_t target_embodiment_id, target_action_space_id, live_state_identity;
  uint64_t clock_domain_id, previous_sample_time, live_sample_time, elapsed_ticks;
  double seconds_per_tick, duration_seconds;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double proposed_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double previous_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double maximum_slew_rates[WM_MAX_ROBUST_ACTION_CHANNELS];
  double reachable_lower[WM_MAX_ROBUST_ACTION_CHANNELS];
  double reachable_upper[WM_MAX_ROBUST_ACTION_CHANNELS];
  double feasible_lower[WM_MAX_ROBUST_ACTION_CHANNELS];
  double feasible_upper[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_timestamp_derived_temporal_replay_certificate;

typedef struct wm_timestamp_derived_temporal_replay_summary {
  uint32_t struct_size, abi_version, status, accepted, feasible, abstained, proposal_only;
  uint32_t control_mode, channel_count, limiter_authorized, controller_authorized;
  uint32_t runtime_active, hardware_approved, execution_authorized, policy_authorized;
  uint32_t safety_authorized;
  uint64_t replay_id, candidate_id, live_state_identity, clock_domain_id;
} wm_timestamp_derived_temporal_replay_summary;

WM_KIN_API uint32_t wm_replay_timestamp_derived_temporal_slew(
    const wm_timestamp_derived_temporal_replay_request*,
    wm_timestamp_derived_temporal_replay_certificate*,
    wm_timestamp_derived_temporal_replay_summary*);

#ifdef __cplusplus
}
#endif
#endif
