#ifndef WORLDMODEL_OBSERVED_RECEDING_HORIZON_FEEDBACK_H
#define WORLDMODEL_OBSERVED_RECEDING_HORIZON_FEEDBACK_H

#include "worldmodel_goal_conditioned_minimax_action.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_OBSERVED_RECEDING_HORIZON_FEEDBACK_ABI_VERSION UINT32_C(230)

#define WM_FEEDBACK_DECISION_GOAL_REACHED UINT32_C(1)
#define WM_FEEDBACK_DECISION_PROGRESS_REPLAN UINT32_C(2)
#define WM_FEEDBACK_DECISION_NO_PROGRESS_REPLAN UINT32_C(3)
#define WM_FEEDBACK_DECISION_DIVERGED_REPLAN UINT32_C(4)
#define WM_FEEDBACK_DECISION_ABSTAINED UINT32_C(5)

#define WM_FEEDBACK_ABSTAIN_ACTION_UNOBSERVED UINT32_C(1)
#define WM_FEEDBACK_ABSTAIN_TARGET_UNOBSERVED UINT32_C(2)

typedef struct wm_receding_horizon_action_outcome_evidence {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t source_kind, attempted, measured, completed;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, outcome_id, provenance_hash;
  uint64_t proposed_action_identity, observed_action_identity;
  uint64_t interval_start_tick, interval_end_tick;
  const wm_observed_transition_action *observed_action;
} wm_receding_horizon_action_outcome_evidence;

typedef struct wm_observed_receding_horizon_feedback_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, feedback_id, provenance_hash, sealing_identity;
  uint64_t expected_goal_identity, expected_proposal_identity;
  uint64_t expected_prior_memory_identity, expected_next_memory_identity;
  uint64_t expected_outcome_identity;
  double minimum_progress_m;
  const wm_physical_goal_specification *goal;
  const wm_goal_conditioned_minimax_action_certificate *proposal;
  const wm_persistent_world_memory_certificate *prior_memory;
  const wm_persistent_world_memory_certificate *next_memory;
  const wm_receding_horizon_action_outcome_evidence *outcome;
} wm_observed_receding_horizon_feedback_request;

typedef struct wm_observed_receding_horizon_feedback_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t decision, abstained, abstention_reason, revision;
  uint32_t goal_valid, proposal_lineage_valid, prior_memory_lineage_valid;
  uint32_t next_memory_lineage_valid;
  uint32_t temporal_order_valid, action_schema_match, target_freshly_observed;
  uint32_t action_attempt_reported, action_measurement_reported;
  uint32_t action_completion_reported, replan_required, goal_within_tolerance;
  uint32_t observed_progress, observed_divergence;
  uint32_t producer_authenticity_proven, physical_execution_proven;
  uint32_t causal_attribution_proven, closed_loop_convergence_proven;
  uint32_t task_success_proven, policy_authorized, controller_authorized;
  uint32_t collision_free, safety_authorized, hardware_approved;
  uint32_t deployment_authorized, runtime_active, execution_authorized;
  uint32_t reserved0;
  uint64_t evidence_hash, feedback_id, provenance_hash;
  uint64_t goal_identity, goal_id, proposal_identity, proposal_id;
  uint64_t prior_memory_identity, next_memory_identity;
  uint64_t prior_world_id, next_world_id, selected_action_id;
  uint64_t observed_action_identity, observed_action_id, outcome_identity;
  uint64_t prior_tick, next_tick, input_content_identity;
  wm_unified_interval before_goal_distance_m;
  wm_unified_interval after_goal_distance_m;
  wm_unified_interval observed_progress_m;
} wm_observed_receding_horizon_feedback_certificate;

typedef struct wm_observed_receding_horizon_feedback_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t decision, abstained, abstention_reason, proposal_only;
  uint32_t replan_required, goal_within_tolerance, observed_progress;
  uint32_t observed_divergence, execution_authorized;
  uint64_t feedback_id, goal_id, selected_action_id;
  uint64_t prior_world_id, next_world_id, prior_tick, next_tick;
  wm_unified_interval before_goal_distance_m;
  wm_unified_interval after_goal_distance_m;
  wm_unified_interval observed_progress_m;
} wm_observed_receding_horizon_feedback_summary;

WM_KIN_API uint32_t wm_evaluate_observed_receding_horizon_feedback(
    const wm_observed_receding_horizon_feedback_request *,
    wm_observed_receding_horizon_feedback_certificate *,
    wm_observed_receding_horizon_feedback_summary *);

#ifdef __cplusplus
}
#endif
#endif

