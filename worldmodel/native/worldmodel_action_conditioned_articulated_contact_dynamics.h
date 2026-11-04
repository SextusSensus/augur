#ifndef WORLDMODEL_ACTION_CONDITIONED_ARTICULATED_CONTACT_DYNAMICS_H
#define WORLDMODEL_ACTION_CONDITIONED_ARTICULATED_CONTACT_DYNAMICS_H

#include "worldmodel_action_conditioned_sustained_multicontact_state.h"
#include "worldmodel_inverse_dynamics.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ARTICULATED_CONTACT_DYNAMICS_ABI_VERSION UINT32_C(268)
#define WM_ARTICULATED_CONTACT_MAX_JOINTS UINT32_C(4)
#define WM_ARTICULATED_CONTACT_MAX_LINKS UINT32_C(5)
#define WM_ARTICULATED_CONTACT_MAX_CONTACTS UINT32_C(4)
#define WM_ARTICULATED_CONTACT_COMPLETE UINT32_C(1)
#define WM_ARTICULATED_CONTACT_UNRESOLVED UINT32_C(2)

typedef struct wm_articulated_joint_state_action {
  uint32_t struct_size, abi_version, coordinate_unit, reserved0;
  uint64_t joint_id, state_identity, action_identity, provenance_hash;
  double position, velocity, commanded_effort;
  double lower_position_limit, upper_position_limit;
  double maximum_velocity, negative_effort_limit, positive_effort_limit;
} wm_articulated_joint_state_action;

typedef struct wm_articulated_environment_contact {
  uint32_t struct_size, abi_version, active, reserved0;
  uint64_t contact_id, link_id, contact_identity, provenance_hash;
  double point_world_m[3], normal_link_to_environment_world[3];
  double gap_m, uncertainty_radius_m;
} wm_articulated_environment_contact;

typedef struct wm_action_conditioned_articulated_contact_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t fixed_base, joint_count, link_count, contact_count;
  uint32_t use_rigid_reduction, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t robot_id, embodiment_id, model_identity, world_frame_id;
  double reference_time_s, step_duration_s, solver_tolerance;
  double uncertainty_resolution_threshold;
  wm_kinematics_config kinematics_config;
  wm_kinematic_joint joints[WM_ARTICULATED_CONTACT_MAX_JOINTS];
  wm_kinematic_link links[WM_ARTICULATED_CONTACT_MAX_LINKS];
  wm_dynamics_config dynamics_config;
  wm_rigid_body bodies[WM_ARTICULATED_CONTACT_MAX_JOINTS];
  wm_articulated_joint_state_action
      joint_states[WM_ARTICULATED_CONTACT_MAX_JOINTS];
  wm_articulated_environment_contact
      contacts[WM_ARTICULATED_CONTACT_MAX_CONTACTS];
  wm_action_conditioned_sustained_multicontact_request rigid_reduction_request;
} wm_action_conditioned_articulated_contact_request;

typedef struct wm_articulated_joint_transition_receipt {
  uint64_t joint_id, parent_state_identity, action_identity, child_state_identity;
  double parent_position, parent_velocity, commanded_effort;
  double bias_effort, acceleration, child_position, child_velocity;
  double contact_generalized_impulse, required_effort_ratio;
  uint32_t position_limit_satisfied, velocity_limit_satisfied;
  uint32_t effort_limit_satisfied, reserved0;
} wm_articulated_joint_transition_receipt;

typedef struct wm_articulated_contact_transition_receipt {
  uint64_t contact_id, link_id, parent_contact_identity, receipt_identity;
  double normal_jacobian[WM_ARTICULATED_CONTACT_MAX_JOINTS];
  double normal_velocity_before_m_s, normal_velocity_after_m_s;
  double normal_impulse_n_s, prior_gap_m, next_gap_m;
  double complementarity_residual;
  uint32_t active, nonpenetrating, reserved0, reserved1;
} wm_articulated_contact_transition_receipt;

typedef struct wm_action_conditioned_articulated_contact_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t fixed_base, joint_count, link_count, contact_count;
  uint32_t rigid_reduction_proven, mass_matrix_recomputed, bias_recomputed;
  uint32_t kinematics_recomputed, contact_jacobians_recomputed;
  uint32_t coupled_joint_contact_solve, limits_satisfied, effort_bounds_satisfied;
  uint32_t nonpenetration_proven, uncertainty_abstained, solver_unresolved;
  uint32_t canonical_tree_order, policy_authorized, controller_authorized;
  uint32_t safety_authorized, hardware_approved, runtime_active;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, request_id, provenance_hash, robot_id;
  uint64_t embodiment_id, model_identity, input_content_identity;
  uint64_t transition_identity, certificate_id;
  double reference_time_s, end_time_s;
  double generalized_mass_matrix[WM_ARTICULATED_CONTACT_MAX_JOINTS *
                                 WM_ARTICULATED_CONTACT_MAX_JOINTS];
  double bias_effort[WM_ARTICULATED_CONTACT_MAX_JOINTS];
  double kinetic_energy_before_j, kinetic_energy_after_j;
  double actuator_work_j, bias_work_j, contact_work_j, work_energy_residual_j;
  wm_articulated_joint_transition_receipt
      joints[WM_ARTICULATED_CONTACT_MAX_JOINTS];
  wm_articulated_contact_transition_receipt
      contacts[WM_ARTICULATED_CONTACT_MAX_CONTACTS];
  wm_link_kinematics_result links[WM_ARTICULATED_CONTACT_MAX_LINKS];
  wm_action_conditioned_sustained_multicontact_certificate rigid_reduction;
} wm_action_conditioned_articulated_contact_certificate;

typedef struct wm_action_conditioned_articulated_contact_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t joint_count, link_count, contact_count, active_contact_count;
  uint32_t limits_satisfied, effort_bounds_satisfied, uncertainty_abstained;
  uint32_t execution_authorized;
  uint64_t request_id, certificate_id, transition_identity, robot_id;
  double maximum_effort_ratio, maximum_penetration_m;
  double work_energy_residual_j;
} wm_action_conditioned_articulated_contact_summary;

WM_KIN_API uint32_t wm_step_action_conditioned_articulated_contact_dynamics(
    const wm_action_conditioned_articulated_contact_request *,
    wm_action_conditioned_articulated_contact_certificate *,
    wm_action_conditioned_articulated_contact_summary *);

#ifdef __cplusplus
}
#endif
#endif
