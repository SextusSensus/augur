#ifndef WORLDMODEL_LIVE_INTERVAL_INVERSE_DYNAMICS_H
#define WORLDMODEL_LIVE_INTERVAL_INVERSE_DYNAMICS_H

#include "worldmodel_live_inverse_dynamics_effort.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_INTERVAL_INVERSE_DYNAMICS_ABI_VERSION UINT32_C(211)
#define WM_LIVE_INTERVAL_INVERSE_DYNAMICS_COMPUTED UINT32_C(1)

typedef struct wm_live_body_dynamics_interval {
  uint32_t struct_size, abi_version, body_index, reserved0;
  uint64_t body_id;
  double spatial_inertia_lower[36], spatial_inertia_upper[36];
  double external_wrench_lower[6], external_wrench_upper[6];
} wm_live_body_dynamics_interval;

typedef struct wm_live_dynamics_uncertainty_manifest {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t body_count, directed_rounding_required, reserved0, reserved1;
  uint64_t evidence_hash, uncertainty_id, provenance_hash, sealing_identity;
  uint64_t model_id, embodiment_id, action_space_id;
  double gravity_lower[3], gravity_upper[3];
  double base_spatial_acceleration_lower[6];
  double base_spatial_acceleration_upper[6];
  wm_live_body_dynamics_interval bodies[WM_MAX_DYNAMICS_BODIES];
} wm_live_dynamics_uncertainty_manifest;

typedef struct wm_live_interval_inverse_dynamics_body_result {
  uint32_t struct_size, abi_version, body_index, joint_type;
  uint32_t dimension_kind, effort_unit, active_joint, reserved0;
  uint64_t body_id, joint_id;
  double nominal_effort, effort_lower, effort_upper, effort_width;
  double transmitted_wrench_lower[6], transmitted_wrench_upper[6];
} wm_live_interval_inverse_dynamics_body_result;

typedef struct wm_live_interval_inverse_dynamics_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint64_t evidence_hash, interval_effort_id, provenance_hash;
  uint64_t expected_assembly_identity, expected_effort_identity;
  uint64_t expected_uncertainty_identity;
  const wm_live_inverse_dynamics_input_certificate *assembly;
  const wm_live_inverse_dynamics_effort_certificate *effort;
  const wm_live_dynamics_uncertainty_manifest *uncertainty;
} wm_live_interval_inverse_dynamics_request;

typedef struct wm_live_interval_inverse_dynamics_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, body_count, active_joint_count, torque_count;
  uint32_t force_count, lineage_valid, uncertainty_valid;
  uint32_t nominal_inputs_contained, nominal_outputs_contained;
  uint32_t outward_rounding_applied, interval_inclusion_proven;
  uint32_t exact_interval_hull_proven, physical_parameter_set_proven;
  uint32_t statistical_coverage_proven, parameter_identification_proven;
  uint32_t proposal_only, actuator_feasible, calibration_valid;
  uint32_t continuous_feedback_proven, collision_free, runtime_active;
  uint32_t controller_authorized, policy_authorized, hardware_approved;
  uint32_t safety_authorized, deployment_authorized, execution_authorized;
  uint32_t reserved0;
  uint64_t evidence_hash, interval_effort_id, provenance_hash;
  uint64_t assembly_identity, assembly_id, effort_identity, effort_id;
  uint64_t uncertainty_identity, uncertainty_id, model_id;
  uint64_t embodiment_id, action_space_id;
  uint64_t widest_body_id, widest_joint_id;
  uint64_t maximum_absolute_body_id, maximum_absolute_joint_id;
  double maximum_effort_width, maximum_absolute_effort_bound;
  wm_live_interval_inverse_dynamics_body_result results[WM_MAX_DYNAMICS_BODIES];
} wm_live_interval_inverse_dynamics_certificate;

typedef struct wm_live_interval_inverse_dynamics_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, body_count, active_joint_count, proposal_only;
  uint32_t nominal_inputs_contained, nominal_outputs_contained;
  uint32_t outward_rounding_applied, interval_inclusion_proven;
  uint32_t exact_interval_hull_proven, physical_parameter_set_proven;
  uint32_t statistical_coverage_proven, actuator_feasible, execution_authorized;
  uint64_t interval_effort_id, assembly_id, effort_id, uncertainty_id;
  uint64_t widest_joint_id, maximum_absolute_joint_id;
  double maximum_effort_width, maximum_absolute_effort_bound;
} wm_live_interval_inverse_dynamics_summary;

WM_KIN_API uint32_t wm_evaluate_live_interval_inverse_dynamics(
    const wm_live_interval_inverse_dynamics_request *,
    wm_live_interval_inverse_dynamics_certificate *,
    wm_live_interval_inverse_dynamics_summary *);

#ifdef __cplusplus
}
#endif
#endif
