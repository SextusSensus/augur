#ifndef WORLDMODEL_DECLARED_PERSISTENT_CLOSURE_GATE_H
#define WORLDMODEL_DECLARED_PERSISTENT_CLOSURE_GATE_H

#include "worldmodel_multicycle_deficit_trajectory_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_DECLARED_PERSISTENT_CLOSURE_GATE_ABI_VERSION UINT32_C(144)
#define WM_DECLARED_PERSISTENT_CLOSURE_GATE_COMPLETE UINT32_C(1)
#define WM_PERSISTENCE_QUALIFIED UINT32_C(0)
#define WM_PERSISTENCE_NEVER_QUALIFIED UINT32_C(1)
#define WM_PERSISTENCE_QUALIFIED_TOO_RECENTLY UINT32_C(2)
#define WM_PERSISTENCE_REOPENED UINT32_C(3)
#define WM_PERSISTENCE_REGRESSED UINT32_C(4)
#define WM_PERSISTENCE_OSCILLATING UINT32_C(5)

typedef struct wm_declared_persistent_closure_policy {
  uint32_t struct_size, abi_version, proposal_only, policy_revision;
  uint32_t minimum_qualified_suffix_cycles, require_no_reopening;
  uint32_t reserved0, reserved1;
  uint64_t policy_evidence_hash, policy_id, policy_provenance_hash;
} wm_declared_persistent_closure_policy;

typedef struct wm_persistent_closure_regime_result {
  uint64_t regime_key_identity;
  uint32_t qualified, abstained, disposition, observed_qualified_suffix_cycles;
  uint32_t required_qualified_suffix_cycles, latest_qualified;
  uint32_t first_qualification_cycle, reopening_count, regression_count;
  uint32_t source_trajectory_class, reserved0, reserved1;
} wm_persistent_closure_regime_result;

typedef struct wm_declared_persistent_closure_gate_request {
  uint32_t struct_size, abi_version, proposal_only, gate_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t gate_evidence_hash, gate_id, gate_provenance_hash;
  uint64_t expected_trajectory_identity, expected_policy_identity;
  const wm_multicycle_deficit_trajectory_audit_certificate* trajectory;
  const wm_multicycle_deficit_trajectory_audit_summary* trajectory_summary;
  const wm_declared_persistent_closure_policy* policy;
} wm_declared_persistent_closure_gate_request;

typedef struct wm_declared_persistent_closure_gate_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, gate_revision;
  uint32_t cycle_count, stratum_count, qualified_stratum_count;
  uint32_t abstained_stratum_count, collection_qualified;
  uint32_t source_trajectory_valid, source_summary_match, exact_suffix_recomputed;
  uint32_t never_qualified_count, qualified_too_recently_count;
  uint32_t reopened_count, regressed_count, oscillating_count;
  uint32_t convergence_proven, permanent_future_closure_proven;
  uint32_t causal_improvement_proven, independence_proven;
  uint32_t representative_domains_proven, future_stability_proven;
  uint32_t model_adequacy_proven, reserved0;
  uint64_t gate_evidence_hash, gate_id, gate_provenance_hash;
  uint64_t trajectory_identity, trajectory_audit_id;
  uint64_t persistence_policy_identity, persistence_policy_id;
  uint64_t source_diversity_policy_identity, source_diversity_policy_id;
  wm_declared_persistent_closure_policy policy;
  wm_persistent_closure_regime_result results[WM_MAX_PHYSICAL_REGIME_STRATA];
} wm_declared_persistent_closure_gate_certificate;

typedef struct wm_declared_persistent_closure_gate_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t cycle_count, stratum_count, qualified_stratum_count;
  uint32_t abstained_stratum_count, collection_qualified;
  uint32_t never_qualified_count, qualified_too_recently_count;
  uint32_t reopened_count, regressed_count, oscillating_count;
  uint32_t convergence_proven, permanent_future_closure_proven;
  uint32_t causal_improvement_proven, independence_proven;
  uint32_t representative_domains_proven, future_stability_proven;
  uint32_t model_adequacy_proven, collection_authorized, scheduling_authorized;
  uint32_t data_write_authorized, controller_authorized, runtime_active;
  uint32_t hardware_approved, execution_authorized, policy_authorized;
  uint32_t safety_authorized;
  uint64_t gate_id, trajectory_audit_id, persistence_policy_id;
} wm_declared_persistent_closure_gate_summary;

WM_KIN_API uint32_t wm_apply_declared_persistent_closure_gate(
    const wm_declared_persistent_closure_gate_request*,
    wm_declared_persistent_closure_gate_certificate*,
    wm_declared_persistent_closure_gate_summary*);

#ifdef __cplusplus
}
#endif
#endif

