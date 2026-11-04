#ifndef WORLDMODEL_ACTION_CONDITIONED_JOINT_SCENE_MINIMAX_BRIDGE_H
#define WORLDMODEL_ACTION_CONDITIONED_JOINT_SCENE_MINIMAX_BRIDGE_H

#include "worldmodel_action_conditioned_coupled_scene_transition.h"
#include "worldmodel_joint_scene_minimax_action_selection.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABI_VERSION UINT32_C(262)
#define WM_ACTION_COUPLED_MINIMAX_BRIDGE_COMPLETE UINT32_C(1)
#define WM_ACTION_COUPLED_MINIMAX_BRIDGE_PROPOSED UINT32_C(1)
#define WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABSTAINED UINT32_C(2)
#define WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABSTAIN_NONUNIQUE UINT32_C(1)
#define WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABSTAIN_NO_ROBUST UINT32_C(2)

typedef struct wm_action_coupled_minimax_bridge_candidate_receipt {
  uint32_t candidate_index, scene_count, admissible_scene_count;
  uint32_t robustly_admissible;
  uint64_t action_id, coupled_transition_identity, worst_scenario_id;
  double causal_goal_distance_m, worst_scene_cost, worst_total_cost;
} wm_action_coupled_minimax_bridge_candidate_receipt;

typedef struct wm_action_coupled_minimax_bridge_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t expected_minimax_certificate_identity;
  uint64_t expected_coupled_certificate_identity;
  uint64_t target_object_entity_id, goal_frame_id;
  double target_position_world_m[3], component_weights[3];
  double goal_cost_weight, cost_tie_tolerance;
  const wm_joint_scene_minimax_action_request *minimax_request;
  const wm_joint_scene_minimax_action_certificate *minimax_certificate;
  const wm_action_conditioned_coupled_scene_request *coupled_request;
  const wm_action_conditioned_coupled_scene_certificate *coupled_certificate;
} wm_action_coupled_minimax_bridge_request;

typedef struct wm_action_coupled_minimax_bridge_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t proposed, abstained, abstention_reason, revision;
  uint32_t candidate_count, scene_count, robust_candidate_count;
  uint32_t minimax_tie_count;
  uint32_t lower_certificates_recomputed, complete_matrix_joined;
  uint32_t causal_consequences_in_cost, worst_case_minimax_proven;
  uint32_t action_selection_performed, policy_authorized;
  uint32_t controller_authorized, safety_authorized, hardware_approved;
  uint32_t runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, request_id, provenance_hash;
  uint64_t minimax_certificate_identity, coupled_certificate_identity;
  uint64_t selected_action_id, worst_scenario_id;
  uint64_t input_content_identity, certificate_id;
  double selected_worst_total_cost;
  wm_action_coupled_minimax_bridge_candidate_receipt
      candidates[WM_ACTION_COUPLED_MAX_ACTIONS];
} wm_action_coupled_minimax_bridge_certificate;

typedef struct wm_action_coupled_minimax_bridge_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t proposed, abstained, abstention_reason, robust_candidate_count;
  uint64_t request_id, certificate_id, selected_action_id;
  double selected_worst_total_cost;
} wm_action_coupled_minimax_bridge_summary;

WM_KIN_API uint32_t wm_bridge_action_conditioned_joint_scene_minimax(
    const wm_action_coupled_minimax_bridge_request *,
    wm_action_coupled_minimax_bridge_certificate *,
    wm_action_coupled_minimax_bridge_summary *);

#ifdef __cplusplus
}
#endif
#endif
