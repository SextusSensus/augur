#ifndef WORLDMODEL_ACTION_CONDITIONED_SUSTAINED_MULTICONTACT_STATE_H
#define WORLDMODEL_ACTION_CONDITIONED_SUSTAINED_MULTICONTACT_STATE_H

#include "worldmodel_action_conditioned_simultaneous_multicontact_scene.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION UINT32_C(267)
#define WM_SUSTAINED_MULTICONTACT_MAX_BODIES WM_SIMULTANEOUS_MULTICONTACT_MAX_BODIES
#define WM_SUSTAINED_MULTICONTACT_MAX_CONTACTS WM_SIMULTANEOUS_MULTICONTACT_MAX_CONTACTS

#define WM_SUSTAINED_CONTACT_SEPARATED UINT32_C(1)
#define WM_SUSTAINED_CONTACT_IMPACTING UINT32_C(2)
#define WM_SUSTAINED_CONTACT_STICKING UINT32_C(3)
#define WM_SUSTAINED_CONTACT_SLIDING UINT32_C(4)

#define WM_SUSTAINED_MULTICONTACT_COMPLETE UINT32_C(1)
#define WM_SUSTAINED_MULTICONTACT_UNRESOLVED UINT32_C(2)

typedef struct wm_sustained_contact_memory {
  uint32_t struct_size, abi_version, mode, active;
  uint64_t contact_id, contact_identity, parent_memory_identity, memory_identity;
  double accumulated_impulse_world_n_s[3];
  double tangential_anchor_world_m[3];
  double age_s, last_transition_time_s;
} wm_sustained_contact_memory;

typedef struct wm_sustained_multicontact_body_control {
  uint32_t struct_size, abi_version, kinematic, reserved0;
  uint64_t entity_id, parent_state_identity, control_identity, reserved1;
  double external_force_world_n[3];
  double external_torque_body_n_m[3];
} wm_sustained_multicontact_body_control;

typedef struct wm_action_conditioned_sustained_multicontact_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t step_count, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  double step_duration_s, penetration_tolerance_m, velocity_tolerance_m_s;
  double solver_tolerance, uncertainty_resolution_threshold;
  double gravity_world_m_s2[3];
  wm_action_conditioned_multicontact_scene_request scene;
  wm_sustained_multicontact_body_control
      body_controls[WM_SUSTAINED_MULTICONTACT_MAX_BODIES];
  double contact_gaps_m[WM_SUSTAINED_MULTICONTACT_MAX_CONTACTS];
  wm_sustained_contact_memory
      prior_contact_memories[WM_SUSTAINED_MULTICONTACT_MAX_CONTACTS];
} wm_action_conditioned_sustained_multicontact_request;

typedef struct wm_sustained_multicontact_contact_receipt {
  uint64_t contact_id, parent_contact_identity, parent_memory_identity;
  uint64_t child_memory_identity;
  uint32_t prior_mode, next_mode, active, friction_bound_satisfied;
  double prior_gap_m, next_gap_m;
  double normal_relative_velocity_before_m_s;
  double normal_relative_velocity_after_m_s;
  double applied_impulse_world_n_s[3];
  double normal_force_n, tangential_force_norm_n;
  double complementarity_residual, cone_violation;
  wm_sustained_contact_memory next_memory;
} wm_sustained_multicontact_contact_receipt;

typedef struct wm_action_conditioned_sustained_multicontact_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t body_count, contact_count, step_count, coupled_active_set;
  uint32_t contact_memory_preserved, nonpenetration_proven;
  uint32_t support_equilibrium_proven, energy_noncreation_proven;
  uint32_t zero_duration_abi266_reduction, uncertainty_abstained, solver_unresolved;
  uint32_t canonical_body_order, canonical_contact_order, reserved_solver0;
  uint32_t policy_authorized, controller_authorized, safety_authorized;
  uint32_t hardware_approved, runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, request_id, provenance_hash, action_identity;
  uint64_t parent_scene_identity, input_content_identity;
  uint64_t transition_identity, certificate_id;
  double reference_time_s, end_time_s;
  double kinetic_energy_before_j, kinetic_energy_after_j, energy_change_j;
  double external_work_j, maximum_penetration_m;
  double momentum_balance_residual_norm_kg_m_s;
  double kinematic_support_impulse_world_n_s[3];
  wm_rotational_body_transition_result
      bodies[WM_SUSTAINED_MULTICONTACT_MAX_BODIES];
  wm_sustained_multicontact_contact_receipt
      contacts[WM_SUSTAINED_MULTICONTACT_MAX_CONTACTS];
  wm_action_conditioned_multicontact_scene_summary impact_summary;
} wm_action_conditioned_sustained_multicontact_certificate;

typedef struct wm_action_conditioned_sustained_multicontact_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t body_count, contact_count, active_contact_count, uncertainty_abstained;
  uint32_t sticking_count, sliding_count, separated_count, execution_authorized;
  uint64_t request_id, certificate_id, transition_identity;
  double maximum_penetration_m, energy_change_j;
  double momentum_balance_residual_norm_kg_m_s;
} wm_action_conditioned_sustained_multicontact_summary;

WM_KIN_API uint32_t wm_step_action_conditioned_sustained_multicontact_state(
    const wm_action_conditioned_sustained_multicontact_request *,
    wm_action_conditioned_sustained_multicontact_certificate *,
    wm_action_conditioned_sustained_multicontact_summary *);

#ifdef __cplusplus
}
#endif
#endif
