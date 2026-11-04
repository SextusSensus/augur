#ifndef WORLDMODEL_DISTRIBUTIONALLY_ROBUST_EXPECTATION_H
#define WORLDMODEL_DISTRIBUTIONALLY_ROBUST_EXPECTATION_H

#include "worldmodel_probability_ambiguity_envelope.h"
#include "worldmodel_dimensioned_leaf_outcome.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_DISTRIBUTIONALLY_ROBUST_EXPECTATION_ABI_VERSION UINT32_C(96)
#define WM_ROBUST_EXPECTATION_VALID UINT32_C(1)

typedef struct wm_distributionally_robust_expectation_request {
  uint32_t struct_size, abi_version, proposal_only, robust_revision;
  uint64_t robust_evidence_hash, robust_id, robust_provenance_hash;
  uint64_t expected_ambiguity_identity, expected_outcome_identity;
  const wm_probability_ambiguity_envelope_certificate* ambiguity;
  const wm_dimensioned_leaf_outcome_certificate* outcomes;
} wm_distributionally_robust_expectation_request;

typedef struct wm_distributionally_robust_expectation_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, robust_revision;
  uint32_t leaf_count, quantity_count, reserved0, reserved1;
  uint64_t robust_evidence_hash, robust_id, robust_provenance_hash;
  uint64_t ambiguity_id, ambiguity_identity, outcome_id, outcome_identity;
  uint64_t measure_id, measure_identity, tree_id, common_denominator;
  uint32_t quantity_kinds[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint32_t cost_directions[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint64_t quantity_ids[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  int8_t si_exponents[WM_LEAF_OUTCOME_QUANTITY_COUNT][WM_SI_BASE_DIMENSIONS];
  uint8_t quantity_reserved[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  double robust_expected_lowers[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  double robust_expected_uppers[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint64_t minimizing_mass_numerators[WM_LEAF_OUTCOME_QUANTITY_COUNT][WM_MAX_HYBRID_TREE_EDGES];
  uint64_t maximizing_mass_numerators[WM_LEAF_OUTCOME_QUANTITY_COUNT][WM_MAX_HYBRID_TREE_EDGES];
} wm_distributionally_robust_expectation_certificate;

typedef struct wm_distributionally_robust_expectation_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, proposal_only;
  uint32_t leaf_count, quantity_count, runtime_active, hardware_approved;
  uint32_t execution_authorized, ranking_authorized, action_selection_authorized;
  uint32_t cvar_authorized, policy_authorized, safety_authorized;
  uint64_t robust_id, ambiguity_id, outcome_id, tree_id;
} wm_distributionally_robust_expectation_summary;

WM_KIN_API uint32_t wm_compute_distributionally_robust_expectation(
    const wm_distributionally_robust_expectation_request*,
    wm_distributionally_robust_expectation_certificate*,
    wm_distributionally_robust_expectation_summary*);

#ifdef __cplusplus
}
#endif
#endif
