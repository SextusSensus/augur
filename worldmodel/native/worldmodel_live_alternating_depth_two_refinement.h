#ifndef WORLDMODEL_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_H
#define WORLDMODEL_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_H

#include "worldmodel_live_depth_two_split_lookahead.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_ABI_VERSION UINT32_C(224)
#define WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVALUATED UINT32_C(1)
#define WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_BUDGET UINT32_C(1)
#define WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_UNSPLITTABLE UINT32_C(2)
#define WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_JOINT_PLATEAU UINT32_C(3)
#define WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_MAX_EVENTS UINT32_C(63)

#define WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVENT_GREEDY UINT32_C(1)
#define WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVENT_DEPTH_TWO UINT32_C(2)
#define WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVENT_PLATEAU UINT32_C(3)

typedef struct wm_live_alternating_depth_two_refinement_event {
  uint32_t struct_size, abi_version, event_index, event_kind;
  uint32_t pre_event_leaf_count, post_event_leaf_count;
  uint32_t one_step_enumerated_count, one_step_valid_count;
  uint32_t one_step_invalid_count, one_step_tied_best_count;
  uint64_t depth_two_outer_count, depth_two_inner_count;
  uint64_t depth_two_valid_pair_count, depth_two_invalid_pair_count;
  uint64_t depth_two_tied_best_pair_count;
  double pre_event_global_maximum_constraint_ratio;
  double intermediate_global_maximum_constraint_ratio;
  double predicted_post_event_global_maximum_constraint_ratio;
  double realized_post_event_global_maximum_constraint_ratio;
  double predicted_net_reduction, realized_net_reduction;
  wm_live_depth_two_split_choice first_split, second_split;
  uint32_t prediction_exactly_reproduced, complete_search;
  uint32_t reserved0, reserved1;
} wm_live_alternating_depth_two_refinement_event;

typedef struct wm_live_alternating_depth_two_refinement_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t requested_leaf_budget, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_depth_two_lookahead_identity;
  const wm_live_depth_two_split_lookahead_request *depth_two_request;
  const wm_live_depth_two_split_lookahead_certificate *depth_two_certificate;
} wm_live_alternating_depth_two_refinement_request;

typedef struct wm_live_alternating_depth_two_refinement_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, requested_leaf_budget, initial_leaf_count, achieved_leaf_count;
  uint32_t stop_reason, event_count, greedy_event_count, depth_two_event_count;
  uint32_t plateau_event_count, active_joint_count, robust_actuator_feasible;
  uint32_t depth_two_lookahead_replayed, starts_from_realized_partition;
  uint32_t fresh_evaluation_after_every_event, stale_bounds_reused;
  uint32_t every_one_step_candidate_enumerated;
  uint32_t every_triggered_ordered_pair_enumerated;
  uint32_t unchanged_leaves_in_counterfactual_maxima;
  uint32_t predictions_exactly_reproduced, joint_plateau_verified;
  uint32_t cover_complete, leaves_inside_source, midpoint_partition;
  uint32_t proposal_only, limiting_constraint, reserved0, reserved1;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t depth_two_lookahead_identity, baseline_partition_id, witness_id;
  uint64_t state_intervals_id, parameter_interval_id, registry_id;
  uint64_t model_id, embodiment_id, action_space_id;
  uint64_t limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  uint64_t total_one_step_enumerated, total_one_step_valid;
  uint64_t total_one_step_invalid, total_depth_two_outer;
  uint64_t total_depth_two_inner, total_valid_ordered_pairs;
  uint64_t total_invalid_ordered_pairs;
  double initial_global_maximum_constraint_ratio;
  double maximum_constraint_ratio, total_realized_reduction;
  wm_live_adaptive_state_partition_joint_result results[WM_MAX_DYNAMICS_BODIES];
  wm_actuator_exposure_state next_exposures[WM_MAX_DYNAMICS_BODIES];
  wm_live_adaptive_state_partition_leaf_result
      leaves[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES];
  wm_live_alternating_depth_two_refinement_event
      events[WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_MAX_EVENTS];
  uint32_t optimality_beyond_registered_horizons_proven;
  uint32_t universal_policy_dominance_proven, exact_convergence_proven;
  uint32_t exact_reachable_set_proven, real_world_containment_proven;
  uint32_t calibration_valid, continuous_feedback_proven, collision_free;
  uint32_t runtime_active, controller_authorized, policy_authorized;
  uint32_t hardware_approved, safety_authorized, deployment_authorized;
  uint32_t execution_authorized;
} wm_live_alternating_depth_two_refinement_certificate;

typedef struct wm_live_alternating_depth_two_refinement_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, stop_reason, initial_leaf_count, achieved_leaf_count;
  uint32_t event_count, greedy_event_count, depth_two_event_count;
  uint32_t joint_plateau_verified, execution_authorized;
  uint64_t evaluation_id, total_one_step_enumerated;
  uint64_t total_depth_two_inner, total_valid_ordered_pairs;
  double initial_global_maximum_constraint_ratio;
  double maximum_constraint_ratio, total_realized_reduction;
} wm_live_alternating_depth_two_refinement_summary;

WM_KIN_API uint32_t wm_evaluate_live_alternating_depth_two_refinement(
    const wm_live_alternating_depth_two_refinement_request *,
    wm_live_alternating_depth_two_refinement_certificate *,
    wm_live_alternating_depth_two_refinement_summary *);

#ifdef __cplusplus
}
#endif
#endif
