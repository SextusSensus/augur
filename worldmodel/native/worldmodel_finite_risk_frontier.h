#ifndef WORLDMODEL_FINITE_RISK_FRONTIER_H
#define WORLDMODEL_FINITE_RISK_FRONTIER_H

#include "worldmodel_risk_dominance_comparison.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_FINITE_RISK_FRONTIER_ABI_VERSION UINT32_C(94)
#define WM_MAX_RISK_FRONTIER_CANDIDATES UINT32_C(16)
#define WM_RISK_FRONTIER_VALID UINT32_C(1)
#define WM_RISK_FRONTIER_EMPTY UINT32_C(2)

typedef struct wm_finite_risk_frontier_request {
  uint32_t struct_size, abi_version, proposal_only, frontier_revision;
  uint32_t candidate_count, chance_quantity_kind, reserved0, reserved1;
  uint64_t frontier_evidence_hash, frontier_id, frontier_provenance_hash;
  uint64_t chance_limit_numerator, chance_limit_denominator;
  wm_risk_candidate_bundle candidates[WM_MAX_RISK_FRONTIER_CANDIDATES];
} wm_finite_risk_frontier_request;

typedef struct wm_finite_risk_frontier_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, frontier_revision;
  uint32_t candidate_count, admissible_count, frontier_count, chance_quantity_kind;
  uint32_t reserved0, reserved1;
  uint64_t frontier_evidence_hash, frontier_id, frontier_provenance_hash;
  uint64_t chance_limit_numerator, chance_limit_denominator;
  uint64_t objective_id, constraint_semantics_id, embodiment_id, action_space_id;
  uint64_t clock_domain_id, alpha_numerator, alpha_denominator;
  uint64_t candidate_ids[WM_MAX_RISK_FRONTIER_CANDIDATES];
  uint64_t context_identities[WM_MAX_RISK_FRONTIER_CANDIDATES];
  uint64_t dominating_witness_ids[WM_MAX_RISK_FRONTIER_CANDIDATES];
  uint32_t admissible[WM_MAX_RISK_FRONTIER_CANDIDATES];
  uint32_t on_frontier[WM_MAX_RISK_FRONTIER_CANDIDATES];
  uint8_t relation[WM_MAX_RISK_FRONTIER_CANDIDATES * WM_MAX_RISK_FRONTIER_CANDIDATES];
} wm_finite_risk_frontier_certificate;

typedef struct wm_finite_risk_frontier_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, proposal_only;
  uint32_t candidate_count, admissible_count, frontier_count;
  uint32_t runtime_active, hardware_approved, execution_authorized;
  uint32_t action_selection_authorized, policy_authorized, safety_authorized;
  uint64_t frontier_id;
} wm_finite_risk_frontier_summary;

WM_KIN_API uint32_t wm_construct_finite_risk_frontier(
    const wm_finite_risk_frontier_request*,
    wm_finite_risk_frontier_certificate*,
    wm_finite_risk_frontier_summary*);

#ifdef __cplusplus
}
#endif
#endif
