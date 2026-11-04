#ifndef WORLDMODEL_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_H
#define WORLDMODEL_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_H

#include "worldmodel_live_partition_refinement_convergence_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_ABI_VERSION UINT32_C(220)
#define WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_EVALUATED UINT32_C(1)
#define WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_DIMENSION_POSITION UINT32_C(1)
#define WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_DIMENSION_VELOCITY UINT32_C(2)
#define WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_EQUAL UINT32_C(1)
#define WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_IMPROVED UINT32_C(2)
#define WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_REGRESSED UINT32_C(3)
#define WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_MAX_SPLITS UINT32_C(63)

typedef struct wm_live_limiting_witness_guided_partition_split {
  uint32_t struct_size, abi_version, split_index, pre_split_leaf_count;
  uint32_t selected_leaf_index, selected_joint_index, selected_dimension_kind;
  uint32_t post_split_leaf_count;
  uint64_t selected_parent_leaf_id, selected_limiting_actuator_id;
  uint64_t selected_limiting_joint_id, selected_coordinate_joint_id;
  uint64_t left_child_leaf_id, right_child_leaf_id;
  double selected_leaf_maximum_constraint_ratio;
  double selected_coordinate_scaled_width, split_midpoint;
  double pre_split_global_maximum_constraint_ratio;
  double post_split_global_maximum_constraint_ratio;
} wm_live_limiting_witness_guided_partition_split;

typedef struct wm_live_limiting_witness_guided_partition_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t requested_leaf_budget, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_geometry_partition_identity;
  uint64_t expected_convergence_audit_identity;
  const wm_live_adaptive_state_partition_actuator_request *geometry_request;
  const wm_live_adaptive_state_partition_actuator_certificate *geometry_certificate;
  const wm_live_partition_refinement_convergence_request *convergence_request;
  const wm_live_partition_refinement_convergence_certificate *convergence_certificate;
} wm_live_limiting_witness_guided_partition_request;

typedef struct wm_live_limiting_witness_guided_partition_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, requested_leaf_budget, achieved_leaf_count, stop_reason;
  uint32_t split_count, maximum_split_depth, active_joint_count;
  uint32_t robust_actuator_feasible, geometry_robust_actuator_feasible;
  uint32_t geometry_partition_replayed, convergence_audit_replayed;
  uint32_t limiting_witness_best_first, deterministic_tie_order_applied;
  uint32_t arbitrary_cell_dynamics_replayed, shared_actuator_kernel_used;
  uint32_t cover_complete, leaves_inside_source, midpoint_partition;
  uint32_t same_leaf_actuator_evaluated, outward_rounding_applied;
  uint32_t exposure_updated_once, equal_budget_comparison;
  uint32_t universal_policy_dominance_proven, optimal_partition_proven;
  uint32_t exact_convergence_proven, exact_reachable_set_proven;
  uint32_t full_correlation_preserved, real_world_containment_proven;
  uint32_t statistical_coverage_proven, calibration_valid;
  uint32_t continuous_feedback_proven, collision_free, runtime_active;
  uint32_t controller_authorized, policy_authorized, hardware_approved;
  uint32_t safety_authorized, deployment_authorized, execution_authorized;
  uint32_t proposal_only, limiting_constraint, reserved0, reserved1;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t geometry_partition_identity, convergence_audit_identity;
  uint64_t baseline_partition_id, witness_id, state_intervals_id;
  uint64_t parameter_interval_id, registry_id, model_id;
  uint64_t embodiment_id, action_space_id;
  uint64_t limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  double geometry_maximum_constraint_ratio, maximum_constraint_ratio;
  double signed_equal_budget_improvement;
  wm_live_adaptive_state_partition_joint_result
      results[WM_MAX_DYNAMICS_BODIES];
  wm_actuator_exposure_state next_exposures[WM_MAX_DYNAMICS_BODIES];
  wm_live_adaptive_state_partition_leaf_result
      leaves[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES];
  wm_live_limiting_witness_guided_partition_split
      splits[WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_MAX_SPLITS];
} wm_live_limiting_witness_guided_partition_certificate;

typedef struct wm_live_limiting_witness_guided_partition_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, requested_leaf_budget, achieved_leaf_count, split_count;
  uint32_t maximum_split_depth, active_joint_count, robust_actuator_feasible;
  uint32_t equal_budget_comparison, cover_complete, execution_authorized;
  uint32_t limiting_constraint, reserved0, reserved1, reserved2;
  uint64_t evaluation_id, baseline_partition_id, witness_id, state_intervals_id;
  uint64_t registry_id, limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  double geometry_maximum_constraint_ratio, maximum_constraint_ratio;
  double signed_equal_budget_improvement;
} wm_live_limiting_witness_guided_partition_summary;

WM_KIN_API uint32_t wm_evaluate_live_limiting_witness_guided_partition(
    const wm_live_limiting_witness_guided_partition_request *,
    wm_live_limiting_witness_guided_partition_certificate *,
    wm_live_limiting_witness_guided_partition_summary *);

#ifdef __cplusplus
}
#endif
#endif
