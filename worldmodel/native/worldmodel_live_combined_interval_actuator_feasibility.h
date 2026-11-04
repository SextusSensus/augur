#ifndef WORLDMODEL_LIVE_COMBINED_INTERVAL_ACTUATOR_FEASIBILITY_H
#define WORLDMODEL_LIVE_COMBINED_INTERVAL_ACTUATOR_FEASIBILITY_H

#include "worldmodel_live_state_parameter_interval_inverse_dynamics.h"
#include "worldmodel_live_robust_actuator_envelope_feasibility.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_COMBINED_INTERVAL_ACTUATOR_ABI_VERSION UINT32_C(215)
#define WM_LIVE_COMBINED_INTERVAL_ACTUATOR_TIME_UNIT_SECOND UINT32_C(3)
#define WM_LIVE_COMBINED_INTERVAL_ACTUATOR_EVALUATED UINT32_C(1)
#define WM_LIVE_COMBINED_INTERVAL_ACTUATOR_ABSTAINED UINT32_C(2)
#define WM_LIVE_COMBINED_INTERVAL_ACTUATOR_ABSTAIN_MODEL_MISSING UINT32_C(1)

typedef struct wm_live_combined_interval_actuator_result {
  uint32_t struct_size, abi_version, result_index, body_index;
  uint32_t joint_type, dimension_kind, effort_unit, velocity_unit;
  uint32_t effort_candidate_count, velocity_candidate_count, candidate_count;
  uint32_t robust_feasible, continuous_feasible, peak_feasible, speed_feasible;
  uint32_t envelope_feasible, quadrant_feasible, peak_duration_feasible;
  uint32_t limiting_constraint, reserved0;
  uint64_t actuator_id, body_id, joint_id;
  double nominal_effort, effort_lower, effort_upper;
  double nominal_velocity, velocity_lower, velocity_upper;
  double maximum_absolute_motor_effort, maximum_absolute_motor_speed;
  double maximum_continuous_ratio, maximum_peak_ratio, maximum_speed_ratio;
  double maximum_envelope_ratio, next_peak_exposure_s, peak_duration_ratio;
  double limiting_joint_effort, limiting_joint_velocity;
  double limiting_motor_effort, limiting_motor_speed;
  double envelope_witness_joint_effort, envelope_witness_joint_velocity;
  double quadrant_witness_joint_effort, quadrant_witness_joint_velocity;
} wm_live_combined_interval_actuator_result;

typedef struct wm_live_combined_interval_actuator_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t time_unit, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_combined_dynamics_identity, expected_state_intervals_identity;
  uint64_t expected_parameter_interval_identity, expected_assembly_identity;
  uint64_t expected_effort_identity, expected_uncertainty_identity;
  uint64_t expected_registry_identity;
  double timestamp_s;
  const wm_live_state_parameter_interval_dynamics_certificate *combined_dynamics;
  const wm_live_inverse_dynamics_state_intervals_certificate *state_intervals;
  const wm_live_interval_inverse_dynamics_certificate *parameter_interval;
  const wm_live_inverse_dynamics_input_certificate *assembly;
  const wm_live_inverse_dynamics_effort_certificate *effort;
  const wm_live_dynamics_uncertainty_manifest *uncertainty;
  const wm_live_actuator_model_registry *registry;
} wm_live_combined_interval_actuator_request;

typedef struct wm_live_combined_interval_actuator_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, abstained, abstention_reason, revision;
  uint32_t demand_count, evaluated_count, robust_actuator_feasible;
  uint32_t torque_count, force_count, lineage_valid, registry_valid;
  uint32_t combined_dynamics_reproduced, state_velocity_intervals_valid;
  uint32_t finite_candidate_extrema_complete, outward_rounding_applied;
  uint32_t cartesian_superset_used, effort_velocity_correlation_preserved;
  uint32_t nominal_containment_verified, exposure_updated_once, proposal_only;
  uint32_t real_state_parameter_containment_proven, reachable_set_tightness_proven;
  uint32_t statistical_coverage_proven, calibration_valid;
  uint32_t continuous_feedback_proven, collision_free, runtime_active;
  uint32_t controller_authorized, policy_authorized, hardware_approved;
  uint32_t safety_authorized, deployment_authorized, execution_authorized;
  uint32_t limiting_constraint, reserved0;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t combined_dynamics_identity, combined_dynamics_id;
  uint64_t state_intervals_identity, state_intervals_id;
  uint64_t parameter_interval_identity, parameter_interval_id;
  uint64_t assembly_identity, assembly_id, effort_identity, effort_id;
  uint64_t uncertainty_identity, uncertainty_id;
  uint64_t registry_identity, registry_id, model_id, embodiment_id, action_space_id;
  uint64_t limiting_actuator_id, limiting_joint_id;
  double timestamp_s, maximum_constraint_ratio;
  wm_live_combined_interval_actuator_result results[WM_MAX_DYNAMICS_BODIES];
  wm_actuator_exposure_state next_exposures[WM_MAX_DYNAMICS_BODIES];
} wm_live_combined_interval_actuator_certificate;

typedef struct wm_live_combined_interval_actuator_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, abstained, abstention_reason, proposal_only;
  uint32_t demand_count, evaluated_count, robust_actuator_feasible;
  uint32_t torque_count, force_count, finite_candidate_extrema_complete;
  uint32_t outward_rounding_applied, cartesian_superset_used;
  uint32_t effort_velocity_correlation_preserved, execution_authorized;
  uint32_t limiting_constraint, reserved0;
  uint64_t evaluation_id, combined_dynamics_id, state_intervals_id;
  uint64_t registry_id, limiting_actuator_id, limiting_joint_id;
  double maximum_constraint_ratio;
} wm_live_combined_interval_actuator_summary;

WM_KIN_API uint32_t wm_evaluate_live_combined_interval_actuator_feasibility(
    const wm_live_combined_interval_actuator_request *,
    wm_live_combined_interval_actuator_certificate *,
    wm_live_combined_interval_actuator_summary *);

#ifdef __cplusplus
}
#endif
#endif
