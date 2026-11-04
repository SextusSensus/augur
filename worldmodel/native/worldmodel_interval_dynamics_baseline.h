#ifndef WORLDMODEL_INTERVAL_DYNAMICS_BASELINE_H
#define WORLDMODEL_INTERVAL_DYNAMICS_BASELINE_H

#include "worldmodel_physical_transition_sample.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_INTERVAL_DYNAMICS_BASELINE_ABI_VERSION UINT32_C(129)
#define WM_INTERVAL_DYNAMICS_PREDICTED UINT32_C(1)
#define WM_DYNAMICS_CHANNEL_CONTINUOUS UINT32_C(1)
#define WM_DYNAMICS_CHANNEL_DISCRETE UINT32_C(2)

#define WM_RATE_UNIT_NONE UINT32_C(0)
#define WM_RATE_UNIT_RADIAN_PER_SECOND UINT32_C(1)
#define WM_RATE_UNIT_METER_PER_SECOND UINT32_C(2)
#define WM_RATE_UNIT_RADIAN_PER_SECOND_SQUARED UINT32_C(3)
#define WM_RATE_UNIT_METER_PER_SECOND_SQUARED UINT32_C(4)
#define WM_RATE_UNIT_PER_SECOND UINT32_C(5)
#define WM_RATE_UNIT_NEWTON_PER_SECOND UINT32_C(6)

typedef struct wm_exact_prediction_horizon {
  uint32_t struct_size, abi_version, proposal_only, horizon_revision;
  uint32_t reserved0, reserved1;
  uint64_t horizon_evidence_hash, horizon_id, horizon_provenance_hash;
  uint64_t seconds_numerator, seconds_denominator;
} wm_exact_prediction_horizon;

typedef struct wm_interval_dynamics_channel {
  uint64_t entity_id;
  uint32_t entity_kind, quantity_kind, component_index, state_unit;
  uint32_t dynamics_kind, rate_unit, reserved0, reserved1;
  double anchor_nominal, anchor_lower, anchor_upper;
  double rate_nominal, rate_lower, rate_upper;
  double predicted_nominal, predicted_lower, predicted_upper;
} wm_interval_dynamics_channel;

typedef struct wm_interval_dynamics_baseline_request {
  uint32_t struct_size, abi_version, proposal_only, model_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t model_evidence_hash, model_id, model_provenance_hash;
  uint64_t expected_transition_identity, expected_horizon_identity;
  const wm_physical_transition_sample_certificate* transition;
  const wm_exact_prediction_horizon* horizon;
} wm_interval_dynamics_baseline_request;

typedef struct wm_interval_dynamics_baseline_certificate {
  uint32_t struct_size, abi_version, accepted, status, predicted;
  uint32_t model_revision, state_channel_count, continuous_channel_count;
  uint32_t discrete_channel_count, action_source_kind, action_channel_count;
  uint32_t finite_difference_verified, interval_euler_verified, dimensional_mapping_verified;
  uint32_t stationarity_proven, causal_identification_proven, physical_law_complete;
  uint32_t learned_model_validated, multistep_stability_proven, reserved0;
  uint64_t model_evidence_hash, model_id, model_provenance_hash;
  uint64_t transition_identity, transition_id, horizon_identity, horizon_id;
  uint64_t candidate_id, embodiment_id, action_space_id, clock_domain_id;
  uint64_t elapsed_seconds_numerator, elapsed_seconds_denominator;
  uint64_t horizon_seconds_numerator, horizon_seconds_denominator;
  wm_interval_dynamics_channel channels[WM_MAX_PHYSICAL_STATE_CHANNELS];
  uint64_t action_axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t action_axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double action_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double action_lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double action_upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_interval_dynamics_baseline_certificate;

typedef struct wm_interval_dynamics_baseline_summary {
  uint32_t struct_size, abi_version, status, accepted, predicted, proposal_only;
  uint32_t state_channel_count, continuous_channel_count, discrete_channel_count;
  uint32_t action_source_kind, action_channel_count;
  uint32_t stationarity_proven, causal_identification_proven, physical_law_complete;
  uint32_t learned_model_validated, multistep_stability_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t model_id, candidate_id, embodiment_id, action_space_id, clock_domain_id;
  uint64_t horizon_seconds_numerator, horizon_seconds_denominator;
} wm_interval_dynamics_baseline_summary;

WM_KIN_API uint32_t wm_predict_interval_dynamics_baseline(
    const wm_interval_dynamics_baseline_request*,
    wm_interval_dynamics_baseline_certificate*,
    wm_interval_dynamics_baseline_summary*);

#ifdef __cplusplus
}
#endif
#endif
