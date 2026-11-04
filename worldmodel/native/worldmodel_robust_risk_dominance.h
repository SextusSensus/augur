#ifndef WORLDMODEL_ROBUST_RISK_DOMINANCE_H
#define WORLDMODEL_ROBUST_RISK_DOMINANCE_H

#include "worldmodel_robust_candidate_risk_context.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROBUST_RISK_DOMINANCE_ABI_VERSION UINT32_C(100)
#define WM_ROBUST_RISK_A_DOMINATES UINT32_C(1)
#define WM_ROBUST_RISK_B_DOMINATES UINT32_C(2)
#define WM_ROBUST_RISK_INDETERMINATE UINT32_C(3)
#define WM_ROBUST_RISK_A_INADMISSIBLE UINT32_C(4)
#define WM_ROBUST_RISK_B_INADMISSIBLE UINT32_C(5)
#define WM_ROBUST_RISK_BOTH_INADMISSIBLE UINT32_C(6)

typedef struct wm_robust_risk_dominance_request {
  uint32_t struct_size, abi_version, proposal_only, comparison_revision;
  uint32_t chance_quantity_kind, reserved0;
  uint64_t comparison_evidence_hash, comparison_id, comparison_provenance_hash;
  uint64_t chance_limit_numerator, chance_limit_denominator;
  uint64_t expected_a_context_identity, expected_b_context_identity;
  const wm_robust_candidate_risk_context_certificate* a;
  const wm_robust_candidate_risk_context_certificate* b;
} wm_robust_risk_dominance_request;

typedef struct wm_robust_risk_dominance_certificate {
  uint32_t struct_size, abi_version, accepted, status, comparison_revision;
  uint32_t chance_quantity_kind, a_admissible, b_admissible;
  uint64_t comparison_evidence_hash, comparison_id, comparison_provenance_hash;
  uint64_t chance_limit_numerator, chance_limit_denominator;
  uint64_t objective_id, constraint_semantics_id, embodiment_id, action_space_id;
  uint64_t clock_domain_id, alpha_numerator, alpha_denominator;
  uint64_t a_candidate_id, b_candidate_id, a_tree_id, b_tree_id;
  uint64_t a_context_identity, b_context_identity;
  uint64_t a_possible_upper_numerator, b_possible_upper_numerator;
  uint64_t chance_common_denominator;
  double a_robust_expected_lower, a_robust_expected_upper;
  double b_robust_expected_lower, b_robust_expected_upper;
  double a_robust_cvar_lower, a_robust_cvar_upper;
  double b_robust_cvar_lower, b_robust_cvar_upper;
} wm_robust_risk_dominance_certificate;

typedef struct wm_robust_risk_dominance_summary {
  uint32_t struct_size, abi_version, status, accepted, proposal_only;
  uint32_t runtime_active, hardware_approved, execution_authorized;
  uint32_t action_selection_authorized, ranking_authorized, policy_authorized;
  uint32_t safety_authorized;
  uint64_t comparison_id, a_candidate_id, b_candidate_id;
} wm_robust_risk_dominance_summary;

WM_KIN_API uint32_t wm_compare_robust_candidate_risks(
    const wm_robust_risk_dominance_request*,
    wm_robust_risk_dominance_certificate*,
    wm_robust_risk_dominance_summary*);

#ifdef __cplusplus
}
#endif
#endif
