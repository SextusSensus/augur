#ifndef WORLDMODEL_LIVE_ROBUST_INTERVAL_ACTUATOR_FEASIBILITY_H
#define WORLDMODEL_LIVE_ROBUST_INTERVAL_ACTUATOR_FEASIBILITY_H

#include "worldmodel_live_interval_inverse_dynamics.h"
#include "worldmodel_live_robust_actuator_envelope_feasibility.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_ROBUST_INTERVAL_ACTUATOR_ABI_VERSION UINT32_C(212)
#define WM_LIVE_ROBUST_INTERVAL_ACTUATOR_TIME_UNIT_SECOND UINT32_C(3)
#define WM_LIVE_ROBUST_INTERVAL_ACTUATOR_EVALUATED UINT32_C(1)
#define WM_LIVE_ROBUST_INTERVAL_ACTUATOR_ABSTAINED UINT32_C(2)
#define WM_LIVE_ROBUST_INTERVAL_ACTUATOR_ABSTAIN_MODEL_MISSING UINT32_C(1)

typedef struct wm_live_robust_interval_actuator_result {
  uint32_t struct_size, abi_version, result_index, body_index;
  uint32_t joint_type, dimension_kind, effort_unit, velocity_unit;
  uint32_t candidate_count, robust_feasible, continuous_feasible, peak_feasible;
  uint32_t speed_feasible, envelope_feasible, quadrant_feasible;
  uint32_t peak_duration_feasible, limiting_constraint;
  uint64_t actuator_id, body_id, joint_id;
  double nominal_effort, effort_lower, effort_upper, joint_velocity, motor_speed;
  double maximum_absolute_motor_effort, maximum_continuous_ratio;
  double maximum_peak_ratio, speed_ratio, maximum_envelope_ratio;
  double next_peak_exposure_s, peak_duration_ratio;
  double limiting_joint_effort, limiting_motor_effort;
  double envelope_witness_joint_effort, quadrant_witness_joint_effort;
} wm_live_robust_interval_actuator_result;

typedef struct wm_live_robust_interval_actuator_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t time_unit, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_interval_effort_identity, expected_nominal_effort_identity;
  uint64_t expected_registry_identity;
  double timestamp_s;
  const wm_live_interval_inverse_dynamics_certificate *interval_effort;
  const wm_live_inverse_dynamics_effort_certificate *nominal_effort;
  const wm_live_actuator_model_registry *registry;
} wm_live_robust_interval_actuator_request;

typedef struct wm_live_robust_interval_actuator_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, abstained, abstention_reason, revision;
  uint32_t demand_count, evaluated_count, robust_actuator_feasible;
  uint32_t torque_count, force_count, lineage_valid, registry_valid;
  uint32_t exact_endpoint_zero_extrema, interval_effort_coverage_used;
  uint32_t inverse_dynamics_proven, nominal_containment_verified;
  uint32_t exposure_updated_once, proposal_only, real_parameter_containment_proven;
  uint32_t physical_parameter_set_proven, statistical_coverage_proven;
  uint32_t calibration_correctness_proven, continuous_feedback_proven;
  uint32_t collision_free, runtime_active, controller_authorized;
  uint32_t policy_authorized, hardware_approved, safety_authorized;
  uint32_t deployment_authorized, execution_authorized, limiting_constraint;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t interval_effort_identity, interval_effort_id;
  uint64_t nominal_effort_identity, nominal_effort_id;
  uint64_t registry_identity, registry_id, model_id, uncertainty_id;
  uint64_t embodiment_id, action_space_id, limiting_actuator_id, limiting_joint_id;
  double timestamp_s, maximum_constraint_ratio;
  wm_live_robust_interval_actuator_result results[WM_MAX_DYNAMICS_BODIES];
  wm_actuator_exposure_state next_exposures[WM_MAX_DYNAMICS_BODIES];
} wm_live_robust_interval_actuator_certificate;

typedef struct wm_live_robust_interval_actuator_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, abstained, abstention_reason, proposal_only;
  uint32_t demand_count, evaluated_count, robust_actuator_feasible;
  uint32_t torque_count, force_count, exact_endpoint_zero_extrema;
  uint32_t interval_effort_coverage_used, inverse_dynamics_proven;
  uint32_t hardware_approved, safety_authorized, execution_authorized;
  uint32_t limiting_constraint;
  uint64_t evaluation_id, interval_effort_id, nominal_effort_id, registry_id;
  uint64_t limiting_actuator_id, limiting_joint_id;
  double maximum_constraint_ratio;
} wm_live_robust_interval_actuator_summary;

WM_KIN_API uint32_t wm_evaluate_live_robust_interval_actuator_feasibility(
    const wm_live_robust_interval_actuator_request *,
    wm_live_robust_interval_actuator_certificate *,
    wm_live_robust_interval_actuator_summary *);

#ifdef __cplusplus
}
#endif
#endif
