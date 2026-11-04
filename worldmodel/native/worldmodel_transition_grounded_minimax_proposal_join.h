#ifndef WORLDMODEL_TRANSITION_GROUNDED_MINIMAX_PROPOSAL_JOIN_H
#define WORLDMODEL_TRANSITION_GROUNDED_MINIMAX_PROPOSAL_JOIN_H

#include "worldmodel_exact_transition_derived_loss_reconstruction.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_TRANSITION_GROUNDED_MINIMAX_PROPOSAL_JOIN_ABI_VERSION UINT32_C(154)
#define WM_TRANSITION_GROUNDED_MINIMAX_PROPOSED UINT32_C(1)
#define WM_TRANSITION_GROUNDED_MINIMAX_ABSTAINED UINT32_C(2)
#define WM_TRANSITION_GROUNDED_MINIMAX_ABSTAIN_DERIVED_LOSS UINT32_C(1)
#define WM_TRANSITION_GROUNDED_MINIMAX_ABSTAIN_WITNESS UINT32_C(2)
#define WM_TRANSITION_GROUNDED_MINIMAX_ABSTAIN_NONUNIQUE UINT32_C(3)

typedef struct wm_transition_grounded_minimax_proposal_join_request {
  uint32_t struct_size, abi_version, proposal_only, join_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t expected_reconstruction_identity, expected_witness_identity;
  uint64_t expected_transition_binding_identity, expected_matrix_identity;
  const wm_exact_transition_derived_loss_reconstruction_certificate* reconstruction;
  const wm_exact_transition_derived_loss_reconstruction_summary* reconstruction_summary;
  const wm_exact_finite_scenario_minimax_action_witness_certificate* minimax_witness;
  const wm_exact_finite_scenario_minimax_action_witness_summary* minimax_witness_summary;
  const wm_candidate_scenario_transition_hypothesis_binding_certificate* transition_binding;
  const wm_candidate_scenario_transition_hypothesis_binding_summary* transition_binding_summary;
  const wm_exact_finite_scenario_loss_matrix* matrix;
} wm_transition_grounded_minimax_proposal_join_request;

typedef struct wm_transition_grounded_minimax_proposal_join_certificate {
  uint32_t struct_size, abi_version, accepted, status, proposed, abstained;
  uint32_t join_revision, abstention_reason, candidate_count, scenario_count;
  uint32_t reconstructed_cell_count, independently_recomputed_cell_count;
  uint32_t minimax_tie_count, exact_rational_comparison;
  uint32_t matrix_cells_equal, candidate_worst_losses_equal;
  uint32_t minimax_witness_equal, winning_transition_set_complete;
  uint32_t finite_transition_grounded_minimax_proven;
  uint32_t objective_validity_proven, preference_correctness_proven;
  uint32_t dynamics_model_truth_proven, causal_identification_proven;
  uint32_t scenario_completeness_proven, global_action_optimality_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized, reserved0;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t reconstruction_identity, reconstruction_id, minimax_witness_identity, minimax_witness_id;
  uint64_t transition_binding_identity, transition_binding_id, matrix_identity, matrix_id;
  uint64_t cost_semantics_id, winning_candidate_id, winning_action_descriptor_identity;
  int64_t minimax_worst_loss_numerator;
  uint64_t minimax_worst_loss_denominator, minimax_worst_scenario_id;
  uint64_t candidate_ids[WM_MAX_MINIMAX_CANDIDATES];
  int64_t candidate_worst_loss_numerators[WM_MAX_MINIMAX_CANDIDATES];
  uint64_t candidate_worst_loss_denominators[WM_MAX_MINIMAX_CANDIDATES];
  uint64_t candidate_worst_scenario_ids[WM_MAX_MINIMAX_CANDIDATES];
  uint64_t winning_transition_hypothesis_identities[WM_MAX_MINIMAX_SCENARIOS];
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t control_mode, channel_count;
} wm_transition_grounded_minimax_proposal_join_certificate;

typedef struct wm_transition_grounded_minimax_proposal_join_summary {
  uint32_t struct_size, abi_version, status, accepted, proposed, abstained;
  uint32_t proposal_only, abstention_reason, candidate_count, scenario_count;
  uint32_t reconstructed_cell_count, independently_recomputed_cell_count;
  uint32_t minimax_tie_count, exact_rational_comparison;
  uint32_t matrix_cells_equal, candidate_worst_losses_equal;
  uint32_t minimax_witness_equal, winning_transition_set_complete;
  uint32_t finite_transition_grounded_minimax_proven;
  uint32_t objective_validity_proven, preference_correctness_proven;
  uint32_t dynamics_model_truth_proven, causal_identification_proven;
  uint32_t scenario_completeness_proven, global_action_optimality_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t join_id, reconstruction_id, minimax_witness_id, transition_binding_id, matrix_id;
  uint64_t winning_candidate_id, minimax_worst_scenario_id;
  int64_t minimax_worst_loss_numerator;
  uint64_t minimax_worst_loss_denominator;
} wm_transition_grounded_minimax_proposal_join_summary;

WM_KIN_API uint32_t wm_join_transition_grounded_minimax_proposal(
    const wm_transition_grounded_minimax_proposal_join_request*,
    wm_transition_grounded_minimax_proposal_join_certificate*,
    wm_transition_grounded_minimax_proposal_join_summary*);

#ifdef __cplusplus
}
#endif
#endif

