#ifndef WORLDMODEL_FLOATING_BASE_ARTICULATED_CONTACT_DYNAMICS_H
#define WORLDMODEL_FLOATING_BASE_ARTICULATED_CONTACT_DYNAMICS_H

#include "worldmodel_action_conditioned_articulated_contact_dynamics.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_FLOATING_ARTICULATED_CONTACT_DYNAMICS_ABI_VERSION UINT32_C(269)
#define WM_FLOATING_ARTICULATED_MAX_JOINTS WM_ARTICULATED_CONTACT_MAX_JOINTS
#define WM_FLOATING_ARTICULATED_MAX_CONTACTS WM_ARTICULATED_CONTACT_MAX_CONTACTS
#define WM_FLOATING_ARTICULATED_MAX_DOF UINT32_C(10)
#define WM_FLOATING_ARTICULATED_COMPLETE UINT32_C(1)
#define WM_FLOATING_ARTICULATED_UNRESOLVED UINT32_C(2)

typedef struct wm_floating_articulated_base_state_action {
  uint32_t struct_size, abi_version, base_locked, reserved0;
  uint64_t base_id, world_frame_id, body_frame_id, provenance_hash;
  uint64_t state_identity, action_identity;
  double position_world_m[3], orientation_xyzw[4];
  double angular_velocity_world_rad_s[3], linear_velocity_world_m_s[3];
  double mass_kg, center_of_mass_body_m[3], inertia_com_body_kg_m2[9];
  double external_torque_world_n_m[3], external_force_world_n[3];
  double position_uncertainty_radius_m, orientation_uncertainty_rad;
} wm_floating_articulated_base_state_action;

typedef struct wm_floating_articulated_contact {
  uint32_t struct_size, abi_version, active, reserved0;
  uint64_t contact_id, link_id, contact_identity, provenance_hash;
  double point_world_m[3], normal_link_to_environment_world[3];
  double friction_coefficient, gap_m, uncertainty_radius_m;
} wm_floating_articulated_contact;

typedef struct wm_floating_base_articulated_contact_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t joint_count, contact_count, reserved0, reserved1;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t robot_id, embodiment_id, model_identity;
  double reference_time_s, step_duration_s, solver_tolerance;
  double uncertainty_resolution_threshold, gravity_world_m_s2[3];
  wm_floating_articulated_base_state_action base;
  wm_action_conditioned_articulated_contact_request articulated;
  wm_floating_articulated_contact
      contacts[WM_FLOATING_ARTICULATED_MAX_CONTACTS];
} wm_floating_base_articulated_contact_request;

typedef struct wm_floating_articulated_base_transition {
  uint64_t base_id, parent_state_identity, action_identity, child_state_identity;
  double position_world_m[3], orientation_xyzw[4];
  double angular_velocity_world_rad_s[3], linear_velocity_world_m_s[3];
  double angular_impulse_world_n_m_s[3], linear_impulse_world_n_s[3];
} wm_floating_articulated_base_transition;

typedef struct wm_floating_articulated_contact_receipt {
  uint64_t contact_id, link_id, parent_contact_identity, receipt_identity;
  double generalized_jacobian[WM_FLOATING_ARTICULATED_MAX_DOF];
  double tangent_u_world[3], tangent_v_world[3];
  double normal_velocity_before_m_s, normal_velocity_after_m_s;
  double tangential_velocity_before_m_s[2], tangential_velocity_after_m_s[2];
  double normal_impulse_n_s, tangential_impulse_n_s[2];
  double friction_coefficient, prior_gap_m, next_gap_m;
  double complementarity_residual, cone_violation;
  uint32_t active, nonpenetrating, friction_bound_satisfied, reserved0;
} wm_floating_articulated_contact_receipt;

typedef struct wm_floating_base_articulated_contact_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t base_locked, joint_count, contact_count, generalized_dof;
  uint32_t locked_base_abi268_reduction, free_base_analytic_reduction;
  uint32_t generalized_mass_recomputed, base_joint_cross_terms_recomputed;
  uint32_t coupled_contact_solve, momentum_conserved, work_energy_closed;
  uint32_t nonpenetration_proven, uncertainty_abstained, solver_unresolved;
  uint32_t policy_authorized, controller_authorized, safety_authorized;
  uint32_t hardware_approved, runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, request_id, provenance_hash, robot_id;
  uint64_t embodiment_id, model_identity, input_content_identity;
  uint64_t transition_identity, certificate_id;
  double reference_time_s, end_time_s;
  double generalized_mass_matrix[WM_FLOATING_ARTICULATED_MAX_DOF *
                                 WM_FLOATING_ARTICULATED_MAX_DOF];
  double generalized_bias[WM_FLOATING_ARTICULATED_MAX_DOF];
  double linear_momentum_residual_norm_kg_m_s;
  double angular_momentum_residual_norm_kg_m2_s;
  double kinetic_energy_before_j, kinetic_energy_after_j;
  double actuator_work_j, external_work_j, gravity_work_j;
  double velocity_bias_work_j, contact_work_j;
  double work_energy_residual_j;
  wm_floating_articulated_base_transition base;
  wm_articulated_joint_transition_receipt
      joints[WM_FLOATING_ARTICULATED_MAX_JOINTS];
  wm_floating_articulated_contact_receipt
      contacts[WM_FLOATING_ARTICULATED_MAX_CONTACTS];
  wm_link_kinematics_result links[WM_ARTICULATED_CONTACT_MAX_LINKS];
  wm_action_conditioned_articulated_contact_certificate locked_reduction;
} wm_floating_base_articulated_contact_certificate;

typedef struct wm_floating_base_articulated_contact_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t base_locked, joint_count, contact_count, generalized_dof;
  uint32_t active_contact_count, uncertainty_abstained, execution_authorized;
  uint32_t reserved0;
  uint64_t request_id, certificate_id, transition_identity, robot_id;
  double maximum_penetration_m, momentum_residual_norm, work_energy_residual_j;
} wm_floating_base_articulated_contact_summary;

WM_KIN_API uint32_t wm_step_floating_base_articulated_contact_dynamics(
    const wm_floating_base_articulated_contact_request *,
    wm_floating_base_articulated_contact_certificate *,
    wm_floating_base_articulated_contact_summary *);

#ifdef __cplusplus
}
#endif
#endif
