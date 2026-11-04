#ifndef WORLDMODEL_PERSISTENCE_THRESHOLD_SENSITIVITY_AUDIT_H
#define WORLDMODEL_PERSISTENCE_THRESHOLD_SENSITIVITY_AUDIT_H

#include "worldmodel_declared_persistent_closure_gate.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_PERSISTENCE_THRESHOLD_SENSITIVITY_AUDIT_ABI_VERSION UINT32_C(145)
#define WM_PERSISTENCE_THRESHOLD_SENSITIVITY_AUDIT_COMPLETE UINT32_C(1)
#define WM_MAX_PERSISTENCE_THRESHOLDS UINT32_C(7)

typedef struct wm_persistence_threshold_sensitivity_policy {
  uint32_t struct_size, abi_version, proposal_only, policy_revision;
  uint32_t minimum_threshold, maximum_threshold, require_no_reopening, reserved0;
  uint64_t policy_evidence_hash, policy_id, policy_provenance_hash;
} wm_persistence_threshold_sensitivity_policy;

typedef struct wm_persistence_threshold_regime_sensitivity {
  uint64_t regime_key_identity;
  uint32_t evaluated_threshold_count, passing_threshold_count;
  uint32_t strictest_passing_threshold, qualification_change_count;
  uint32_t observed_qualified_suffix_cycles, source_trajectory_class;
  uint32_t reserved0, reserved1;
  uint32_t qualification_by_threshold[WM_MAX_PERSISTENCE_THRESHOLDS];
  uint32_t disposition_by_threshold[WM_MAX_PERSISTENCE_THRESHOLDS];
} wm_persistence_threshold_regime_sensitivity;

typedef struct wm_persistence_threshold_sensitivity_audit_request {
  uint32_t struct_size, abi_version, proposal_only, audit_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t expected_trajectory_identity, expected_policy_identity;
  const wm_multicycle_deficit_trajectory_audit_certificate* trajectory;
  const wm_multicycle_deficit_trajectory_audit_summary* trajectory_summary;
  const wm_persistence_threshold_sensitivity_policy* policy;
} wm_persistence_threshold_sensitivity_audit_request;

typedef struct wm_persistence_threshold_sensitivity_audit_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, audit_revision;
  uint32_t cycle_count, stratum_count, evaluated_threshold_count;
  uint32_t minimum_threshold, maximum_threshold;
  uint32_t source_trajectory_valid, source_summary_match;
  uint32_t every_threshold_replayed, monotonicity_verified;
  uint32_t always_qualified_count, threshold_sensitive_count, never_qualified_count;
  uint32_t collection_passing_threshold_count, collection_strictest_passing_threshold;
  uint32_t collection_qualification_change_count;
  uint32_t threshold_optimality_proven, convergence_proven;
  uint32_t permanent_future_closure_proven, causal_improvement_proven;
  uint32_t independence_proven, representative_domains_proven;
  uint32_t future_stability_proven, model_adequacy_proven, reserved0;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t trajectory_identity, trajectory_audit_id;
  uint64_t sensitivity_policy_identity, sensitivity_policy_id;
  uint64_t source_diversity_policy_identity, source_diversity_policy_id;
  wm_persistence_threshold_sensitivity_policy policy;
  uint32_t evaluated_thresholds[WM_MAX_PERSISTENCE_THRESHOLDS];
  uint32_t collection_qualified_by_threshold[WM_MAX_PERSISTENCE_THRESHOLDS];
  uint64_t persistence_gate_identities[WM_MAX_PERSISTENCE_THRESHOLDS];
  wm_persistence_threshold_regime_sensitivity results[WM_MAX_PHYSICAL_REGIME_STRATA];
} wm_persistence_threshold_sensitivity_audit_certificate;

typedef struct wm_persistence_threshold_sensitivity_audit_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t cycle_count, stratum_count, evaluated_threshold_count;
  uint32_t minimum_threshold, maximum_threshold;
  uint32_t always_qualified_count, threshold_sensitive_count, never_qualified_count;
  uint32_t collection_passing_threshold_count, collection_strictest_passing_threshold;
  uint32_t collection_qualification_change_count, monotonicity_verified;
  uint32_t threshold_optimality_proven, convergence_proven;
  uint32_t permanent_future_closure_proven, causal_improvement_proven;
  uint32_t independence_proven, representative_domains_proven;
  uint32_t future_stability_proven, model_adequacy_proven;
  uint32_t collection_authorized, scheduling_authorized, data_write_authorized;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t audit_id, trajectory_audit_id, sensitivity_policy_id;
} wm_persistence_threshold_sensitivity_audit_summary;

WM_KIN_API uint32_t wm_audit_persistence_threshold_sensitivity(
    const wm_persistence_threshold_sensitivity_audit_request*,
    wm_persistence_threshold_sensitivity_audit_certificate*,
    wm_persistence_threshold_sensitivity_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif

