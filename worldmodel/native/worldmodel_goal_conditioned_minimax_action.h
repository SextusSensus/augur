#ifndef WORLDMODEL_GOAL_CONDITIONED_MINIMAX_ACTION_H
#define WORLDMODEL_GOAL_CONDITIONED_MINIMAX_ACTION_H

#include "worldmodel_memory_conditioned_transition.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_GOAL_CONDITIONED_MINIMAX_ACTION_ABI_VERSION UINT32_C(229)
#define WM_GOAL_MINIMAX_MAX_CANDIDATES UINT32_C(16)

#define WM_GOAL_KIND_ENTITY_POSITION UINT32_C(1)
#define WM_GOAL_MINIMAX_PROPOSED UINT32_C(1)
#define WM_GOAL_MINIMAX_ABSTAINED UINT32_C(2)
#define WM_GOAL_MINIMAX_ABSTAIN_NONUNIQUE UINT32_C(1)
#define WM_GOAL_MINIMAX_ABSTAIN_TARGET_MISSING UINT32_C(2)
#define WM_GOAL_MINIMAX_ABSTAIN_NO_CANDIDATE UINT32_C(3)

typedef struct wm_physical_goal_specification {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t goal_kind, active_component_mask, reserved0, reserved1;
  uint64_t evidence_hash, goal_id, provenance_hash, target_entity_id;
  uint64_t canonical_frame_id, cost_semantics_id;
  wm_unified_interval target_position_m[3];
  double component_weights[3], tolerance_m;
} wm_physical_goal_specification;

typedef struct wm_goal_minimax_candidate_receipt {
  uint32_t candidate_index, alternative_count, target_present;
  uint32_t within_tolerance;
  uint64_t cycle_id, action_id, worst_alternative_id;
  uint64_t candidate_identity, action_identity;
  wm_unified_interval robust_terminal_distance_m;
} wm_goal_minimax_candidate_receipt;

typedef struct wm_goal_conditioned_minimax_action_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t candidate_count, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, proposal_id, provenance_hash, sealing_identity;
  uint64_t expected_goal_identity;
  uint64_t expected_candidate_identities[WM_GOAL_MINIMAX_MAX_CANDIDATES];
  uint64_t expected_action_identities[WM_GOAL_MINIMAX_MAX_CANDIDATES];
  const wm_physical_goal_specification *goal;
  const wm_memory_conditioned_transition_certificate
      *candidates[WM_GOAL_MINIMAX_MAX_CANDIDATES];
  const wm_observed_transition_action
      *actions[WM_GOAL_MINIMAX_MAX_CANDIDATES];
} wm_goal_conditioned_minimax_action_request;

typedef struct wm_goal_conditioned_minimax_action_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t proposed, abstained, abstention_reason, revision;
  uint32_t candidate_count, minimax_tie_count, selected_candidate_index;
  uint32_t selected_within_tolerance;
  uint32_t goal_valid, common_memory_anchor, all_alternatives_evaluated;
  uint32_t exact_tie_abstention;
  uint32_t finite_candidate_minimax_proven, candidate_set_complete;
  uint32_t global_action_optimality_proven, long_horizon_planning_performed;
  uint32_t action_selection_performed, policy_authorized;
  uint32_t controller_authorized, collision_free, safety_authorized;
  uint32_t hardware_approved, deployment_authorized, runtime_active;
  uint32_t execution_authorized, perception_performed;
  uint32_t image_processing_used, video_processing_used;
  uint32_t world_generation_used, reserved0;
  uint64_t evidence_hash, proposal_id, provenance_hash;
  uint64_t goal_identity, goal_id, target_entity_id;
  uint64_t memory_certificate_identity, memory_world_identity, memory_world_id;
  uint64_t selected_cycle_id, selected_action_id, selected_action_identity;
  uint64_t input_content_identity;
  wm_unified_interval selected_robust_terminal_distance_m;
  wm_observed_transition_action selected_action;
  wm_goal_minimax_candidate_receipt
      receipts[WM_GOAL_MINIMAX_MAX_CANDIDATES];
} wm_goal_conditioned_minimax_action_certificate;

typedef struct wm_goal_conditioned_minimax_action_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t proposed, abstained, abstention_reason, proposal_only;
  uint32_t candidate_count, minimax_tie_count, selected_within_tolerance;
  uint32_t action_selection_performed, execution_authorized;
  uint64_t proposal_id, goal_id, target_entity_id;
  uint64_t selected_action_id, memory_world_id;
  wm_unified_interval selected_robust_terminal_distance_m;
} wm_goal_conditioned_minimax_action_summary;

WM_KIN_API uint32_t wm_propose_goal_conditioned_minimax_action(
    const wm_goal_conditioned_minimax_action_request *,
    wm_goal_conditioned_minimax_action_certificate *,
    wm_goal_conditioned_minimax_action_summary *);

#ifdef __cplusplus
}
#endif
#endif

