#ifndef WORLDMODEL_MULTICYCLE_DEFICIT_TRAJECTORY_AUDIT_H
#define WORLDMODEL_MULTICYCLE_DEFICIT_TRAJECTORY_AUDIT_H

#include "worldmodel_evidence_deficit_closure_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MULTICYCLE_DEFICIT_TRAJECTORY_AUDIT_ABI_VERSION UINT32_C(143)
#define WM_MULTICYCLE_DEFICIT_TRAJECTORY_AUDIT_COMPLETE UINT32_C(1)
#define WM_MAX_DEFICIT_AUDIT_CYCLES UINT32_C(8)
#define WM_TRAJECTORY_MONOTONICALLY_CLOSED UINT32_C(1)
#define WM_TRAJECTORY_IMPROVED_BUT_OPEN UINT32_C(2)
#define WM_TRAJECTORY_STALLED UINT32_C(3)
#define WM_TRAJECTORY_REOPENED UINT32_C(4)
#define WM_TRAJECTORY_OSCILLATING UINT32_C(5)
#define WM_TRAJECTORY_REGRESSED UINT32_C(6)

typedef struct wm_regime_deficit_trajectory {
  uint64_t regime_key_identity;
  uint32_t trajectory_class, latest_qualified, first_qualification_cycle;
  uint32_t regression_count, reopening_count, qualification_transition_count;
  uint32_t longest_consecutive_qualified_run, reserved0;
  uint32_t qualification_by_cycle[WM_MAX_DEFICIT_AUDIT_CYCLES];
  uint64_t source_deficit_sum_by_cycle[WM_MAX_DEFICIT_AUDIT_CYCLES];
  uint32_t coverage_failure_count_by_cycle[WM_MAX_DEFICIT_AUDIT_CYCLES];
  uint32_t adjacent_classification[WM_MAX_DEFICIT_AUDIT_CYCLES - 1];
} wm_regime_deficit_trajectory;

typedef struct wm_multicycle_deficit_trajectory_audit_request {
  uint32_t struct_size, abi_version, proposal_only, audit_revision;
  uint32_t cycle_count, reserved0, reserved1, reserved2;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t expected_gate_identities[WM_MAX_DEFICIT_AUDIT_CYCLES];
  uint64_t expected_manifest_identities[WM_MAX_DEFICIT_AUDIT_CYCLES - 1];
  uint64_t expected_closure_identities[WM_MAX_DEFICIT_AUDIT_CYCLES - 1];
  const wm_declared_source_diversity_sufficiency_gate_certificate* gates;
  const wm_evidence_acquisition_deficit_manifest_certificate* prior_manifests;
  const wm_evidence_deficit_closure_audit_certificate* adjacent_closures;
} wm_multicycle_deficit_trajectory_audit_request;

typedef struct wm_multicycle_deficit_trajectory_audit_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, audit_revision;
  uint32_t cycle_count, stratum_count, adjacent_pair_count;
  uint32_t all_pairs_replayed, policy_match, regime_key_set_match;
  uint32_t monotonic_closed_count, improved_but_open_count, stalled_count;
  uint32_t reopened_count, oscillating_count, regressed_count;
  uint32_t permanent_future_closure_proven, intervention_causality_proven;
  uint32_t independence_proven, representative_domains_proven;
  uint32_t future_stability_proven, model_adequacy_proven, reserved0;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t policy_identity, policy_id;
  uint64_t gate_identities[WM_MAX_DEFICIT_AUDIT_CYCLES];
  uint64_t gate_ids[WM_MAX_DEFICIT_AUDIT_CYCLES];
  uint64_t closure_identities[WM_MAX_DEFICIT_AUDIT_CYCLES - 1];
  uint64_t closure_ids[WM_MAX_DEFICIT_AUDIT_CYCLES - 1];
  wm_regime_deficit_trajectory trajectories[WM_MAX_PHYSICAL_REGIME_STRATA];
} wm_multicycle_deficit_trajectory_audit_certificate;

typedef struct wm_multicycle_deficit_trajectory_audit_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t cycle_count, stratum_count, monotonic_closed_count;
  uint32_t improved_but_open_count, stalled_count, reopened_count;
  uint32_t oscillating_count, regressed_count;
  uint32_t permanent_future_closure_proven, intervention_causality_proven;
  uint32_t independence_proven, representative_domains_proven;
  uint32_t future_stability_proven, model_adequacy_proven;
  uint32_t collection_authorized, scheduling_authorized, data_write_authorized;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t audit_id, policy_id;
} wm_multicycle_deficit_trajectory_audit_summary;

WM_KIN_API uint32_t wm_audit_multicycle_deficit_trajectory(
    const wm_multicycle_deficit_trajectory_audit_request*,
    wm_multicycle_deficit_trajectory_audit_certificate*,
    wm_multicycle_deficit_trajectory_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
