#ifndef WORLDMODEL_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_H
#define WORLDMODEL_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_H

#include "worldmodel_live_split_bound_reduction_lookahead.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_ABI_VERSION UINT32_C(223)
#define WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_EVALUATED UINT32_C(1)
#define WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_BUDGET UINT32_C(1)
#define WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_NOT_PLATEAU UINT32_C(2)
#define WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_NO_REPRESENTABLE_PAIR UINT32_C(3)
#define WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_ZERO_NET_REDUCTION UINT32_C(4)
#define WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_PAIR_APPLIED UINT32_C(5)

typedef struct wm_live_depth_two_split_choice {
  uint32_t leaf_index, joint_index, dimension_kind, post_split_leaf_count;
  uint64_t parent_leaf_id, coordinate_joint_id;
  uint64_t left_child_leaf_id, right_child_leaf_id;
  double midpoint, predicted_global_maximum_constraint_ratio;
  double realized_global_maximum_constraint_ratio;
  uint32_t prediction_exactly_reproduced, reserved0;
} wm_live_depth_two_split_choice;

typedef struct wm_live_depth_two_split_lookahead_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_one_step_lookahead_identity;
  const wm_live_split_bound_reduction_lookahead_request *one_step_request;
  const wm_live_split_bound_reduction_lookahead_certificate *one_step_certificate;
} wm_live_depth_two_split_lookahead_request;

typedef struct wm_live_depth_two_split_lookahead_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, requested_leaf_budget, initial_leaf_count, achieved_leaf_count;
  uint32_t stop_reason, depth_two_search_triggered, one_step_plateau_verified;
  uint32_t two_budget_slots_verified, every_ordered_pair_enumerated;
  uint32_t unchanged_leaves_in_both_counterfactual_maxima;
  uint32_t depth_two_finite_midpoint_selection_optimal;
  uint32_t predicted_intermediate_and_final_bounds_reproduced;
  uint32_t pair_applied, robust_actuator_feasible, cover_complete;
  uint32_t leaves_inside_source, midpoint_partition, proposal_only;
  uint32_t limiting_constraint, reserved0, reserved1;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t one_step_lookahead_identity, baseline_partition_id, witness_id;
  uint64_t state_intervals_id, parameter_interval_id, registry_id;
  uint64_t model_id, embodiment_id, action_space_id;
  uint64_t limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  uint64_t outer_candidate_count, valid_outer_candidate_count;
  uint64_t invalid_outer_candidate_count, inner_candidate_count;
  uint64_t valid_ordered_pair_count, invalid_ordered_pair_count;
  uint64_t tied_best_pair_count;
  double original_global_maximum_constraint_ratio;
  double selected_intermediate_global_maximum_constraint_ratio;
  double selected_final_global_maximum_constraint_ratio;
  double selected_net_two_step_reduction;
  wm_live_depth_two_split_choice first_split, second_split;
  wm_live_adaptive_state_partition_joint_result results[WM_MAX_DYNAMICS_BODIES];
  wm_actuator_exposure_state next_exposures[WM_MAX_DYNAMICS_BODIES];
  wm_live_adaptive_state_partition_leaf_result
      leaves[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES];
  uint32_t optimality_beyond_depth_two_proven, universal_policy_dominance_proven;
  uint32_t exact_convergence_proven, exact_reachable_set_proven;
  uint32_t real_world_containment_proven, calibration_valid;
  uint32_t continuous_feedback_proven, collision_free, runtime_active;
  uint32_t controller_authorized, policy_authorized, hardware_approved;
  uint32_t safety_authorized, deployment_authorized, execution_authorized;
} wm_live_depth_two_split_lookahead_certificate;

typedef struct wm_live_depth_two_split_lookahead_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, stop_reason, initial_leaf_count, achieved_leaf_count;
  uint32_t depth_two_search_triggered, pair_applied;
  uint32_t depth_two_finite_midpoint_selection_optimal, execution_authorized;
  uint64_t evaluation_id, outer_candidate_count, inner_candidate_count;
  uint64_t valid_ordered_pair_count, invalid_ordered_pair_count;
  double original_global_maximum_constraint_ratio;
  double selected_final_global_maximum_constraint_ratio;
  double selected_net_two_step_reduction;
} wm_live_depth_two_split_lookahead_summary;

WM_KIN_API uint32_t wm_evaluate_live_depth_two_split_lookahead(
    const wm_live_depth_two_split_lookahead_request *,
    wm_live_depth_two_split_lookahead_certificate *,
    wm_live_depth_two_split_lookahead_summary *);

#ifdef __cplusplus
}
#endif
#endif
