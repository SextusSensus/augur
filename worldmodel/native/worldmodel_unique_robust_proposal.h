#ifndef WORLDMODEL_UNIQUE_ROBUST_PROPOSAL_H
#define WORLDMODEL_UNIQUE_ROBUST_PROPOSAL_H

#include "worldmodel_robust_finite_frontier.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_UNIQUE_ROBUST_PROPOSAL_ABI_VERSION UINT32_C(102)
#define WM_UNIQUE_ROBUST_PROPOSED UINT32_C(1)
#define WM_UNIQUE_ROBUST_ABSTAINED UINT32_C(2)

typedef struct wm_unique_robust_proposal_request {
  uint32_t struct_size, abi_version, proposal_only, proposal_revision;
  uint64_t proposal_evidence_hash, proposal_id, proposal_provenance_hash;
  uint64_t expected_frontier_identity;
  const wm_robust_finite_frontier_certificate* frontier;
} wm_unique_robust_proposal_request;

typedef struct wm_unique_robust_proposal_certificate {
  uint32_t struct_size, abi_version, accepted, status, proposed, abstained;
  uint32_t proposal_revision, frontier_status, candidate_count, admissible_count;
  uint32_t frontier_count, chance_quantity_kind, reserved0, reserved1;
  uint64_t proposal_evidence_hash, proposal_id, proposal_provenance_hash;
  uint64_t frontier_id, frontier_identity, frontier_provenance_hash;
  uint64_t objective_id, constraint_semantics_id, embodiment_id, action_space_id;
  uint64_t clock_domain_id, alpha_numerator, alpha_denominator;
  uint64_t candidate_id, context_identity;
} wm_unique_robust_proposal_certificate;

typedef struct wm_unique_robust_proposal_summary {
  uint32_t struct_size, abi_version, status, accepted, proposed, abstained, proposal_only;
  uint32_t runtime_active, hardware_approved, execution_authorized;
  uint32_t action_selection_authorized, ranking_authorized, policy_authorized;
  uint32_t safety_authorized;
  uint64_t proposal_id, frontier_id, candidate_id;
} wm_unique_robust_proposal_summary;

WM_KIN_API uint32_t wm_issue_unique_robust_proposal(
    const wm_unique_robust_proposal_request*,
    wm_unique_robust_proposal_certificate*,
    wm_unique_robust_proposal_summary*);

#ifdef __cplusplus
}
#endif
#endif
