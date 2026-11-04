#ifndef WORLDMODEL_JOINT_SCENE_MINIMAX_ACTION_SELECTION_H
#define WORLDMODEL_JOINT_SCENE_MINIMAX_ACTION_SELECTION_H

#include "worldmodel_bounded_joint_scene_behavior_scenarios.h"
#include "worldmodel_causal_start_time_wait_replan_decision.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_JOINT_SCENE_MINIMAX_ABI_VERSION UINT32_C(260)
#define WM_JOINT_MINIMAX_MAX_CANDIDATES UINT32_C(4)
#define WM_JOINT_MINIMAX_COMPLETE UINT32_C(1)
#define WM_JOINT_MINIMAX_PROPOSED UINT32_C(1)
#define WM_JOINT_MINIMAX_ABSTAINED UINT32_C(2)
#define WM_JOINT_MINIMAX_ABSTAIN_NONUNIQUE UINT32_C(1)
#define WM_JOINT_MINIMAX_ABSTAIN_NO_ROBUST_CANDIDATE UINT32_C(2)
#define WM_JOINT_MINIMAX_CELL_ADMISSIBLE UINT32_C(1)
#define WM_JOINT_MINIMAX_CELL_REPLAN UINT32_C(2)

typedef struct wm_joint_minimax_cell_receipt {
  uint32_t candidate_index, scenario_index, status, admissible;
  uint32_t decision, selected_schedule_index, reserved0, reserved1;
  uint64_t action_candidate_id, scenario_id, schedule_request_id;
  uint64_t schedule_certificate_id, selected_path_candidate_id;
  double selected_start_delay_s, total_cost;
} wm_joint_minimax_cell_receipt;

typedef struct wm_joint_minimax_candidate_receipt {
  uint32_t candidate_index, evaluated_scenario_count, admissible_scenario_count;
  uint32_t robustly_admissible;
  uint64_t action_candidate_id, candidate_identity, worst_scenario_id;
  uint64_t worst_schedule_certificate_id, selected_path_candidate_id;
  double worst_case_cost;
} wm_joint_minimax_candidate_receipt;

typedef struct wm_joint_scene_minimax_action_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t candidate_count, scenario_count, reserved0, reserved1;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t expected_scene_request_identity, expected_scene_certificate_identity;
  double cost_tie_tolerance;
  uint64_t action_candidate_ids[WM_JOINT_MINIMAX_MAX_CANDIDATES];
  const wm_joint_scene_behavior_request *scene_request;
  const wm_joint_scene_behavior_certificate *scene_certificate;
  const wm_causal_start_time_decision_request *schedule_requests
      [WM_JOINT_MINIMAX_MAX_CANDIDATES * WM_JOINT_SCENE_MAX_SCENARIOS];
  const wm_causal_start_time_decision_certificate *schedule_certificates
      [WM_JOINT_MINIMAX_MAX_CANDIDATES * WM_JOINT_SCENE_MAX_SCENARIOS];
} wm_joint_scene_minimax_action_request;

typedef struct wm_joint_scene_minimax_action_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t proposed, abstained, abstention_reason, revision;
  uint32_t candidate_count, scenario_count, matrix_cell_count;
  uint32_t robust_candidate_count;
  uint32_t minimax_tie_count, selected_candidate_index, complete_matrix_evaluated;
  uint32_t lower_level_results_recomputed;
  uint32_t scenario_set_complete, worst_case_minimax_proven;
  uint32_t action_selection_performed, policy_authorized;
  uint32_t controller_authorized, safety_authorized, hardware_approved;
  uint32_t runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, request_id, provenance_hash;
  uint64_t scene_certificate_identity, selected_action_candidate_id;
  uint64_t selected_candidate_identity, worst_scenario_id;
  uint64_t input_content_identity, certificate_id;
  double selected_worst_case_cost, cost_tie_tolerance;
  wm_joint_minimax_candidate_receipt
      candidates[WM_JOINT_MINIMAX_MAX_CANDIDATES];
  wm_joint_minimax_cell_receipt cells
      [WM_JOINT_MINIMAX_MAX_CANDIDATES * WM_JOINT_SCENE_MAX_SCENARIOS];
} wm_joint_scene_minimax_action_certificate;

typedef struct wm_joint_scene_minimax_action_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t proposed, abstained, abstention_reason, candidate_count;
  uint32_t scenario_count, robust_candidate_count, minimax_tie_count;
  uint32_t execution_authorized;
  uint64_t request_id, certificate_id, selected_action_candidate_id;
  uint64_t worst_scenario_id;
  double selected_worst_case_cost;
} wm_joint_scene_minimax_action_summary;

WM_API uint32_t wm_select_joint_scene_minimax_action(
    const wm_joint_scene_minimax_action_request *,
    wm_joint_scene_minimax_action_certificate *,
    wm_joint_scene_minimax_action_summary *);

#ifdef __cplusplus
}
#endif
#endif
