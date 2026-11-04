#ifndef WORLDMODEL_ROBUST_FINITE_FRONTIER_H
#define WORLDMODEL_ROBUST_FINITE_FRONTIER_H

#include "worldmodel_robust_risk_dominance.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROBUST_FINITE_FRONTIER_ABI_VERSION UINT32_C(101)
#define WM_MAX_ROBUST_FRONTIER_CANDIDATES UINT32_C(16)
#define WM_ROBUST_FRONTIER_VALID UINT32_C(1)
#define WM_ROBUST_FRONTIER_EMPTY UINT32_C(2)

typedef struct wm_robust_finite_frontier_request {
  uint32_t struct_size, abi_version, proposal_only, frontier_revision;
  uint32_t candidate_count, chance_quantity_kind, reserved0, reserved1;
  uint64_t frontier_evidence_hash, frontier_id, frontier_provenance_hash;
  uint64_t chance_limit_numerator, chance_limit_denominator;
  const wm_robust_candidate_risk_context_certificate*
      candidates[WM_MAX_ROBUST_FRONTIER_CANDIDATES];
  uint64_t expected_context_identities[WM_MAX_ROBUST_FRONTIER_CANDIDATES];
} wm_robust_finite_frontier_request;

typedef struct wm_robust_finite_frontier_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, frontier_revision;
  uint32_t candidate_count, admissible_count, frontier_count, chance_quantity_kind;
  uint32_t reserved0, reserved1;
  uint64_t frontier_evidence_hash, frontier_id, frontier_provenance_hash;
  uint64_t chance_limit_numerator, chance_limit_denominator;
  uint64_t objective_id, constraint_semantics_id, embodiment_id, action_space_id;
  uint64_t clock_domain_id, alpha_numerator, alpha_denominator, chance_common_denominator;
  uint64_t candidate_ids[WM_MAX_ROBUST_FRONTIER_CANDIDATES];
  uint64_t context_identities[WM_MAX_ROBUST_FRONTIER_CANDIDATES];
  uint64_t dominating_witness_ids[WM_MAX_ROBUST_FRONTIER_CANDIDATES];
  uint64_t possible_upper_numerators[WM_MAX_ROBUST_FRONTIER_CANDIDATES];
  uint32_t admissible[WM_MAX_ROBUST_FRONTIER_CANDIDATES];
  uint32_t on_frontier[WM_MAX_ROBUST_FRONTIER_CANDIDATES];
  uint8_t relation[WM_MAX_ROBUST_FRONTIER_CANDIDATES * WM_MAX_ROBUST_FRONTIER_CANDIDATES];
} wm_robust_finite_frontier_certificate;

typedef struct wm_robust_finite_frontier_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, proposal_only;
  uint32_t candidate_count, admissible_count, frontier_count;
  uint32_t runtime_active, hardware_approved, execution_authorized;
  uint32_t action_selection_authorized, ranking_authorized, policy_authorized;
  uint32_t safety_authorized;
  uint64_t frontier_id;
} wm_robust_finite_frontier_summary;

WM_KIN_API uint32_t wm_construct_robust_finite_frontier(
    const wm_robust_finite_frontier_request*,
    wm_robust_finite_frontier_certificate*,
    wm_robust_finite_frontier_summary*);

#ifdef __cplusplus
}
#endif
#endif
