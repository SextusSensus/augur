#ifndef WORLDMODEL_LIVE_PARTITIONED_STATE_ACTUATOR_FEASIBILITY_H
#define WORLDMODEL_LIVE_PARTITIONED_STATE_ACTUATOR_FEASIBILITY_H

#include "worldmodel_live_affine_acceleration_witness.h"
#include "worldmodel_live_combined_interval_actuator_feasibility.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_PARTITIONED_STATE_ACTUATOR_ABI_VERSION UINT32_C(216)
#define WM_LIVE_PARTITIONED_STATE_ACTUATOR_EVALUATED UINT32_C(1)
#define WM_LIVE_PARTITIONED_STATE_ACTUATOR_MAX_CELLS UINT32_C(64)
#define WM_LIVE_PARTITIONED_STATE_ACTUATOR_STOP_BUDGET UINT32_C(1)
#define WM_LIVE_PARTITIONED_STATE_ACTUATOR_STOP_UNSPLITTABLE UINT32_C(2)

typedef struct wm_live_partitioned_state_cell_result {
  uint32_t struct_size, abi_version, cell_index, split_depth;
  uint32_t active_joint_count, robust_actuator_feasible, limiting_constraint;
  uint32_t reserved0;
  uint64_t cell_id, limiting_actuator_id, limiting_joint_id;
  double maximum_constraint_ratio;
  double position_lower[WM_MAX_DYNAMICS_BODIES];
  double position_upper[WM_MAX_DYNAMICS_BODIES];
  double velocity_lower[WM_MAX_DYNAMICS_BODIES];
  double velocity_upper[WM_MAX_DYNAMICS_BODIES];
  double acceleration_lower[WM_MAX_DYNAMICS_BODIES];
  double acceleration_upper[WM_MAX_DYNAMICS_BODIES];
  double effort_lower[WM_MAX_DYNAMICS_BODIES];
  double effort_upper[WM_MAX_DYNAMICS_BODIES];
} wm_live_partitioned_state_cell_result;

typedef struct wm_live_partitioned_state_actuator_joint_result {
  uint32_t struct_size, abi_version, result_index, body_index;
  uint32_t joint_type, dimension_kind, robust_actuator_feasible;
  uint32_t limiting_constraint;
  uint64_t actuator_id, body_id, joint_id, limiting_cell_id;
  double maximum_constraint_ratio;
  double limiting_joint_effort, limiting_joint_velocity;
  double next_peak_exposure_s;
} wm_live_partitioned_state_actuator_joint_result;

typedef struct wm_live_partitioned_state_actuator_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t requested_cell_budget, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t expected_baseline_certificate_identity;
  uint64_t expected_witness_identity;
  const wm_live_combined_interval_actuator_request *baseline_request;
  const wm_live_combined_interval_actuator_certificate *baseline_certificate;
  const wm_live_affine_acceleration_witness_certificate *witnesses;
  double position_scales[WM_MAX_DYNAMICS_BODIES];
  double velocity_scales[WM_MAX_DYNAMICS_BODIES];
} wm_live_partitioned_state_actuator_request;

typedef struct wm_live_partitioned_state_actuator_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, requested_cell_budget, achieved_cell_count, stop_reason;
  uint32_t split_count, active_joint_count, robust_actuator_feasible;
  uint32_t baseline_robust_actuator_feasible;
  uint32_t baseline_reproduced, affine_laws_revalidated, cover_complete;
  uint32_t cells_inside_source, nominal_star_partition, cell_dynamics_replayed;
  uint32_t same_cell_actuator_evaluated, outward_rounding_applied;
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
  uint64_t baseline_certificate_identity;
  uint64_t witness_identity, witness_id, state_intervals_id;
  uint64_t parameter_interval_id, registry_id, model_id, embodiment_id;
  uint64_t action_space_id, limiting_cell_id, limiting_actuator_id;
  uint64_t limiting_joint_id;
  double baseline_maximum_constraint_ratio, maximum_constraint_ratio;
  wm_live_partitioned_state_actuator_joint_result
      results[WM_MAX_DYNAMICS_BODIES];
  wm_actuator_exposure_state next_exposures[WM_MAX_DYNAMICS_BODIES];
  wm_live_partitioned_state_cell_result
      cells[WM_LIVE_PARTITIONED_STATE_ACTUATOR_MAX_CELLS];
} wm_live_partitioned_state_actuator_certificate;

typedef struct wm_live_partitioned_state_actuator_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, requested_cell_budget, achieved_cell_count, split_count;
  uint32_t active_joint_count, robust_actuator_feasible, cover_complete;
  uint32_t nominal_star_partition, partition_bound_nonworsening;
  uint32_t finite_partition_correlation_recovered;
  uint32_t full_effort_velocity_correlation_preserved, execution_authorized;
  uint32_t limiting_constraint, reserved0, reserved1, reserved2;
  uint64_t evaluation_id, witness_id, state_intervals_id, registry_id;
  uint64_t limiting_cell_id, limiting_actuator_id, limiting_joint_id;
  double baseline_maximum_constraint_ratio, maximum_constraint_ratio;
} wm_live_partitioned_state_actuator_summary;

WM_KIN_API uint32_t wm_evaluate_live_partitioned_state_actuator_feasibility(
    const wm_live_partitioned_state_actuator_request *,
    wm_live_partitioned_state_actuator_certificate *,
    wm_live_partitioned_state_actuator_summary *);

#ifdef __cplusplus
}
#endif
#endif
