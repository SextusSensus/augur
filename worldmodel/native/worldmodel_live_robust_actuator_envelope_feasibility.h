#ifndef WORLDMODEL_LIVE_ROBUST_ACTUATOR_ENVELOPE_FEASIBILITY_H
#define WORLDMODEL_LIVE_ROBUST_ACTUATOR_ENVELOPE_FEASIBILITY_H

#include "worldmodel_live_joint_effort_demand_binding.h"
#include "worldmodel_actuator_feasibility.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_ROBUST_ACTUATOR_ENVELOPE_ABI_VERSION UINT32_C(206)
#define WM_LIVE_ROBUST_ACTUATOR_TIME_UNIT_SECOND UINT32_C(3)

#define WM_LIVE_ROBUST_ACTUATOR_EVALUATED UINT32_C(1)
#define WM_LIVE_ROBUST_ACTUATOR_ABSTAINED UINT32_C(2)
#define WM_LIVE_ROBUST_ACTUATOR_ABSTAIN_UNSUPPORTED_TARGET UINT32_C(1)
#define WM_LIVE_ROBUST_ACTUATOR_ABSTAIN_MODEL_MISSING UINT32_C(2)
#define WM_LIVE_ROBUST_ACTUATOR_ABSTAIN_EXPOSURE_MISSING UINT32_C(3)

typedef struct wm_live_dimensioned_actuator_model {
  uint32_t struct_size, abi_version, dimension_kind, reserved0;
  wm_actuator_model model;
} wm_live_dimensioned_actuator_model;

typedef struct wm_live_actuator_model_registry {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t model_count, prior_exposure_count, reserved0, reserved1;
  uint64_t evidence_hash, registry_id, provenance_hash, sealing_identity;
  wm_live_dimensioned_actuator_model models[WM_ADAPTER_MAX_CHANNELS];
  wm_actuator_exposure_state prior_exposures[WM_ADAPTER_MAX_CHANNELS];
} wm_live_actuator_model_registry;

typedef struct wm_live_robust_actuator_result {
  uint32_t struct_size, abi_version, demand_index, dimension_kind;
  uint32_t robust_feasible, continuous_feasible, peak_feasible, speed_feasible;
  uint32_t envelope_feasible, quadrant_feasible, peak_duration_feasible;
  uint32_t limiting_constraint;
  uint64_t actuator_id, joint_id, source_coordinate_id, target_channel_id;
  double canonical_effort, velocity_lower, velocity_upper;
  double maximum_motor_effort, maximum_absolute_motor_speed;
  double maximum_continuous_ratio, maximum_peak_ratio, maximum_speed_ratio;
  double maximum_envelope_ratio, next_peak_exposure_s, peak_duration_ratio;
  double limiting_velocity, envelope_witness_velocity, quadrant_witness_velocity;
} wm_live_robust_actuator_result;

typedef struct wm_live_robust_actuator_envelope_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t time_unit, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_demand_binding_identity, expected_registry_identity;
  double timestamp_s;
  const wm_live_joint_effort_demand_binding_certificate *demand_binding;
  const wm_live_actuator_model_registry *registry;
} wm_live_robust_actuator_envelope_request;

typedef struct wm_live_robust_actuator_envelope_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, abstained, abstention_reason, revision;
  uint32_t target_class, demand_count, evaluated_count, robust_feasible;
  uint32_t torque_count, force_count, lineage_valid, registry_valid;
  uint32_t exact_interval_extrema, exposure_updated_once, proposal_only;
  uint32_t model_truth_proven, inverse_dynamics_proven;
  uint32_t calibration_correctness_proven, collision_free, runtime_active;
  uint32_t controller_authorized, policy_authorized, hardware_approved;
  uint32_t safety_authorized, deployment_authorized, execution_authorized;
  uint32_t limiting_constraint, reserved0;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t demand_binding_identity, demand_binding_id;
  uint64_t registry_identity, registry_id;
  uint64_t embodiment_id, action_space_id, limiting_actuator_id, limiting_joint_id;
  double timestamp_s, maximum_constraint_ratio;
  wm_live_robust_actuator_result results[WM_ADAPTER_MAX_CHANNELS];
  wm_actuator_exposure_state next_exposures[WM_ADAPTER_MAX_CHANNELS];
} wm_live_robust_actuator_envelope_certificate;

typedef struct wm_live_robust_actuator_envelope_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, abstained, abstention_reason, proposal_only;
  uint32_t demand_count, evaluated_count, robust_feasible;
  uint32_t torque_count, force_count, exact_interval_extrema;
  uint32_t model_truth_proven, inverse_dynamics_proven, collision_free;
  uint32_t runtime_active, controller_authorized, hardware_approved;
  uint32_t safety_authorized, execution_authorized, limiting_constraint;
  uint64_t evaluation_id, demand_binding_id, registry_id;
  uint64_t limiting_actuator_id, limiting_joint_id;
  double maximum_constraint_ratio;
} wm_live_robust_actuator_envelope_summary;

WM_KIN_API uint32_t wm_evaluate_live_robust_actuator_envelope(
    const wm_live_robust_actuator_envelope_request *,
    wm_live_robust_actuator_envelope_certificate *,
    wm_live_robust_actuator_envelope_summary *);

#ifdef __cplusplus
}
#endif
#endif
