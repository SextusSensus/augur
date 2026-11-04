#ifndef WORLDMODEL_ROTATIONAL_ACTION_CONDITIONED_RIGID_BODY_TRANSITION_H
#define WORLDMODEL_ROTATIONAL_ACTION_CONDITIONED_RIGID_BODY_TRANSITION_H

#include "worldmodel_coupled_impact.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION UINT32_C(265)
#define WM_ROTATIONAL_ACTION_TRANSITION_COMPLETE UINT32_C(1)
#define WM_ROTATIONAL_ACTION_TRANSITION_UNRESOLVED UINT32_C(2)

typedef struct wm_rotational_rigid_body_state {
  uint32_t struct_size, abi_version, entity_kind, reserved0;
  uint64_t entity_id, world_frame_id, body_frame_id, provenance_hash;
  uint64_t state_identity;
  double position_world_m[3], orientation_xyzw[4];
  double linear_velocity_world_m_s[3], angular_velocity_body_rad_s[3];
  double mass_kg, inertia_com_body_kg_m2[9];
  double position_uncertainty_radius_m, orientation_uncertainty_rad;
} wm_rotational_rigid_body_state;

typedef struct wm_rotational_contact_action {
  uint32_t struct_size, abi_version, action_kind, reserved0;
  uint64_t action_id, target_entity_id, provenance_hash, action_identity;
  double commanded_robot_linear_velocity_world_m_s[3];
  double commanded_robot_angular_velocity_body_rad_s[3];
} wm_rotational_contact_action;

typedef struct wm_rotational_action_transition_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t expected_robot_identity, expected_object_identity;
  uint64_t expected_action_identity;
  double reference_time_s, propagation_horizon_s;
  double contact_point_world_m[3], contact_normal_robot_to_object_world[3];
  double restitution, friction_coefficient;
  double contact_position_uncertainty_radius_m, contact_normal_uncertainty_rad;
  double uncertainty_resolution_threshold, numerical_tolerance;
  wm_rotational_rigid_body_state robot, object;
  wm_rotational_contact_action action;
} wm_rotational_action_transition_request;

typedef struct wm_rotational_body_transition_result {
  uint64_t entity_id, parent_state_identity, child_state_identity;
  double position_world_m[3], orientation_xyzw[4];
  double linear_velocity_world_m_s[3], angular_velocity_body_rad_s[3];
  double linear_impulse_world_n_s[3], angular_impulse_body_n_m_s[3];
} wm_rotational_body_transition_result;

typedef struct wm_rotational_action_transition_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t lower_solver_recomputed, contact_resolved, central_impact_reduction;
  uint32_t quaternion_normalized;
  uint32_t linear_momentum_conserved, angular_momentum_conserved;
  uint32_t energy_noncreation_proven, uncertainty_abstained;
  uint32_t policy_authorized, controller_authorized, safety_authorized;
  uint32_t hardware_approved, runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, request_id, provenance_hash, world_frame_id;
  uint64_t environment_snapshot_id, prediction_epoch_id, action_identity;
  uint64_t input_content_identity, transition_identity, certificate_id;
  double reference_time_s, end_time_s;
  double contact_impulse_world_n_s[3];
  double linear_momentum_residual_norm_kg_m_s;
  double angular_momentum_residual_norm_kg_m2_s;
  double kinetic_energy_before_j, kinetic_energy_after_j, energy_change_j;
  wm_rotational_body_transition_result robot, object;
  wm_coupled_contact_result lower_contact_result;
  wm_coupled_impact_summary lower_summary;
} wm_rotational_action_transition_certificate;

typedef struct wm_rotational_action_transition_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t contact_resolved, uncertainty_abstained, execution_authorized, reserved0;
  uint64_t request_id, certificate_id, transition_identity;
  double energy_change_j, angular_momentum_residual_norm_kg_m2_s;
} wm_rotational_action_transition_summary;

WM_KIN_API uint32_t wm_predict_rotational_action_conditioned_rigid_body_transition(
    const wm_rotational_action_transition_request *,
    wm_rotational_action_transition_certificate *,
    wm_rotational_action_transition_summary *);

#ifdef __cplusplus
}
#endif
#endif
