#ifndef WORLDMODEL_ROBUST_TEMPORAL_SLEW_ENVELOPE_H
#define WORLDMODEL_ROBUST_TEMPORAL_SLEW_ENVELOPE_H

#include "worldmodel_robust_calibrated_axis_transform.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROBUST_TEMPORAL_SLEW_ENVELOPE_ABI_VERSION UINT32_C(108)
#define WM_ROBUST_SLEW_FEASIBLE UINT32_C(1)
#define WM_ROBUST_SLEW_ABSTAINED UINT32_C(2)
#define WM_ROBUST_SLEW_TIME_UNIT_SECOND UINT32_C(1)

typedef struct wm_robust_temporal_slew_envelope_request {
  uint32_t struct_size, abi_version, proposal_only, envelope_revision;
  uint32_t channel_count, time_unit, reserved0, reserved1;
  uint64_t envelope_evidence_hash, envelope_id, envelope_provenance_hash;
  uint64_t previous_command_state_id, previous_command_identity;
  uint64_t previous_clock_domain_id, current_clock_domain_id;
  uint64_t expected_calibration_identity, expected_candidate_id;
  uint64_t expected_embodiment_id, expected_action_space_id, expected_live_state_identity;
  double duration_seconds;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double previous_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double maximum_slew_rates[WM_MAX_ROBUST_ACTION_CHANNELS];
  const wm_robust_calibrated_axis_transform_certificate* calibration;
} wm_robust_temporal_slew_envelope_request;

typedef struct wm_robust_temporal_slew_envelope_certificate {
  uint32_t struct_size, abi_version, accepted, status, feasible, abstained;
  uint32_t envelope_revision, control_mode, channel_count, time_unit;
  uint32_t reserved0, reserved1;
  uint64_t envelope_evidence_hash, envelope_id, envelope_provenance_hash;
  uint64_t previous_command_state_id, previous_command_identity;
  uint64_t previous_clock_domain_id, current_clock_domain_id;
  uint64_t calibration_identity, calibration_id, candidate_id, context_identity;
  uint64_t embodiment_id, action_space_id, live_state_identity;
  double duration_seconds;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double proposed_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double previous_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double maximum_slew_rates[WM_MAX_ROBUST_ACTION_CHANNELS];
  double reachable_lower[WM_MAX_ROBUST_ACTION_CHANNELS];
  double reachable_upper[WM_MAX_ROBUST_ACTION_CHANNELS];
  double feasible_lower[WM_MAX_ROBUST_ACTION_CHANNELS];
  double feasible_upper[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_robust_temporal_slew_envelope_certificate;

typedef struct wm_robust_temporal_slew_envelope_summary {
  uint32_t struct_size, abi_version, status, accepted, feasible, abstained, proposal_only;
  uint32_t control_mode, channel_count, limiter_authorized, controller_authorized;
  uint32_t runtime_active, hardware_approved, execution_authorized, policy_authorized;
  uint32_t safety_authorized;
  uint64_t envelope_id, candidate_id, embodiment_id, action_space_id, live_state_identity;
} wm_robust_temporal_slew_envelope_summary;

WM_KIN_API uint32_t wm_evaluate_robust_temporal_slew_envelope(
    const wm_robust_temporal_slew_envelope_request*,
    wm_robust_temporal_slew_envelope_certificate*,
    wm_robust_temporal_slew_envelope_summary*);

#ifdef __cplusplus
}
#endif
#endif
