#ifndef WORLDMODEL_LIVE_INVERSE_DYNAMICS_STATE_INTERVALS_H
#define WORLDMODEL_LIVE_INVERSE_DYNAMICS_STATE_INTERVALS_H

#include "worldmodel_live_inverse_dynamics_input_assembly.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_INVERSE_DYNAMICS_STATE_INTERVALS_ABI_VERSION UINT32_C(213)
#define WM_LIVE_INVERSE_DYNAMICS_STATE_INTERVALS_ASSEMBLED UINT32_C(1)

typedef struct wm_live_inverse_dynamics_joint_state_interval {
  uint32_t struct_size, abi_version, result_index, body_index;
  uint32_t joint_type, coordinate_unit, velocity_unit, acceleration_unit;
  uint32_t affine_image_exact, nominal_contained, reserved0, reserved1;
  uint64_t body_id, joint_id, entity_id, target_channel_id;
  double position_nominal, position_lower, position_upper, position_width;
  double velocity_nominal, velocity_lower, velocity_upper, velocity_width;
  double acceleration_nominal, acceleration_lower, acceleration_upper;
  double acceleration_width;
} wm_live_inverse_dynamics_joint_state_interval;

typedef struct wm_live_inverse_dynamics_state_intervals_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint64_t evidence_hash, state_intervals_id, provenance_hash;
  uint64_t expected_assembly_identity, expected_witness_identity;
  uint64_t expected_binding_identity, expected_current_ingress_identity;
  uint64_t expected_model_identity;
  const wm_live_inverse_dynamics_input_certificate *assembly;
  const wm_live_affine_acceleration_witness_certificate *witnesses;
  const wm_live_action_state_semantic_binding_certificate *binding;
  const wm_structured_observation_ingress_certificate *current_ingress;
  const wm_live_inverse_dynamics_model_manifest *model;
} wm_live_inverse_dynamics_state_intervals_request;

typedef struct wm_live_inverse_dynamics_state_intervals_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t assembled, body_count, active_joint_count, revolute_count;
  uint32_t prismatic_count, lineage_valid, nominal_assembly_reproduced;
  uint32_t affine_images_exact, nominal_values_contained, proposal_only;
  uint32_t interval_inverse_dynamics_proven, actuator_feasible;
  uint32_t parameter_truth_proven, calibration_valid, continuous_feedback_proven;
  uint32_t collision_free, runtime_active, controller_authorized;
  uint32_t policy_authorized, hardware_approved, safety_authorized;
  uint32_t deployment_authorized, execution_authorized, reserved0;
  uint64_t evidence_hash, state_intervals_id, provenance_hash;
  uint64_t assembly_identity, assembly_id, witness_identity, witness_id;
  uint64_t binding_identity, binding_id, current_ingress_identity, current_ingress_id;
  uint64_t current_snapshot_identity, current_snapshot_id;
  uint64_t model_identity, model_id, embodiment_id, action_space_id;
  uint64_t widest_position_joint_id, widest_velocity_joint_id;
  uint64_t widest_acceleration_joint_id;
  double maximum_position_width, maximum_velocity_width, maximum_acceleration_width;
  wm_live_inverse_dynamics_joint_state_interval results[WM_MAX_DYNAMICS_BODIES];
} wm_live_inverse_dynamics_state_intervals_certificate;

typedef struct wm_live_inverse_dynamics_state_intervals_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t assembled, body_count, active_joint_count, proposal_only;
  uint32_t nominal_assembly_reproduced, affine_images_exact;
  uint32_t nominal_values_contained, interval_inverse_dynamics_proven;
  uint32_t hardware_approved, safety_authorized, execution_authorized, reserved0;
  uint64_t state_intervals_id, assembly_id, witness_id, current_snapshot_id;
  uint64_t model_id, widest_position_joint_id, widest_velocity_joint_id;
  uint64_t widest_acceleration_joint_id;
  double maximum_position_width, maximum_velocity_width, maximum_acceleration_width;
} wm_live_inverse_dynamics_state_intervals_summary;

WM_KIN_API uint32_t wm_assemble_live_inverse_dynamics_state_intervals(
    const wm_live_inverse_dynamics_state_intervals_request *,
    wm_live_inverse_dynamics_state_intervals_certificate *,
    wm_live_inverse_dynamics_state_intervals_summary *);

#ifdef __cplusplus
}
#endif
#endif
