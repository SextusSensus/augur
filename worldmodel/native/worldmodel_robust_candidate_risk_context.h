#ifndef WORLDMODEL_ROBUST_CANDIDATE_RISK_CONTEXT_H
#define WORLDMODEL_ROBUST_CANDIDATE_RISK_CONTEXT_H

#include "worldmodel_distributionally_robust_expectation.h"
#include "worldmodel_distributionally_robust_chance.h"
#include "worldmodel_distributionally_robust_cvar.h"
#include "worldmodel_canonical_hybrid_scenario_tree.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROBUST_CANDIDATE_RISK_CONTEXT_ABI_VERSION UINT32_C(99)
#define WM_ROBUST_CANDIDATE_RISK_CONTEXT_VALID UINT32_C(1)

typedef struct wm_robust_candidate_risk_context_request {
  uint32_t struct_size, abi_version, proposal_only, context_revision;
  uint64_t context_evidence_hash, context_id, context_provenance_hash;
  uint64_t objective_id, constraint_semantics_id;
  uint64_t expected_alpha_numerator, expected_alpha_denominator;
  uint64_t expected_expectation_identity, expected_chance_identity;
  uint64_t expected_cvar_identity, expected_tree_identity;
  const wm_distributionally_robust_expectation_certificate* expectation;
  const wm_distributionally_robust_chance_certificate* chance;
  const wm_distributionally_robust_cvar_certificate* cvar;
  const wm_hybrid_scenario_tree_certificate* tree;
} wm_robust_candidate_risk_context_request;

typedef struct wm_robust_candidate_risk_context_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, context_revision;
  uint32_t leaf_count, quantity_count, reserved0, reserved1;
  uint64_t context_evidence_hash, context_id, context_provenance_hash;
  uint64_t objective_id, constraint_semantics_id;
  uint64_t expectation_id, expectation_identity, chance_id, chance_identity;
  uint64_t cvar_id, cvar_identity, ambiguity_id, ambiguity_identity;
  uint64_t outcome_id, outcome_identity, measure_id, measure_identity;
  uint64_t tree_id, tree_identity, tree_provenance_hash;
  uint64_t candidate_id, embodiment_id, action_space_id, clock_domain_id;
  uint64_t common_denominator, alpha_numerator, alpha_denominator;
  double robust_expected_loss_lower, robust_expected_loss_upper;
  double robust_cvar_lower, robust_cvar_upper;
  uint64_t certain_lower_numerators[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint64_t certain_upper_numerators[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint64_t possible_lower_numerators[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint64_t possible_upper_numerators[WM_LEAF_OUTCOME_QUANTITY_COUNT];
} wm_robust_candidate_risk_context_certificate;

typedef struct wm_robust_candidate_risk_context_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, proposal_only;
  uint32_t runtime_active, hardware_approved, execution_authorized;
  uint32_t comparison_authorized, ranking_authorized, action_selection_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t context_id, objective_id, constraint_semantics_id;
  uint64_t candidate_id, embodiment_id, action_space_id;
} wm_robust_candidate_risk_context_summary;

WM_KIN_API uint32_t wm_validate_robust_candidate_risk_context(
    const wm_robust_candidate_risk_context_request*,
    wm_robust_candidate_risk_context_certificate*,
    wm_robust_candidate_risk_context_summary*);

#ifdef __cplusplus
}
#endif
#endif
