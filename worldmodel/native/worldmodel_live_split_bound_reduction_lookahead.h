#ifndef WORLDMODEL_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_H
#define WORLDMODEL_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_H

#include "worldmodel_live_colimiting_cohort_partition.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_ABI_VERSION UINT32_C(222)
#define WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_EVALUATED UINT32_C(1)
#define WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_STOP_ZERO_REDUCTION UINT32_C(4)
#define WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_MAX_STEPS UINT32_C(63)

typedef struct wm_live_split_bound_reduction_lookahead_step {
  uint32_t struct_size, abi_version, step_index, pre_split_leaf_count;
  uint32_t enumerated_candidate_count, valid_candidate_count;
  uint32_t invalid_candidate_count, tied_best_candidate_count;
  uint32_t selected_leaf_index, selected_joint_index, selected_dimension_kind;
  uint32_t post_split_leaf_count;
  uint64_t selected_parent_leaf_id, selected_coordinate_joint_id;
  uint64_t left_child_leaf_id, right_child_leaf_id;
  double selected_midpoint, pre_split_global_maximum_constraint_ratio;
  double predicted_post_split_global_maximum_constraint_ratio;
  double realized_post_split_global_maximum_constraint_ratio;
  double predicted_bound_reduction, realized_bound_reduction;
  uint32_t prediction_exactly_reproduced, selected_from_tie;
  uint32_t reserved0, reserved1;
} wm_live_split_bound_reduction_lookahead_step;

typedef struct wm_live_split_bound_reduction_lookahead_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t requested_leaf_budget, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_cohort_partition_identity;
  const wm_live_colimiting_cohort_partition_request *cohort_request;
  const wm_live_colimiting_cohort_partition_certificate *cohort_certificate;
} wm_live_split_bound_reduction_lookahead_request;

typedef struct wm_live_split_bound_reduction_lookahead_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, requested_leaf_budget, achieved_leaf_count, stop_reason;
  uint32_t split_count, maximum_split_depth, active_joint_count;
  uint32_t robust_actuator_feasible;
  uint32_t geometry_partition_replayed, convergence_audit_replayed;
  uint32_t guided_partition_replayed, cohort_partition_replayed;
  uint32_t every_midpoint_candidate_enumerated;
  uint32_t unchanged_leaves_in_counterfactual_maximum;
  uint32_t one_step_midpoint_selection_optimal;
  uint32_t predicted_reductions_reproduced;
  uint32_t arbitrary_cell_dynamics_replayed, shared_actuator_kernel_used;
  uint32_t cover_complete, leaves_inside_source, midpoint_partition;
  uint32_t same_leaf_actuator_evaluated, outward_rounding_applied;
  uint32_t exposure_updated_once;
  uint32_t equal_budget_geometry_comparison;
  uint32_t equal_budget_guided_comparison;
  uint32_t equal_budget_cohort_comparison;
  uint32_t multi_step_optimality_proven, universal_policy_dominance_proven;
  uint32_t exact_convergence_proven, exact_reachable_set_proven;
  uint32_t full_correlation_preserved, real_world_containment_proven;
  uint32_t statistical_coverage_proven, calibration_valid;
  uint32_t continuous_feedback_proven, collision_free, runtime_active;
  uint32_t controller_authorized, policy_authorized, hardware_approved;
  uint32_t safety_authorized, deployment_authorized, execution_authorized;
  uint32_t proposal_only, limiting_constraint, reserved0, reserved1;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t cohort_partition_identity, guided_partition_identity;
  uint64_t geometry_partition_identity, convergence_audit_identity;
  uint64_t baseline_partition_id, witness_id, state_intervals_id;
  uint64_t parameter_interval_id, registry_id, model_id;
  uint64_t embodiment_id, action_space_id;
  uint64_t limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  uint64_t total_enumerated_candidates, total_valid_candidates;
  uint64_t total_invalid_candidates, total_tied_best_candidates;
  double geometry_maximum_constraint_ratio;
  double guided_maximum_constraint_ratio;
  double cohort_maximum_constraint_ratio;
  double maximum_constraint_ratio;
  double signed_geometry_improvement, signed_guided_improvement;
  double signed_cohort_improvement;
  wm_live_adaptive_state_partition_joint_result
      results[WM_MAX_DYNAMICS_BODIES];
  wm_actuator_exposure_state next_exposures[WM_MAX_DYNAMICS_BODIES];
  wm_live_adaptive_state_partition_leaf_result
      leaves[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES];
  wm_live_split_bound_reduction_lookahead_step
      steps[WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_MAX_STEPS];
} wm_live_split_bound_reduction_lookahead_certificate;

typedef struct wm_live_split_bound_reduction_lookahead_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, requested_leaf_budget, achieved_leaf_count, split_count;
  uint32_t robust_actuator_feasible, equal_budget_geometry_comparison;
  uint32_t equal_budget_guided_comparison, equal_budget_cohort_comparison;
  uint32_t one_step_midpoint_selection_optimal, cover_complete;
  uint32_t execution_authorized, limiting_constraint, reserved0, reserved1;
  uint64_t evaluation_id, baseline_partition_id, witness_id, state_intervals_id;
  uint64_t registry_id, limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  uint64_t total_enumerated_candidates, total_valid_candidates;
  double geometry_maximum_constraint_ratio;
  double guided_maximum_constraint_ratio;
  double cohort_maximum_constraint_ratio;
  double maximum_constraint_ratio;
} wm_live_split_bound_reduction_lookahead_summary;

WM_KIN_API uint32_t wm_evaluate_live_split_bound_reduction_lookahead(
    const wm_live_split_bound_reduction_lookahead_request *,
    wm_live_split_bound_reduction_lookahead_certificate *,
    wm_live_split_bound_reduction_lookahead_summary *);

#ifdef __cplusplus
}
#endif
#endif
