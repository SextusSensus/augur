#ifndef WORLDMODEL_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_H
#define WORLDMODEL_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_H

#include "worldmodel_live_alternating_depth_two_refinement.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_ABI_VERSION UINT32_C(225)
#define WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_EVALUATED UINT32_C(1)
#define WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_BUDGET UINT32_C(1)
#define WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_PRECONDITION UINT32_C(2)
#define WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_NO_REPRESENTABLE_TRIPLE UINT32_C(3)
#define WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_ZERO_NET_REDUCTION UINT32_C(4)
#define WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_TRIPLE_APPLIED UINT32_C(5)

typedef struct wm_live_depth_three_plateau_escape_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_alternating_refinement_identity;
  const wm_live_alternating_depth_two_refinement_request *alternating_request;
  const wm_live_alternating_depth_two_refinement_certificate *alternating_certificate;
} wm_live_depth_three_plateau_escape_request;

typedef struct wm_live_depth_three_plateau_escape_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, stop_reason, requested_leaf_budget;
  uint32_t initial_leaf_count, achieved_leaf_count, triple_search_triggered;
  uint32_t triple_applied, complete_search, unchanged_leaves_retained;
  uint32_t all_intermediate_bounds_reproduced, depth_three_midpoint_optimal;
  uint32_t alternating_refinement_replayed, joint_plateau_precondition_verified;
  uint32_t cover_complete, leaves_inside_source, midpoint_partition;
  uint32_t active_joint_count, robust_actuator_feasible, proposal_only;
  uint32_t limiting_constraint, reserved0, reserved1;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t alternating_refinement_identity, baseline_partition_id, witness_id;
  uint64_t state_intervals_id, parameter_interval_id, registry_id;
  uint64_t model_id, embodiment_id, action_space_id;
  uint64_t limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  uint64_t first_candidate_count, first_valid_count, first_invalid_count;
  uint64_t second_candidate_count, second_valid_count, second_invalid_count;
  uint64_t third_candidate_count, valid_ordered_triple_count;
  uint64_t invalid_third_candidate_count, tied_best_triple_count;
  double original_global_maximum_constraint_ratio;
  double selected_first_global_maximum_constraint_ratio;
  double selected_second_global_maximum_constraint_ratio;
  double selected_final_global_maximum_constraint_ratio;
  double selected_net_three_step_reduction;
  wm_live_depth_two_split_choice first_split, second_split, third_split;
  wm_live_adaptive_state_partition_joint_result results[WM_MAX_DYNAMICS_BODIES];
  wm_actuator_exposure_state next_exposures[WM_MAX_DYNAMICS_BODIES];
  wm_live_adaptive_state_partition_leaf_result
      leaves[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES];
  uint32_t optimality_beyond_depth_three_proven;
  uint32_t universal_policy_dominance_proven, exact_convergence_proven;
  uint32_t exact_reachable_set_proven, real_world_containment_proven;
  uint32_t calibration_valid, continuous_feedback_proven, collision_free;
  uint32_t runtime_active, controller_authorized, policy_authorized;
  uint32_t hardware_approved, safety_authorized, deployment_authorized;
  uint32_t execution_authorized;
} wm_live_depth_three_plateau_escape_certificate;

typedef struct wm_live_depth_three_plateau_escape_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, stop_reason, triple_search_triggered, triple_applied;
  uint32_t initial_leaf_count, achieved_leaf_count, execution_authorized;
  uint32_t reserved0;
  uint64_t evaluation_id, third_candidate_count, valid_ordered_triple_count;
  double original_global_maximum_constraint_ratio;
  double selected_final_global_maximum_constraint_ratio;
  double selected_net_three_step_reduction;
} wm_live_depth_three_plateau_escape_summary;

WM_KIN_API uint32_t wm_evaluate_live_depth_three_plateau_escape(
    const wm_live_depth_three_plateau_escape_request *,
    wm_live_depth_three_plateau_escape_certificate *,
    wm_live_depth_three_plateau_escape_summary *);

#ifdef __cplusplus
}
#endif
#endif
