#ifndef WORLDMODEL_EVIDENCE_DEFICIT_CLOSURE_AUDIT_H
#define WORLDMODEL_EVIDENCE_DEFICIT_CLOSURE_AUDIT_H

#include "worldmodel_evidence_acquisition_deficit_manifest.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_EVIDENCE_DEFICIT_CLOSURE_AUDIT_ABI_VERSION UINT32_C(142)
#define WM_EVIDENCE_DEFICIT_CLOSURE_AUDIT_COMPLETE UINT32_C(1)
#define WM_DEFICIT_CLOSED UINT32_C(1)
#define WM_DEFICIT_IMPROVED_BUT_OPEN UINT32_C(2)
#define WM_DEFICIT_UNCHANGED UINT32_C(3)
#define WM_DEFICIT_REGRESSED UINT32_C(4)

typedef struct wm_evidence_deficit_closure_result {
  uint64_t regime_key_identity;
  uint32_t prior_qualified, later_qualified, classification, reserved0;
  uint64_t prior_source_deficit_sum, later_source_deficit_sum;
  uint32_t prior_coverage_failure_count, later_coverage_failure_count;
  uint32_t intervention_causality_proven, reserved1;
  wm_source_diversity_stratum_result prior;
  wm_source_diversity_stratum_result later;
} wm_evidence_deficit_closure_result;

typedef struct wm_evidence_deficit_closure_audit_request {
  uint32_t struct_size, abi_version, proposal_only, audit_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t expected_prior_manifest_identity, expected_prior_gate_identity;
  uint64_t expected_later_gate_identity;
  const wm_evidence_acquisition_deficit_manifest_certificate* prior_manifest;
  const wm_declared_source_diversity_sufficiency_gate_certificate* prior_gate;
  const wm_declared_source_diversity_sufficiency_gate_certificate* later_gate;
} wm_evidence_deficit_closure_audit_request;

typedef struct wm_evidence_deficit_closure_audit_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, audit_revision;
  uint32_t stratum_count, closed_count, improved_but_open_count;
  uint32_t unchanged_count, regressed_count, prior_manifest_replay_match;
  uint32_t later_gate_valid, policy_match, regime_key_set_match;
  uint32_t intervention_causality_proven, independence_proven;
  uint32_t representative_domains_proven, future_coverage_proven;
  uint32_t model_adequacy_proven, reserved0;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t prior_manifest_identity, prior_manifest_id;
  uint64_t prior_gate_identity, prior_gate_id;
  uint64_t later_gate_identity, later_gate_id;
  uint64_t policy_identity, policy_id;
  wm_evidence_deficit_closure_result results[WM_MAX_PHYSICAL_REGIME_STRATA];
} wm_evidence_deficit_closure_audit_certificate;

typedef struct wm_evidence_deficit_closure_audit_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t stratum_count, closed_count, improved_but_open_count;
  uint32_t unchanged_count, regressed_count;
  uint32_t intervention_causality_proven, independence_proven;
  uint32_t representative_domains_proven, future_coverage_proven;
  uint32_t model_adequacy_proven, collection_authorized, scheduling_authorized;
  uint32_t data_write_authorized, controller_authorized, runtime_active;
  uint32_t hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t audit_id, prior_manifest_id, prior_gate_id, later_gate_id, policy_id;
} wm_evidence_deficit_closure_audit_summary;

WM_KIN_API uint32_t wm_audit_evidence_deficit_closure(
    const wm_evidence_deficit_closure_audit_request*,
    wm_evidence_deficit_closure_audit_certificate*,
    wm_evidence_deficit_closure_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
