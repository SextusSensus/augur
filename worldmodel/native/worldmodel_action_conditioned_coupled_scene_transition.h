#ifndef WORLDMODEL_ACTION_CONDITIONED_COUPLED_SCENE_TRANSITION_H
#define WORLDMODEL_ACTION_CONDITIONED_COUPLED_SCENE_TRANSITION_H

#include "worldmodel_unified_physical_world_transition.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ACTION_COUPLED_SCENE_ABI_VERSION UINT32_C(261)
#define WM_ACTION_COUPLED_MAX_ACTIONS UINT32_C(3)
#define WM_ACTION_COUPLED_COMPLETE UINT32_C(1)
#define WM_ACTION_COUPLED_AVOID UINT32_C(1)
#define WM_ACTION_COUPLED_CONTACT_PUSH UINT32_C(2)
#define WM_ACTION_COUPLED_STOP UINT32_C(3)
#define WM_ACTION_COUPLED_NO_CONTACT UINT32_C(1)
#define WM_ACTION_COUPLED_CONTACT UINT32_C(2)
#define WM_ACTION_COUPLED_UNRESOLVED UINT32_C(3)

typedef struct wm_action_coupled_sphere_body {
  uint32_t struct_size, abi_version, entity_kind, reserved0;
  uint64_t entity_id, world_frame_id, state_identity, provenance_hash;
  double center_world_m[3], velocity_world_m_s[3];
  double mass_kg, radius_m;
  double position_uncertainty_radius_m, velocity_uncertainty_radius_m_s;
} wm_action_coupled_sphere_body;

typedef struct wm_action_coupled_candidate {
  uint32_t struct_size, abi_version, action_kind, reserved0;
  uint64_t action_id, action_identity, provenance_hash, target_entity_id;
  double commanded_robot_velocity_world_m_s[3];
} wm_action_coupled_candidate;

typedef struct wm_action_coupled_transition_result {
  uint32_t action_index, action_kind, status, contact_resolved;
  uint32_t no_contact_proven, uncertainty_explicit, reserved0, reserved1;
  uint64_t action_id, action_identity, robot_entity_id, object_entity_id;
  uint64_t transition_identity;
  double contact_time_s, contact_normal_world[3], impulse_world_n_s[3];
  double robot_position_world_m[3], object_position_world_m[3];
  double robot_velocity_world_m_s[3], object_velocity_world_m_s[3];
  double robot_velocity_uncertainty_radius_m_s;
  double object_velocity_uncertainty_radius_m_s;
  double momentum_before_world_kg_m_s[3], momentum_after_world_kg_m_s[3];
  double momentum_residual_norm_kg_m_s;
  double kinetic_energy_before_j, kinetic_energy_after_j, energy_change_j;
} wm_action_coupled_transition_result;

typedef struct wm_action_conditioned_coupled_scene_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t action_count, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t expected_robot_identity, expected_object_identity;
  double reference_time_s, horizon_s, restitution, friction_coefficient;
  double numerical_tolerance;
  wm_action_coupled_sphere_body robot, object;
  wm_action_coupled_candidate actions[WM_ACTION_COUPLED_MAX_ACTIONS];
} wm_action_conditioned_coupled_scene_request;

typedef struct wm_action_conditioned_coupled_scene_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t action_count, contact_count, no_contact_count, unresolved_count;
  uint32_t swept_contact_evaluated, momentum_accounting_proven;
  uint32_t energy_bound_proven, action_conditioning_proven;
  uint32_t probability_calibrated, learned_dynamics_used;
  uint32_t policy_authorized, controller_authorized, safety_authorized;
  uint32_t hardware_approved, runtime_active, execution_authorized;
  uint32_t reserved0, reserved1;
  uint64_t evidence_hash, request_id, provenance_hash;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t robot_identity, object_identity, input_content_identity;
  uint64_t certificate_id;
  double reference_time_s, horizon_s;
  wm_action_coupled_transition_result
      results[WM_ACTION_COUPLED_MAX_ACTIONS];
} wm_action_conditioned_coupled_scene_certificate;

typedef struct wm_action_conditioned_coupled_scene_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t action_count, contact_count, no_contact_count, unresolved_count;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t request_id, certificate_id, prediction_epoch_id;
} wm_action_conditioned_coupled_scene_summary;

WM_KIN_API uint32_t wm_predict_action_conditioned_coupled_scene_transition(
    const wm_action_conditioned_coupled_scene_request *,
    wm_action_conditioned_coupled_scene_certificate *,
    wm_action_conditioned_coupled_scene_summary *);

#ifdef __cplusplus
}
#endif
#endif
