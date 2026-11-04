#ifndef WORLDMODEL_EXACT_FINITE_SCENARIO_MINIMAX_ACTION_WITNESS_H
#define WORLDMODEL_EXACT_FINITE_SCENARIO_MINIMAX_ACTION_WITNESS_H

#include "worldmodel_current_time_persistence_qualified_action_join.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_EXACT_FINITE_SCENARIO_MINIMAX_ACTION_WITNESS_ABI_VERSION UINT32_C(149)
#define WM_EXACT_MINIMAX_WITNESS_COMPLETE UINT32_C(1)
#define WM_MAX_MINIMAX_CANDIDATES UINT32_C(16)
#define WM_MAX_MINIMAX_SCENARIOS UINT32_C(32)
#define WM_EXACT_MINIMAX_WITNESSED UINT32_C(1)
#define WM_EXACT_MINIMAX_ABSTAINED UINT32_C(2)
#define WM_EXACT_MINIMAX_ABSTAIN_OTHER_CANDIDATE UINT32_C(1)
#define WM_EXACT_MINIMAX_ABSTAIN_NONUNIQUE UINT32_C(2)
#define WM_EXACT_MINIMAX_ABSTAIN_UPSTREAM_UNAVAILABLE UINT32_C(3)

typedef struct wm_exact_finite_scenario_loss_matrix {
  uint32_t struct_size, abi_version, proposal_only, matrix_revision;
  uint32_t candidate_count, scenario_count, reserved0, reserved1;
  uint64_t matrix_evidence_hash, matrix_id, matrix_provenance_hash, cost_semantics_id;
  uint64_t candidate_ids[WM_MAX_MINIMAX_CANDIDATES];
  uint64_t scenario_ids[WM_MAX_MINIMAX_SCENARIOS];
  int64_t loss_numerators[WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS];
  uint64_t loss_denominators[WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS];
} wm_exact_finite_scenario_loss_matrix;

typedef struct wm_exact_finite_scenario_minimax_action_witness_request {
  uint32_t struct_size, abi_version, proposal_only, witness_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t witness_evidence_hash, witness_id, witness_provenance_hash;
  uint64_t expected_current_action_identity, expected_matrix_identity;
  const wm_current_time_persistence_qualified_action_join_certificate* current_action;
  const wm_current_time_persistence_qualified_action_join_summary* current_action_summary;
  const wm_exact_finite_scenario_loss_matrix* matrix;
} wm_exact_finite_scenario_minimax_action_witness_request;

typedef struct wm_exact_finite_scenario_minimax_action_witness_certificate {
  uint32_t struct_size, abi_version, accepted, status, witnessed, abstained;
  uint32_t witness_revision, abstention_reason, candidate_count, scenario_count;
  uint32_t current_candidate_present, exact_rational_comparison;
  uint32_t minimax_tie_count, control_mode, channel_count, reserved0;
  uint32_t finite_set_minimax_proven, scenario_completeness_proven;
  uint32_t loss_model_truth_proven, adversary_realizability_proven;
  uint32_t global_action_optimality_proven, safety_proven, reserved1;
  uint64_t witness_evidence_hash, witness_id, witness_provenance_hash;
  uint64_t current_action_identity, current_action_join_id, matrix_identity, matrix_id;
  uint64_t cost_semantics_id, current_candidate_id, minimax_candidate_id;
  int64_t minimax_worst_loss_numerator;
  uint64_t minimax_worst_loss_denominator, minimax_worst_scenario_id;
  uint64_t candidate_ids[WM_MAX_MINIMAX_CANDIDATES];
  int64_t candidate_worst_loss_numerators[WM_MAX_MINIMAX_CANDIDATES];
  uint64_t candidate_worst_loss_denominators[WM_MAX_MINIMAX_CANDIDATES];
  uint64_t candidate_worst_scenario_ids[WM_MAX_MINIMAX_CANDIDATES];
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_exact_finite_scenario_minimax_action_witness_certificate;

typedef struct wm_exact_finite_scenario_minimax_action_witness_summary {
  uint32_t struct_size, abi_version, status, accepted, witnessed, abstained;
  uint32_t proposal_only, abstention_reason, candidate_count, scenario_count;
  uint32_t minimax_tie_count, control_mode, channel_count;
  uint32_t finite_set_minimax_proven, scenario_completeness_proven;
  uint32_t loss_model_truth_proven, adversary_realizability_proven;
  uint32_t global_action_optimality_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t witness_id, current_action_join_id, matrix_id;
  uint64_t current_candidate_id, minimax_candidate_id, minimax_worst_scenario_id;
  int64_t minimax_worst_loss_numerator;
  uint64_t minimax_worst_loss_denominator;
} wm_exact_finite_scenario_minimax_action_witness_summary;

WM_KIN_API uint32_t wm_witness_exact_finite_scenario_minimax_action(
    const wm_exact_finite_scenario_minimax_action_witness_request*,
    wm_exact_finite_scenario_minimax_action_witness_certificate*,
    wm_exact_finite_scenario_minimax_action_witness_summary*);

#ifdef __cplusplus
}
#endif
#endif

