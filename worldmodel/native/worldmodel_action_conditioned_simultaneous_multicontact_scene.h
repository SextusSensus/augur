#ifndef WORLDMODEL_ACTION_CONDITIONED_SIMULTANEOUS_MULTICONTACT_SCENE_H
#define WORLDMODEL_ACTION_CONDITIONED_SIMULTANEOUS_MULTICONTACT_SCENE_H

#include "worldmodel_rotational_action_conditioned_rigid_body_transition.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_SIMULTANEOUS_MULTICONTACT_SCENE_ABI_VERSION UINT32_C(266)
#define WM_SIMULTANEOUS_MULTICONTACT_MAX_BODIES UINT32_C(4)
#define WM_SIMULTANEOUS_MULTICONTACT_MAX_CONTACTS UINT32_C(4)
#define WM_SIMULTANEOUS_MULTICONTACT_COMPLETE UINT32_C(1)
#define WM_SIMULTANEOUS_MULTICONTACT_UNRESOLVED UINT32_C(2)

typedef struct wm_simultaneous_multicontact_descriptor {
  uint32_t struct_size, abi_version, reserved0, reserved1;
  uint64_t contact_id, body_a_id, body_b_id, provenance_hash, contact_identity;
  double point_world_m[3], normal_a_to_b_world[3];
  double restitution, friction_coefficient;
  double position_uncertainty_radius_m, normal_uncertainty_rad;
} wm_simultaneous_multicontact_descriptor;

typedef struct wm_action_conditioned_multicontact_scene_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t body_count, contact_count, reserved0, reserved1;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t robot_entity_id, expected_action_identity;
  double reference_time_s, propagation_horizon_s;
  double uncertainty_resolution_threshold, numerical_tolerance;
  wm_rotational_contact_action action;
  wm_rotational_rigid_body_state bodies[WM_SIMULTANEOUS_MULTICONTACT_MAX_BODIES];
  wm_simultaneous_multicontact_descriptor
      contacts[WM_SIMULTANEOUS_MULTICONTACT_MAX_CONTACTS];
} wm_action_conditioned_multicontact_scene_request;

typedef struct wm_simultaneous_multicontact_receipt {
  uint64_t contact_id, contact_identity, body_a_id, body_b_id;
  double impulse_world_n_s[3];
  double cone_violation, normal_violation, complementarity_residual;
  uint32_t mode, reserved0, reserved1, reserved2;
} wm_simultaneous_multicontact_receipt;

typedef struct wm_action_conditioned_multicontact_scene_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t body_count, contact_count, lower_solver_recomputed;
  uint32_t one_contact_reduction_proven;
  uint32_t canonical_body_order, canonical_contact_order, contact_set_coupled;
  uint32_t linear_momentum_conserved, angular_momentum_conserved;
  uint32_t energy_noncreation_proven, uncertainty_abstained;
  uint32_t policy_authorized, controller_authorized, safety_authorized;
  uint32_t hardware_approved, runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, request_id, provenance_hash, world_frame_id;
  uint64_t environment_snapshot_id, prediction_epoch_id, action_identity;
  uint64_t input_content_identity, transition_identity, certificate_id;
  double reference_time_s, end_time_s;
  double linear_momentum_residual_norm_kg_m_s;
  double angular_momentum_residual_norm_kg_m2_s;
  double kinetic_energy_before_j, kinetic_energy_after_j, energy_change_j;
  wm_rotational_body_transition_result
      bodies[WM_SIMULTANEOUS_MULTICONTACT_MAX_BODIES];
  wm_simultaneous_multicontact_receipt
      contacts[WM_SIMULTANEOUS_MULTICONTACT_MAX_CONTACTS];
  wm_coupled_impact_summary lower_summary;
} wm_action_conditioned_multicontact_scene_certificate;

typedef struct wm_action_conditioned_multicontact_scene_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t body_count, contact_count, uncertainty_abstained, execution_authorized;
  uint64_t request_id, certificate_id, transition_identity;
  double energy_change_j, angular_momentum_residual_norm_kg_m2_s;
} wm_action_conditioned_multicontact_scene_summary;

WM_KIN_API uint32_t wm_predict_action_conditioned_simultaneous_multicontact_scene(
    const wm_action_conditioned_multicontact_scene_request *,
    wm_action_conditioned_multicontact_scene_certificate *,
    wm_action_conditioned_multicontact_scene_summary *);

#ifdef __cplusplus
}
#endif
#endif
