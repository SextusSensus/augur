#ifndef WORLDMODEL_LIVE_DYNAMICS_ACTUATOR_FEASIBILITY_H
#define WORLDMODEL_LIVE_DYNAMICS_ACTUATOR_FEASIBILITY_H

#include "worldmodel_live_inverse_dynamics_effort.h"
#include "worldmodel_live_robust_actuator_envelope_feasibility.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_DYNAMICS_ACTUATOR_FEASIBILITY_ABI_VERSION UINT32_C(210)
#define WM_LIVE_DYNAMICS_ACTUATOR_TIME_UNIT_SECOND UINT32_C(3)
#define WM_LIVE_DYNAMICS_ACTUATOR_EVALUATED UINT32_C(1)
#define WM_LIVE_DYNAMICS_ACTUATOR_ABSTAINED UINT32_C(2)
#define WM_LIVE_DYNAMICS_ACTUATOR_ABSTAIN_MODEL_MISSING UINT32_C(1)

typedef struct wm_live_dynamics_actuator_result {
  uint32_t struct_size, abi_version, result_index, body_index;
  uint32_t joint_type, dimension_kind, effort_unit, velocity_unit;
  uint32_t declared_feasible, continuous_feasible, peak_feasible, speed_feasible;
  uint32_t envelope_feasible, quadrant_feasible, peak_duration_feasible;
  uint32_t limiting_constraint;
  uint64_t actuator_id, body_id, joint_id;
  double required_joint_effort, joint_velocity, motor_effort, motor_speed;
  double continuous_ratio, peak_ratio, speed_ratio, envelope_ratio;
  double next_peak_exposure_s, peak_duration_ratio, envelope_limit;
} wm_live_dynamics_actuator_result;

typedef struct wm_live_dynamics_actuator_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t time_unit, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_effort_identity, expected_registry_identity;
  double timestamp_s;
  const wm_live_inverse_dynamics_effort_certificate *effort;
  const wm_live_actuator_model_registry *registry;
} wm_live_dynamics_actuator_request;

typedef struct wm_live_dynamics_actuator_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, abstained, abstention_reason, revision;
  uint32_t demand_count, evaluated_count, declared_actuator_feasible;
  uint32_t torque_count, force_count, lineage_valid, registry_valid;
  uint32_t inverse_dynamics_proven, required_effort_used, exact_state_evaluated;
  uint32_t exposure_updated_once, proposal_only, model_truth_proven;
  uint32_t parameter_identification_proven, uncertainty_robustness_proven;
  uint32_t calibration_correctness_proven, continuous_feedback_proven;
  uint32_t collision_free, runtime_active, controller_authorized;
  uint32_t policy_authorized, hardware_approved, safety_authorized;
  uint32_t deployment_authorized, execution_authorized, limiting_constraint;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t effort_identity, effort_id, assembly_id, model_id;
  uint64_t registry_identity, registry_id, embodiment_id, action_space_id;
  uint64_t limiting_actuator_id, limiting_joint_id;
  double timestamp_s, maximum_constraint_ratio;
  wm_live_dynamics_actuator_result results[WM_MAX_DYNAMICS_BODIES];
  wm_actuator_exposure_state next_exposures[WM_MAX_DYNAMICS_BODIES];
} wm_live_dynamics_actuator_certificate;

typedef struct wm_live_dynamics_actuator_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, abstained, abstention_reason, proposal_only;
  uint32_t demand_count, evaluated_count, declared_actuator_feasible;
  uint32_t torque_count, force_count, inverse_dynamics_proven;
  uint32_t required_effort_used, exact_state_evaluated, collision_free;
  uint32_t runtime_active, hardware_approved, safety_authorized;
  uint32_t execution_authorized, limiting_constraint;
  uint64_t evaluation_id, effort_id, registry_id;
  uint64_t limiting_actuator_id, limiting_joint_id;
  double maximum_constraint_ratio;
} wm_live_dynamics_actuator_summary;

WM_KIN_API uint32_t wm_evaluate_live_dynamics_actuator_feasibility(
    const wm_live_dynamics_actuator_request *,
    wm_live_dynamics_actuator_certificate *,
    wm_live_dynamics_actuator_summary *);

#ifdef __cplusplus
}
#endif
#endif
