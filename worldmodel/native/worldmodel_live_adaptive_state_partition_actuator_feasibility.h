#ifndef WORLDMODEL_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_FEASIBILITY_H
#define WORLDMODEL_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_FEASIBILITY_H

#include "worldmodel_live_arbitrary_state_cell_interval_dynamics.h"
#include "worldmodel_live_partitioned_state_actuator_feasibility.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_ABI_VERSION UINT32_C(218)
#define WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_EVALUATED UINT32_C(1)
#define WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES UINT32_C(64)
#define WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_BUDGET UINT32_C(1)
#define WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_UNSPLITTABLE UINT32_C(2)
#define WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_ZERO_CONTRIBUTION UINT32_C(3)

typedef struct wm_live_adaptive_state_partition_leaf_result {
  uint32_t struct_size, abi_version, leaf_index, split_depth;
  uint32_t active_joint_count, robust_actuator_feasible, limiting_constraint;
  uint32_t reserved0;
  uint64_t leaf_id, parent_leaf_id, limiting_actuator_id, limiting_joint_id;
  double maximum_constraint_ratio;
  double position_lower[WM_MAX_DYNAMICS_BODIES];
  double position_upper[WM_MAX_DYNAMICS_BODIES];
  double velocity_lower[WM_MAX_DYNAMICS_BODIES];
  double velocity_upper[WM_MAX_DYNAMICS_BODIES];
  double acceleration_lower[WM_MAX_DYNAMICS_BODIES];
  double acceleration_upper[WM_MAX_DYNAMICS_BODIES];
  double effort_lower[WM_MAX_DYNAMICS_BODIES];
  double effort_upper[WM_MAX_DYNAMICS_BODIES];
} wm_live_adaptive_state_partition_leaf_result;

typedef struct wm_live_adaptive_state_partition_joint_result {
  uint32_t struct_size, abi_version, result_index, body_index;
  uint32_t joint_type, dimension_kind, robust_actuator_feasible;
  uint32_t limiting_constraint;
  uint64_t actuator_id, body_id, joint_id, limiting_leaf_id;
  double maximum_constraint_ratio;
  double limiting_joint_effort, limiting_joint_velocity;
  double next_peak_exposure_s;
} wm_live_adaptive_state_partition_joint_result;

typedef struct wm_live_adaptive_state_partition_actuator_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t requested_leaf_budget, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_baseline_partition_identity;
  const wm_live_partitioned_state_actuator_request *baseline_partition_request;
  const wm_live_partitioned_state_actuator_certificate *baseline_partition_certificate;
} wm_live_adaptive_state_partition_actuator_request;

typedef struct wm_live_adaptive_state_partition_actuator_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, requested_leaf_budget, achieved_leaf_count, stop_reason;
  uint32_t split_count, maximum_split_depth, active_joint_count;
  uint32_t robust_actuator_feasible, baseline_robust_actuator_feasible;
  uint32_t baseline_partition_reproduced, arbitrary_cell_dynamics_replayed;
  uint32_t shared_actuator_kernel_used, cover_complete, leaves_inside_source;
  uint32_t repeated_non_nominal_splitting_supported, midpoint_partition;
  uint32_t same_leaf_actuator_evaluated, outward_rounding_applied;
  uint32_t exposure_updated_once, partition_bound_nonworsening;
  uint32_t finite_partition_correlation_recovered;
  uint32_t full_effort_velocity_correlation_preserved;
  uint32_t exact_reachable_set_proven, physical_parameter_set_proven;
  uint32_t real_state_parameter_containment_proven, statistical_coverage_proven;
  uint32_t calibration_valid, continuous_feedback_proven, collision_free;
  uint32_t runtime_active, controller_authorized, policy_authorized;
  uint32_t hardware_approved, safety_authorized, deployment_authorized;
  uint32_t execution_authorized, proposal_only, limiting_constraint, reserved0;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t baseline_partition_identity, baseline_partition_id;
  uint64_t witness_id, state_intervals_id, parameter_interval_id, registry_id;
  uint64_t model_id, embodiment_id, action_space_id;
  uint64_t limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  double baseline_maximum_constraint_ratio, maximum_constraint_ratio;
  wm_live_adaptive_state_partition_joint_result results[WM_MAX_DYNAMICS_BODIES];
  wm_actuator_exposure_state next_exposures[WM_MAX_DYNAMICS_BODIES];
  wm_live_adaptive_state_partition_leaf_result
      leaves[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES];
} wm_live_adaptive_state_partition_actuator_certificate;

typedef struct wm_live_adaptive_state_partition_actuator_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, requested_leaf_budget, achieved_leaf_count, split_count;
  uint32_t maximum_split_depth, active_joint_count, robust_actuator_feasible;
  uint32_t cover_complete, repeated_non_nominal_splitting_supported;
  uint32_t partition_bound_nonworsening, execution_authorized;
  uint32_t limiting_constraint, reserved0, reserved1, reserved2;
  uint64_t evaluation_id, baseline_partition_id, witness_id, state_intervals_id;
  uint64_t registry_id, limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  double baseline_maximum_constraint_ratio, maximum_constraint_ratio;
} wm_live_adaptive_state_partition_actuator_summary;

WM_KIN_API uint32_t wm_evaluate_live_adaptive_state_partition_actuator_feasibility(
    const wm_live_adaptive_state_partition_actuator_request *,
    wm_live_adaptive_state_partition_actuator_certificate *,
    wm_live_adaptive_state_partition_actuator_summary *);

#ifdef __cplusplus
}
#endif
#endif
