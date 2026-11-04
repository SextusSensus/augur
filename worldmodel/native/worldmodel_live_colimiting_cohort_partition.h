#ifndef WORLDMODEL_LIVE_COLIMITING_COHORT_PARTITION_H
#define WORLDMODEL_LIVE_COLIMITING_COHORT_PARTITION_H

#include "worldmodel_live_limiting_witness_guided_partition.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_COLIMITING_COHORT_PARTITION_ABI_VERSION UINT32_C(221)
#define WM_LIVE_COLIMITING_COHORT_PARTITION_EVALUATED UINT32_C(1)
#define WM_LIVE_COLIMITING_COHORT_PARTITION_MAX_ROUNDS UINT32_C(63)

typedef struct wm_live_colimiting_cohort_partition_round {
  uint32_t struct_size, abi_version, round_index, pre_round_leaf_count;
  uint32_t cohort_size, completed_member_count, unresolved_member_count;
  uint32_t cohort_round_complete;
  uint32_t first_split_index, split_count, post_round_leaf_count;
  uint32_t limiting_witness_changed;
  uint64_t pre_round_limiting_leaf_id, pre_round_limiting_actuator_id;
  uint64_t pre_round_limiting_joint_id, post_round_limiting_leaf_id;
  uint64_t post_round_limiting_actuator_id, post_round_limiting_joint_id;
  double pre_round_global_maximum_constraint_ratio;
  double cohort_eight_ulp_lower_boundary;
  double post_round_global_maximum_constraint_ratio;
} wm_live_colimiting_cohort_partition_round;

typedef struct wm_live_colimiting_cohort_partition_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t requested_leaf_budget, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_guided_partition_identity;
  const wm_live_limiting_witness_guided_partition_request *guided_request;
  const wm_live_limiting_witness_guided_partition_certificate *guided_certificate;
} wm_live_colimiting_cohort_partition_request;

typedef struct wm_live_colimiting_cohort_partition_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, requested_leaf_budget, achieved_leaf_count, stop_reason;
  uint32_t split_count, cohort_round_count, maximum_split_depth;
  uint32_t active_joint_count;
  uint32_t robust_actuator_feasible, guided_robust_actuator_feasible;
  uint32_t geometry_partition_replayed, convergence_audit_replayed;
  uint32_t guided_partition_replayed, eight_ulp_cohort_rule_applied;
  uint32_t deterministic_cohort_order_applied, complete_cohort_rounds;
  uint32_t incomplete_cohort_rounds, arbitrary_cell_dynamics_replayed;
  uint32_t shared_actuator_kernel_used, cover_complete, leaves_inside_source;
  uint32_t midpoint_partition, same_leaf_actuator_evaluated;
  uint32_t outward_rounding_applied, exposure_updated_once;
  uint32_t equal_budget_geometry_comparison;
  uint32_t equal_budget_guided_comparison;
  uint32_t universal_policy_dominance_proven, optimal_partition_proven;
  uint32_t exact_convergence_proven, exact_reachable_set_proven;
  uint32_t full_correlation_preserved, real_world_containment_proven;
  uint32_t statistical_coverage_proven, calibration_valid;
  uint32_t continuous_feedback_proven, collision_free, runtime_active;
  uint32_t controller_authorized, policy_authorized, hardware_approved;
  uint32_t safety_authorized, deployment_authorized, execution_authorized;
  uint32_t proposal_only, limiting_constraint, reserved0, reserved1;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t guided_partition_identity, geometry_partition_identity;
  uint64_t convergence_audit_identity, baseline_partition_id, witness_id;
  uint64_t state_intervals_id, parameter_interval_id, registry_id;
  uint64_t model_id, embodiment_id, action_space_id;
  uint64_t limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  double geometry_maximum_constraint_ratio;
  double guided_maximum_constraint_ratio;
  double maximum_constraint_ratio;
  double signed_geometry_improvement, signed_guided_improvement;
  wm_live_adaptive_state_partition_joint_result
      results[WM_MAX_DYNAMICS_BODIES];
  wm_actuator_exposure_state next_exposures[WM_MAX_DYNAMICS_BODIES];
  wm_live_adaptive_state_partition_leaf_result
      leaves[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES];
  wm_live_limiting_witness_guided_partition_split
      splits[WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_MAX_SPLITS];
  wm_live_colimiting_cohort_partition_round
      rounds[WM_LIVE_COLIMITING_COHORT_PARTITION_MAX_ROUNDS];
} wm_live_colimiting_cohort_partition_certificate;

typedef struct wm_live_colimiting_cohort_partition_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, requested_leaf_budget, achieved_leaf_count, split_count;
  uint32_t cohort_round_count, complete_cohort_rounds, incomplete_cohort_rounds;
  uint32_t robust_actuator_feasible, equal_budget_geometry_comparison;
  uint32_t equal_budget_guided_comparison, cover_complete, execution_authorized;
  uint32_t limiting_constraint, reserved0, reserved1, reserved2;
  uint64_t evaluation_id, baseline_partition_id, witness_id, state_intervals_id;
  uint64_t registry_id, limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  double geometry_maximum_constraint_ratio;
  double guided_maximum_constraint_ratio;
  double maximum_constraint_ratio;
  double signed_geometry_improvement, signed_guided_improvement;
} wm_live_colimiting_cohort_partition_summary;

WM_KIN_API uint32_t wm_evaluate_live_colimiting_cohort_partition(
    const wm_live_colimiting_cohort_partition_request *,
    wm_live_colimiting_cohort_partition_certificate *,
    wm_live_colimiting_cohort_partition_summary *);

#ifdef __cplusplus
}
#endif
#endif
