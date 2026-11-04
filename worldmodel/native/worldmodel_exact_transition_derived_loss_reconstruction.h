#ifndef WORLDMODEL_EXACT_TRANSITION_DERIVED_LOSS_RECONSTRUCTION_H
#define WORLDMODEL_EXACT_TRANSITION_DERIVED_LOSS_RECONSTRUCTION_H

#include "worldmodel_held_out_transition_model_evidence_join.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_EXACT_TRANSITION_DERIVED_LOSS_RECONSTRUCTION_ABI_VERSION UINT32_C(153)
#define WM_MAX_LOSS_FUNCTIONAL_CHANNELS UINT32_C(32)
#define WM_TRANSITION_DERIVED_LOSS_RECONSTRUCTED UINT32_C(1)
#define WM_TRANSITION_DERIVED_LOSS_ABSTAINED UINT32_C(2)
#define WM_TRANSITION_DERIVED_LOSS_ABSTAIN_MODEL_EVIDENCE UINT32_C(1)
#define WM_TRANSITION_DERIVED_LOSS_ABSTAIN_INCOMPLETE UINT32_C(2)
#define WM_TRANSITION_DERIVED_LOSS_ABSTAIN_UNEQUAL UINT32_C(3)

typedef struct wm_exact_loss_channel_rule {
  uint64_t entity_id;
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint32_t fraction_bits, reserved0;
  int64_t target_lower_fixed, target_upper_fixed;
  uint64_t normalization_fixed, weight_numerator, weight_denominator;
} wm_exact_loss_channel_rule;

typedef struct wm_exact_transition_loss_functional {
  uint32_t struct_size, abi_version, proposal_only, functional_revision;
  uint32_t channel_count, candidate_count, reserved0, reserved1;
  uint64_t functional_evidence_hash, functional_id, functional_provenance_hash;
  uint64_t cost_semantics_id;
  wm_exact_loss_channel_rule channels[WM_MAX_LOSS_FUNCTIONAL_CHANNELS];
  uint64_t candidate_ids[WM_MAX_MINIMAX_CANDIDATES];
  uint64_t candidate_regularizer_numerators[WM_MAX_MINIMAX_CANDIDATES];
  uint64_t candidate_regularizer_denominators[WM_MAX_MINIMAX_CANDIDATES];
} wm_exact_transition_loss_functional;

typedef struct wm_transition_loss_cell_encoding {
  uint32_t struct_size, abi_version, proposal_only, encoding_revision;
  uint32_t channel_count, reserved0, reserved1, reserved2;
  uint64_t encoding_evidence_hash, encoding_id, encoding_provenance_hash;
  uint64_t candidate_id, scenario_id, transition_hypothesis_identity;
  int64_t predicted_lower_fixed[WM_MAX_LOSS_FUNCTIONAL_CHANNELS];
  int64_t predicted_upper_fixed[WM_MAX_LOSS_FUNCTIONAL_CHANNELS];
} wm_transition_loss_cell_encoding;

typedef struct wm_exact_transition_derived_loss_reconstruction_request {
  uint32_t struct_size, abi_version, proposal_only, reconstruction_revision;
  uint32_t hypothesis_count, encoding_count, reserved0, reserved1;
  uint64_t reconstruction_evidence_hash, reconstruction_id, reconstruction_provenance_hash;
  uint64_t expected_model_evidence_identity, expected_transition_binding_identity;
  uint64_t expected_matrix_identity, expected_functional_identity;
  const wm_held_out_transition_model_evidence_join_certificate* model_evidence;
  const wm_held_out_transition_model_evidence_join_summary* model_evidence_summary;
  const wm_candidate_scenario_transition_hypothesis_binding_certificate* transition_binding;
  const wm_candidate_scenario_transition_hypothesis_binding_summary* transition_binding_summary;
  const wm_exact_finite_scenario_loss_matrix* matrix;
  const wm_candidate_scenario_transition_hypothesis* hypotheses;
  const wm_exact_transition_loss_functional* functional;
  const wm_transition_loss_cell_encoding* encodings;
} wm_exact_transition_derived_loss_reconstruction_request;

typedef struct wm_exact_transition_derived_loss_reconstruction_certificate {
  uint32_t struct_size, abi_version, accepted, status, reconstructed, abstained;
  uint32_t reconstruction_revision, abstention_reason, candidate_count, scenario_count;
  uint32_t required_cell_count, supplied_cell_count, reconstructed_cell_count, equal_cell_count;
  uint32_t channel_count, exact_endpoint_roundtrip, checked_integer_arithmetic;
  uint32_t every_cell_equal, finite_transition_derived_loss_proven;
  uint32_t objective_validity_proven, preference_correctness_proven, dynamics_model_truth_proven;
  uint32_t causal_identification_proven, physical_regime_completeness_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized, reserved0;
  uint64_t reconstruction_evidence_hash, reconstruction_id, reconstruction_provenance_hash;
  uint64_t model_evidence_identity, model_evidence_id;
  uint64_t transition_binding_identity, transition_binding_id;
  uint64_t matrix_identity, matrix_id, functional_identity, functional_id, cost_semantics_id;
  int64_t reconstructed_loss_numerators[WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS];
  uint64_t reconstructed_loss_denominators[WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS];
  uint64_t transition_hypothesis_identities[WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS];
  uint64_t encoding_identities[WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS];
  uint32_t exact_equality[WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS];
} wm_exact_transition_derived_loss_reconstruction_certificate;

typedef struct wm_exact_transition_derived_loss_reconstruction_summary {
  uint32_t struct_size, abi_version, status, accepted, reconstructed, abstained;
  uint32_t proposal_only, abstention_reason, candidate_count, scenario_count;
  uint32_t required_cell_count, supplied_cell_count, reconstructed_cell_count, equal_cell_count;
  uint32_t channel_count, exact_endpoint_roundtrip, checked_integer_arithmetic;
  uint32_t every_cell_equal, finite_transition_derived_loss_proven;
  uint32_t objective_validity_proven, preference_correctness_proven, dynamics_model_truth_proven;
  uint32_t causal_identification_proven, physical_regime_completeness_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t reconstruction_id, model_evidence_id, transition_binding_id, matrix_id, functional_id;
} wm_exact_transition_derived_loss_reconstruction_summary;

WM_KIN_API uint32_t wm_reconstruct_exact_transition_derived_losses(
    const wm_exact_transition_derived_loss_reconstruction_request*,
    wm_exact_transition_derived_loss_reconstruction_certificate*,
    wm_exact_transition_derived_loss_reconstruction_summary*);

#ifdef __cplusplus
}
#endif
#endif
