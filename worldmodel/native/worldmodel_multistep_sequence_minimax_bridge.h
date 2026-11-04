#ifndef WORLDMODEL_MULTISTEP_SEQUENCE_MINIMAX_BRIDGE_H
#define WORLDMODEL_MULTISTEP_SEQUENCE_MINIMAX_BRIDGE_H

#include "worldmodel_joint_scene_minimax_action_selection.h"
#include "worldmodel_multistep_action_conditioned_scene_rollout.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MULTISTEP_SEQUENCE_MINIMAX_ABI_VERSION UINT32_C(264)
#define WM_MULTISTEP_SEQUENCE_MINIMAX_MAX_SEQUENCES UINT32_C(3)
#define WM_MULTISTEP_SEQUENCE_MINIMAX_COMPLETE UINT32_C(1)
#define WM_MULTISTEP_SEQUENCE_MINIMAX_PROPOSED UINT32_C(1)
#define WM_MULTISTEP_SEQUENCE_MINIMAX_ABSTAINED UINT32_C(2)
#define WM_MULTISTEP_SEQUENCE_MINIMAX_ABSTAIN_NONUNIQUE UINT32_C(1)
#define WM_MULTISTEP_SEQUENCE_MINIMAX_ABSTAIN_NO_ROBUST UINT32_C(2)

typedef struct wm_multistep_sequence_minimax_candidate_receipt {
  uint32_t candidate_index, scene_count, admissible_scene_count;
  uint32_t robustly_admissible, completed_step_count, unresolved_step_count;
  uint32_t reserved0, reserved1;
  uint64_t sequence_id, rollout_certificate_id, final_state_identity;
  uint64_t worst_scenario_id;
  double causal_goal_distance_m, worst_scene_cost, worst_total_cost;
  double final_object_position_world_m[3];
} wm_multistep_sequence_minimax_candidate_receipt;

typedef struct wm_multistep_sequence_minimax_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t sequence_count, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t expected_minimax_certificate_identity;
  uint64_t target_object_entity_id, goal_frame_id;
  double target_position_world_m[3], component_weights[3];
  double goal_cost_weight, cost_tie_tolerance;
  const wm_joint_scene_minimax_action_request *minimax_request;
  const wm_joint_scene_minimax_action_certificate *minimax_certificate;
  const wm_multistep_action_conditioned_scene_rollout_request
      *rollout_requests[WM_MULTISTEP_SEQUENCE_MINIMAX_MAX_SEQUENCES];
  const wm_multistep_action_conditioned_scene_rollout_certificate
      *rollout_certificates[WM_MULTISTEP_SEQUENCE_MINIMAX_MAX_SEQUENCES];
  uint64_t expected_rollout_certificate_identities
      [WM_MULTISTEP_SEQUENCE_MINIMAX_MAX_SEQUENCES];
} wm_multistep_sequence_minimax_request;

typedef struct wm_multistep_sequence_minimax_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t proposed, abstained, abstention_reason, revision;
  uint32_t candidate_count, scene_count, robust_candidate_count, minimax_tie_count;
  uint32_t lower_certificates_recomputed, complete_matrix_joined;
  uint32_t multistep_consequences_in_cost, worst_case_minimax_proven;
  uint32_t sequence_selection_performed, policy_authorized;
  uint32_t controller_authorized, safety_authorized, hardware_approved;
  uint32_t runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, request_id, provenance_hash;
  uint64_t minimax_certificate_identity, selected_sequence_id;
  uint64_t worst_scenario_id, input_content_identity, certificate_id;
  double selected_worst_total_cost;
  wm_multistep_sequence_minimax_candidate_receipt
      candidates[WM_MULTISTEP_SEQUENCE_MINIMAX_MAX_SEQUENCES];
} wm_multistep_sequence_minimax_certificate;

typedef struct wm_multistep_sequence_minimax_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t proposed, abstained, abstention_reason, robust_candidate_count;
  uint64_t request_id, certificate_id, selected_sequence_id;
  double selected_worst_total_cost;
} wm_multistep_sequence_minimax_summary;

WM_KIN_API uint32_t wm_bridge_multistep_sequence_minimax(
    const wm_multistep_sequence_minimax_request *,
    wm_multistep_sequence_minimax_certificate *,
    wm_multistep_sequence_minimax_summary *);

#ifdef __cplusplus
}
#endif
#endif
