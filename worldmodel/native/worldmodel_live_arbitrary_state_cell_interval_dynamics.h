#ifndef WORLDMODEL_LIVE_ARBITRARY_STATE_CELL_INTERVAL_DYNAMICS_H
#define WORLDMODEL_LIVE_ARBITRARY_STATE_CELL_INTERVAL_DYNAMICS_H

#include "worldmodel_live_affine_acceleration_witness.h"
#include "worldmodel_live_state_parameter_interval_inverse_dynamics.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_ARBITRARY_STATE_CELL_DYNAMICS_ABI_VERSION UINT32_C(217)
#define WM_LIVE_ARBITRARY_STATE_CELL_DYNAMICS_EVALUATED UINT32_C(1)

typedef struct wm_live_arbitrary_state_cell_joint {
  uint32_t struct_size, abi_version, cell_index, body_index;
  uint32_t joint_type, coordinate_unit, velocity_unit, reserved0;
  uint64_t body_id, joint_id, entity_id, target_channel_id;
  double position_lower, position_upper;
  double velocity_lower, velocity_upper;
} wm_live_arbitrary_state_cell_joint;

typedef struct wm_live_arbitrary_state_cell_body_result {
  uint32_t struct_size, abi_version, body_index, joint_type;
  uint32_t active_joint, dimension_kind, effort_unit, velocity_unit;
  uint32_t nominal_position_contained, nominal_velocity_contained;
  uint32_t nominal_state_contained, reserved0;
  uint64_t body_id, joint_id;
  double position_lower, position_upper;
  double velocity_lower, velocity_upper;
  double acceleration_lower, acceleration_upper;
  double effort_lower, effort_upper, effort_width;
  double transmitted_wrench_lower[6], transmitted_wrench_upper[6];
} wm_live_arbitrary_state_cell_body_result;

typedef struct wm_live_arbitrary_state_cell_dynamics_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t cell_count, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, cell_id, provenance_hash;
  uint64_t expected_source_dynamics_identity, expected_state_intervals_identity;
  uint64_t expected_parameter_interval_identity, expected_assembly_identity;
  uint64_t expected_effort_identity, expected_uncertainty_identity;
  uint64_t expected_witness_identity;
  const wm_live_state_parameter_interval_dynamics_certificate *source_dynamics;
  const wm_live_inverse_dynamics_state_intervals_certificate *state_intervals;
  const wm_live_interval_inverse_dynamics_certificate *parameter_interval;
  const wm_live_inverse_dynamics_input_certificate *assembly;
  const wm_live_inverse_dynamics_effort_certificate *effort;
  const wm_live_dynamics_uncertainty_manifest *uncertainty;
  const wm_live_affine_acceleration_witness_certificate *witnesses;
  wm_live_arbitrary_state_cell_joint cells[WM_MAX_DYNAMICS_BODIES];
} wm_live_arbitrary_state_cell_dynamics_request;

typedef struct wm_live_arbitrary_state_cell_dynamics_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, body_count, active_joint_count, torque_count;
  uint32_t force_count, lineage_valid, source_dynamics_reproduced;
  uint32_t source_acceleration_images_reproduced, cell_inside_source;
  uint32_t cell_complete, arbitrary_non_nominal_cell_supported;
  uint32_t nominal_containment_required, nominal_effort_reproduced;
  uint32_t outward_rounding_applied, interval_inclusion_proven;
  uint32_t trigonometric_bounds_valid, trigonometric_saturation_count;
  uint32_t source_box_isotonic, exact_interval_hull_proven;
  uint32_t exact_reachable_set_proven, full_correlation_preserved;
  uint32_t physical_parameter_set_proven, real_state_parameter_containment_proven;
  uint32_t statistical_coverage_proven, calibration_valid;
  uint32_t actuator_feasible, continuous_feedback_proven, collision_free;
  uint32_t runtime_active, controller_authorized, policy_authorized;
  uint32_t hardware_approved, safety_authorized, deployment_authorized;
  uint32_t execution_authorized, proposal_only, reserved0, reserved1;
  uint64_t evidence_hash, cell_id, provenance_hash;
  uint64_t source_dynamics_identity, source_dynamics_id;
  uint64_t state_intervals_identity, state_intervals_id;
  uint64_t parameter_interval_identity, parameter_interval_id;
  uint64_t assembly_identity, assembly_id, effort_identity, effort_id;
  uint64_t uncertainty_identity, uncertainty_id, witness_identity, witness_id;
  uint64_t model_id, embodiment_id, action_space_id;
  uint64_t widest_body_id, widest_joint_id;
  uint64_t maximum_absolute_body_id, maximum_absolute_joint_id;
  double maximum_effort_width, maximum_absolute_effort_bound;
  wm_live_arbitrary_state_cell_body_result results[WM_MAX_DYNAMICS_BODIES];
} wm_live_arbitrary_state_cell_dynamics_certificate;

typedef struct wm_live_arbitrary_state_cell_dynamics_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, body_count, active_joint_count, proposal_only;
  uint32_t source_dynamics_reproduced, cell_inside_source, cell_complete;
  uint32_t arbitrary_non_nominal_cell_supported, outward_rounding_applied;
  uint32_t interval_inclusion_proven, source_box_isotonic;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t cell_id, source_dynamics_id, state_intervals_id;
  uint64_t parameter_interval_id, assembly_id, effort_id, uncertainty_id;
  uint64_t witness_id, widest_joint_id, maximum_absolute_joint_id;
  double maximum_effort_width, maximum_absolute_effort_bound;
} wm_live_arbitrary_state_cell_dynamics_summary;

WM_KIN_API uint32_t wm_evaluate_live_arbitrary_state_cell_interval_dynamics(
    const wm_live_arbitrary_state_cell_dynamics_request *,
    wm_live_arbitrary_state_cell_dynamics_certificate *,
    wm_live_arbitrary_state_cell_dynamics_summary *);

#ifdef __cplusplus
}
#endif
#endif
