#ifndef WORLDMODEL_MULTISTEP_ACTION_CONDITIONED_SCENE_ROLLOUT_H
#define WORLDMODEL_MULTISTEP_ACTION_CONDITIONED_SCENE_ROLLOUT_H

#include "worldmodel_action_conditioned_coupled_scene_transition.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION UINT32_C(263)
#define WM_MULTISTEP_ACTION_ROLLOUT_MAX_STEPS UINT32_C(4)
#define WM_MULTISTEP_ACTION_ROLLOUT_COMPLETE UINT32_C(1)

typedef struct wm_rollout_object_observation {
  uint32_t struct_size, abi_version, fresh, reserved0;
  uint64_t observation_id, source_id, entity_id, world_frame_id;
  uint64_t evidence_hash, provenance_hash;
  double observation_time_s, center_world_m[3], velocity_world_m_s[3];
  double position_uncertainty_radius_m, velocity_uncertainty_radius_m_s;
} wm_rollout_object_observation;

typedef struct wm_multistep_action_rollout_step {
  uint32_t struct_size, abi_version, has_fresh_observation, reserved0;
  double duration_s;
  wm_action_coupled_candidate action;
  wm_rollout_object_observation observation;
} wm_multistep_action_rollout_step;

typedef struct wm_multistep_action_rollout_receipt {
  uint32_t step_index, transition_status, observation_used, reserved0;
  uint64_t parent_state_identity, action_identity, coupled_certificate_id;
  uint64_t transition_identity, predicted_state_identity;
  uint64_t observation_id, child_state_identity;
  double start_time_s, end_time_s;
  double object_uncertainty_before_m, object_uncertainty_predicted_m;
  double object_uncertainty_after_m;
  double momentum_residual_norm_kg_m_s, energy_change_j;
  wm_action_coupled_sphere_body robot_state, object_state;
} wm_multistep_action_rollout_receipt;

typedef struct wm_multistep_action_conditioned_scene_rollout_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t step_count, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, rollout_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, environment_snapshot_id, initial_prediction_epoch_id;
  uint64_t expected_robot_identity, expected_object_identity;
  double start_time_s, restitution, friction_coefficient;
  double process_uncertainty_growth_m_s, numerical_tolerance;
  wm_action_coupled_sphere_body initial_robot, initial_object;
  wm_multistep_action_rollout_step steps[WM_MULTISTEP_ACTION_ROLLOUT_MAX_STEPS];
} wm_multistep_action_conditioned_scene_rollout_request;

typedef struct wm_multistep_action_conditioned_scene_rollout_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t step_count, completed_step_count, contact_step_count;
  uint32_t no_contact_step_count;
  uint32_t unresolved_step_count, observation_reconciliation_count;
  uint32_t parent_lineage_complete, historical_states_immutable;
  uint32_t uncertainty_nondecreasing_without_observation;
  uint32_t momentum_accounting_proven, energy_bound_proven;
  uint32_t probability_calibrated, learned_dynamics_used;
  uint32_t policy_authorized, controller_authorized, safety_authorized;
  uint32_t hardware_approved, runtime_active, execution_authorized;
  uint32_t reserved0;
  uint64_t evidence_hash, rollout_id, provenance_hash;
  uint64_t world_frame_id, environment_snapshot_id;
  uint64_t initial_robot_identity, initial_object_identity;
  uint64_t initial_state_identity, final_state_identity;
  uint64_t input_content_identity, certificate_id;
  double start_time_s, end_time_s;
  wm_multistep_action_rollout_receipt
      receipts[WM_MULTISTEP_ACTION_ROLLOUT_MAX_STEPS];
} wm_multistep_action_conditioned_scene_rollout_certificate;

typedef struct wm_multistep_action_conditioned_scene_rollout_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t step_count, contact_step_count, unresolved_step_count;
  uint32_t observation_reconciliation_count, execution_authorized;
  uint64_t rollout_id, certificate_id, final_state_identity;
  double end_time_s;
} wm_multistep_action_conditioned_scene_rollout_summary;

WM_KIN_API uint32_t wm_rollout_multistep_action_conditioned_scene(
    const wm_multistep_action_conditioned_scene_rollout_request *,
    wm_multistep_action_conditioned_scene_rollout_certificate *,
    wm_multistep_action_conditioned_scene_rollout_summary *);

#ifdef __cplusplus
}
#endif
#endif
