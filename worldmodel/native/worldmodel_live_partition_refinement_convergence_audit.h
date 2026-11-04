#ifndef WORLDMODEL_LIVE_PARTITION_REFINEMENT_CONVERGENCE_AUDIT_H
#define WORLDMODEL_LIVE_PARTITION_REFINEMENT_CONVERGENCE_AUDIT_H

#include "worldmodel_live_adaptive_state_partition_actuator_feasibility.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_PARTITION_REFINEMENT_CONVERGENCE_ABI_VERSION UINT32_C(219)
#define WM_LIVE_PARTITION_REFINEMENT_CONVERGENCE_EVALUATED UINT32_C(1)
#define WM_LIVE_PARTITION_REFINEMENT_CONVERGENCE_MAX_STEPS UINT32_C(16)

typedef struct wm_live_partition_refinement_convergence_step {
  uint32_t struct_size, abi_version, step_index, requested_leaf_budget;
  uint32_t achieved_leaf_count, maximum_split_depth, robust_actuator_feasible;
  uint32_t stop_reason;
  uint32_t limiting_constraint, monotone_from_previous, verdict_stable_from_previous;
  uint32_t within_declared_tolerance;
  uint64_t certificate_id, limiting_leaf_id, limiting_actuator_id, limiting_joint_id;
  double maximum_constraint_ratio, absolute_improvement, relative_improvement;
  double effective_tolerance;
} wm_live_partition_refinement_convergence_step;

typedef struct wm_live_partition_refinement_convergence_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t step_count, required_consecutive_tolerance_steps;
  uint32_t reserved0, reserved1;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  double absolute_tolerance, relative_tolerance;
  const wm_live_adaptive_state_partition_actuator_request *step_requests;
  const wm_live_adaptive_state_partition_actuator_certificate *step_certificates;
} wm_live_partition_refinement_convergence_request;

typedef struct wm_live_partition_refinement_convergence_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, step_count, required_consecutive_tolerance_steps;
  uint32_t achieved_consecutive_tolerance_steps;
  uint32_t all_certificates_replayed, common_source_lineage;
  uint32_t nested_deterministic_split_lineage, worst_ratio_monotone;
  uint32_t practical_tolerance_attained, robust_verdict_stable;
  uint32_t stable_feasible, stable_infeasible, one_step_plateau_rejected;
  uint32_t budget_exhaustion_observed, unsplittable_observed;
  uint32_t zero_contribution_observed, tolerance_is_finite_resolution_only;
  uint32_t exact_convergence_proven, exact_reachable_set_proven;
  uint32_t full_correlation_preserved, real_world_containment_proven;
  uint32_t statistical_coverage_proven, calibration_valid;
  uint32_t continuous_feedback_proven, collision_free, runtime_active;
  uint32_t controller_authorized, policy_authorized, hardware_approved;
  uint32_t safety_authorized, deployment_authorized, execution_authorized;
  uint32_t proposal_only, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, evaluation_id, provenance_hash;
  uint64_t baseline_partition_identity, baseline_partition_id;
  uint64_t witness_id, state_intervals_id, parameter_interval_id;
  uint64_t registry_id, model_id, embodiment_id, action_space_id;
  double absolute_tolerance, relative_tolerance;
  double initial_maximum_constraint_ratio, final_maximum_constraint_ratio;
  double total_absolute_improvement, total_relative_improvement;
  wm_live_partition_refinement_convergence_step
      steps[WM_LIVE_PARTITION_REFINEMENT_CONVERGENCE_MAX_STEPS];
} wm_live_partition_refinement_convergence_certificate;

typedef struct wm_live_partition_refinement_convergence_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, step_count, required_consecutive_tolerance_steps;
  uint32_t achieved_consecutive_tolerance_steps;
  uint32_t all_certificates_replayed, nested_deterministic_split_lineage;
  uint32_t worst_ratio_monotone, practical_tolerance_attained;
  uint32_t robust_verdict_stable, stable_feasible, stable_infeasible;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t evaluation_id, baseline_partition_id, witness_id, state_intervals_id;
  uint64_t registry_id, final_limiting_leaf_id, final_limiting_actuator_id;
  uint64_t final_limiting_joint_id;
  double absolute_tolerance, relative_tolerance;
  double initial_maximum_constraint_ratio, final_maximum_constraint_ratio;
  double total_absolute_improvement, total_relative_improvement;
} wm_live_partition_refinement_convergence_summary;

WM_KIN_API uint32_t wm_audit_live_partition_refinement_convergence(
    const wm_live_partition_refinement_convergence_request *,
    wm_live_partition_refinement_convergence_certificate *,
    wm_live_partition_refinement_convergence_summary *);

#ifdef __cplusplus
}
#endif
#endif
