#ifndef WORLDMODEL_DISTRIBUTIONALLY_ROBUST_CHANCE_H
#define WORLDMODEL_DISTRIBUTIONALLY_ROBUST_CHANCE_H

#include "worldmodel_probability_ambiguity_envelope.h"
#include "worldmodel_dimensioned_leaf_outcome.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_DISTRIBUTIONALLY_ROBUST_CHANCE_ABI_VERSION UINT32_C(97)
#define WM_ROBUST_CHANCE_VALID UINT32_C(1)

typedef struct wm_distributionally_robust_chance_request {
  uint32_t struct_size, abi_version, proposal_only, chance_revision;
  uint64_t chance_evidence_hash, chance_id, chance_provenance_hash;
  uint64_t expected_ambiguity_identity, expected_outcome_identity;
  const wm_probability_ambiguity_envelope_certificate* ambiguity;
  const wm_dimensioned_leaf_outcome_certificate* outcomes;
} wm_distributionally_robust_chance_request;

typedef struct wm_distributionally_robust_chance_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, chance_revision;
  uint32_t leaf_count, quantity_count, reserved0, reserved1;
  uint64_t chance_evidence_hash, chance_id, chance_provenance_hash;
  uint64_t ambiguity_id, ambiguity_identity, outcome_id, outcome_identity;
  uint64_t measure_id, measure_identity, tree_id, common_denominator;
  uint32_t quantity_kinds[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint64_t quantity_ids[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint64_t certain_lower_numerators[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint64_t certain_upper_numerators[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint64_t possible_lower_numerators[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint64_t possible_upper_numerators[WM_LEAF_OUTCOME_QUANTITY_COUNT];
  uint64_t certain_minimizing_masses[WM_LEAF_OUTCOME_QUANTITY_COUNT][WM_MAX_HYBRID_TREE_EDGES];
  uint64_t certain_maximizing_masses[WM_LEAF_OUTCOME_QUANTITY_COUNT][WM_MAX_HYBRID_TREE_EDGES];
  uint64_t possible_minimizing_masses[WM_LEAF_OUTCOME_QUANTITY_COUNT][WM_MAX_HYBRID_TREE_EDGES];
  uint64_t possible_maximizing_masses[WM_LEAF_OUTCOME_QUANTITY_COUNT][WM_MAX_HYBRID_TREE_EDGES];
} wm_distributionally_robust_chance_certificate;

typedef struct wm_distributionally_robust_chance_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, proposal_only;
  uint32_t leaf_count, quantity_count, runtime_active, hardware_approved;
  uint32_t execution_authorized, ranking_authorized, action_selection_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t chance_id, ambiguity_id, outcome_id, tree_id, common_denominator;
} wm_distributionally_robust_chance_summary;

WM_KIN_API uint32_t wm_compute_distributionally_robust_chance(
    const wm_distributionally_robust_chance_request*,
    wm_distributionally_robust_chance_certificate*,
    wm_distributionally_robust_chance_summary*);

#ifdef __cplusplus
}
#endif
#endif
