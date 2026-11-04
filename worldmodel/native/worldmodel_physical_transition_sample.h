#ifndef WORLDMODEL_PHYSICAL_TRANSITION_SAMPLE_H
#define WORLDMODEL_PHYSICAL_TRANSITION_SAMPLE_H

#include "worldmodel_physical_state_snapshot_binding.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_PHYSICAL_TRANSITION_SAMPLE_ABI_VERSION UINT32_C(128)
#define WM_PHYSICAL_TRANSITION_VALID UINT32_C(1)
#define WM_PHYSICAL_TRANSITION_UNAVAILABLE UINT32_C(2)

#define WM_TRANSITION_ACTION_COMMANDED UINT32_C(1)
#define WM_TRANSITION_ACTION_MEASURED UINT32_C(2)
#define WM_TRANSITION_ACTION_SIMULATED UINT32_C(3)
#define WM_TRANSITION_ACTION_VIRTUAL UINT32_C(4)

typedef struct wm_observed_transition_action {
  uint32_t struct_size, abi_version, proposal_only, action_revision;
  uint32_t source_kind, channel_count, reserved0, reserved1;
  uint64_t action_evidence_hash, action_id, action_provenance_hash;
  uint64_t candidate_id, embodiment_id, action_space_id, clock_domain_id;
  uint64_t interval_start_tick, interval_end_tick;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_observed_transition_action;

typedef struct wm_exact_transition_timing {
  uint32_t struct_size, abi_version, proposal_only, timing_revision;
  uint32_t reserved0, reserved1;
  uint64_t timing_evidence_hash, timing_id, timing_provenance_hash;
  uint64_t clock_domain_id, before_tick, after_tick;
  uint64_t seconds_numerator, ticks_denominator;
  uint64_t elapsed_seconds_numerator, elapsed_seconds_denominator;
} wm_exact_transition_timing;

typedef struct wm_physical_transition_channel {
  uint64_t entity_id;
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint32_t reserved0, reserved1;
  double before_nominal, before_lower, before_upper;
  double after_nominal, after_lower, after_upper;
  double delta_nominal, delta_lower, delta_upper;
} wm_physical_transition_channel;

typedef struct wm_physical_transition_sample_request {
  uint32_t struct_size, abi_version, proposal_only, sample_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t sample_evidence_hash, sample_id, sample_provenance_hash;
  uint64_t expected_before_identity, expected_after_identity;
  uint64_t expected_action_identity, expected_timing_identity;
  const wm_physical_state_snapshot_binding_certificate* before;
  const wm_physical_state_snapshot_binding_certificate* after;
  const wm_observed_transition_action* action;
  const wm_exact_transition_timing* timing;
} wm_physical_transition_sample_request;

typedef struct wm_physical_transition_sample_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, unavailable;
  uint32_t sample_revision, action_source_kind, state_channel_count, action_channel_count;
  uint32_t schema_match, timing_match, action_match, interval_math_verified;
  uint32_t action_authenticity_proven, causal_attribution_proven;
  uint32_t dynamics_model_validated, representative_sample_proven, reserved0;
  uint64_t sample_evidence_hash, sample_id, sample_provenance_hash;
  uint64_t before_identity, before_binding_id, after_identity, after_binding_id;
  uint64_t action_identity, action_id, timing_identity, timing_id;
  uint64_t before_live_state_identity, after_live_state_identity;
  uint64_t candidate_id, embodiment_id, action_space_id, clock_domain_id;
  uint64_t before_tick, after_tick, elapsed_ticks;
  uint64_t seconds_numerator, ticks_denominator;
  uint64_t elapsed_seconds_numerator, elapsed_seconds_denominator;
  wm_physical_transition_channel state_channels[WM_MAX_PHYSICAL_STATE_CHANNELS];
  uint64_t action_axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t action_axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double action_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double action_lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double action_upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_physical_transition_sample_certificate;

typedef struct wm_physical_transition_sample_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, unavailable, proposal_only;
  uint32_t action_source_kind, state_channel_count, action_channel_count;
  uint32_t action_authenticity_proven, causal_attribution_proven;
  uint32_t dynamics_model_validated, representative_sample_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t sample_id, candidate_id, embodiment_id, action_space_id;
  uint64_t clock_domain_id, before_tick, after_tick;
  uint64_t elapsed_seconds_numerator, elapsed_seconds_denominator;
} wm_physical_transition_sample_summary;

WM_KIN_API uint32_t wm_build_physical_transition_sample(
    const wm_physical_transition_sample_request*,
    wm_physical_transition_sample_certificate*,
    wm_physical_transition_sample_summary*);

#ifdef __cplusplus
}
#endif
#endif
