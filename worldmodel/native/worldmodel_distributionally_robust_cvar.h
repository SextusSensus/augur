#ifndef WORLDMODEL_DISTRIBUTIONALLY_ROBUST_CVAR_H
#define WORLDMODEL_DISTRIBUTIONALLY_ROBUST_CVAR_H

#include "worldmodel_probability_ambiguity_envelope.h"
#include "worldmodel_dimensioned_leaf_outcome.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_DISTRIBUTIONALLY_ROBUST_CVAR_ABI_VERSION UINT32_C(98)
#define WM_ROBUST_CVAR_VALID UINT32_C(1)

typedef struct wm_distributionally_robust_cvar_request {
  uint32_t struct_size, abi_version, proposal_only, cvar_revision;
  uint64_t cvar_evidence_hash, cvar_id, cvar_provenance_hash;
  uint64_t alpha_numerator, alpha_denominator;
  uint64_t expected_ambiguity_identity, expected_outcome_identity;
  const wm_probability_ambiguity_envelope_certificate* ambiguity;
  const wm_dimensioned_leaf_outcome_certificate* outcomes;
} wm_distributionally_robust_cvar_request;

typedef struct wm_distributionally_robust_cvar_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, cvar_revision;
  uint32_t leaf_count, quantity_kind, reserved0, reserved1;
  uint64_t cvar_evidence_hash, cvar_id, cvar_provenance_hash;
  uint64_t alpha_numerator, alpha_denominator;
  uint64_t ambiguity_id, ambiguity_identity, outcome_id, outcome_identity;
  uint64_t measure_id, measure_identity, tree_id, common_denominator;
  uint64_t lower_threshold_leaf_id, upper_threshold_leaf_id;
  double lower_threshold, upper_threshold, robust_cvar_lower, robust_cvar_upper;
  uint64_t minimizing_mass_numerators[WM_MAX_HYBRID_TREE_EDGES];
  uint64_t maximizing_mass_numerators[WM_MAX_HYBRID_TREE_EDGES];
} wm_distributionally_robust_cvar_certificate;

typedef struct wm_distributionally_robust_cvar_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, proposal_only;
  uint32_t leaf_count, runtime_active, hardware_approved, execution_authorized;
  uint32_t ranking_authorized, action_selection_authorized, policy_authorized;
  uint32_t safety_authorized;
  uint64_t cvar_id, ambiguity_id, outcome_id, tree_id;
  uint64_t alpha_numerator, alpha_denominator;
} wm_distributionally_robust_cvar_summary;

WM_KIN_API uint32_t wm_compute_distributionally_robust_cvar(
    const wm_distributionally_robust_cvar_request*,
    wm_distributionally_robust_cvar_certificate*,
    wm_distributionally_robust_cvar_summary*);

#ifdef __cplusplus
}
#endif
#endif
