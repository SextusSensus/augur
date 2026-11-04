#ifndef WORLDMODEL_EVIDENCE_ACQUISITION_DEFICIT_MANIFEST_H
#define WORLDMODEL_EVIDENCE_ACQUISITION_DEFICIT_MANIFEST_H

#include "worldmodel_declared_source_diversity_sufficiency_gate.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_EVIDENCE_ACQUISITION_DEFICIT_MANIFEST_ABI_VERSION UINT32_C(141)
#define WM_EVIDENCE_ACQUISITION_DEFICIT_MANIFEST_COMPLETE UINT32_C(1)
#define WM_DEFICIT_COLLECT_DISTINCT_EVIDENCE UINT32_C(1)
#define WM_DEFICIT_IMPROVE_OR_RECALIBRATE_MODEL UINT32_C(2)
#define WM_DEFICIT_COMBINED UINT32_C(3)

typedef struct wm_evidence_acquisition_deficit_entry {
  uint64_t regime_key_identity;
  uint32_t deficit_class, source_diversity_deficit, marginal_coverage_failure;
  uint32_t simultaneous_coverage_failure, collection_requested, execution_requested;
  uint32_t reserved0, reserved1;
  uint64_t observation_deficit, environment_deficit, session_deficit, platform_deficit;
  uint64_t acquisition_domain_deficit, device_or_source_deficit;
  wm_source_diversity_stratum_result inherited;
} wm_evidence_acquisition_deficit_entry;

typedef struct wm_evidence_acquisition_deficit_manifest_request {
  uint32_t struct_size, abi_version, proposal_only, manifest_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t manifest_evidence_hash, manifest_id, manifest_provenance_hash;
  uint64_t expected_gate_identity;
  const wm_declared_source_diversity_sufficiency_gate_certificate* gate;
} wm_evidence_acquisition_deficit_manifest_request;

typedef struct wm_evidence_acquisition_deficit_manifest_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, manifest_revision;
  uint32_t stratum_count, abstained_stratum_count, manifest_entry_count;
  uint32_t exact_deficits_preserved, coverage_failures_separate;
  uint32_t qualified_entry_fabricated, collection_authorized, scheduling_authorized;
  uint32_t data_write_authorized, hardware_approved, execution_authorized;
  uint32_t scientific_sufficiency_proven, independence_proven;
  uint32_t representative_domains_proven, future_coverage_proven;
  uint32_t causal_identification_proven, model_adequacy_proven, reserved0;
  uint64_t manifest_evidence_hash, manifest_id, manifest_provenance_hash;
  uint64_t gate_identity, gate_id, audit_id, policy_id;
  uint64_t coverage_worst_regime_key_identity;
  uint64_t most_source_concentrated_regime_key_identity;
  wm_evidence_acquisition_deficit_entry entries[WM_MAX_PHYSICAL_REGIME_STRATA];
} wm_evidence_acquisition_deficit_manifest_certificate;

typedef struct wm_evidence_acquisition_deficit_manifest_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t manifest_entry_count, collection_authorized, scheduling_authorized;
  uint32_t data_write_authorized, hardware_approved, execution_authorized;
  uint32_t scientific_sufficiency_proven, independence_proven;
  uint32_t representative_domains_proven, future_coverage_proven;
  uint32_t causal_identification_proven, model_adequacy_proven;
  uint32_t controller_authorized, runtime_active, policy_authorized, safety_authorized;
  uint64_t manifest_id, gate_id, audit_id, policy_id;
} wm_evidence_acquisition_deficit_manifest_summary;

WM_KIN_API uint32_t wm_create_evidence_acquisition_deficit_manifest(
    const wm_evidence_acquisition_deficit_manifest_request*,
    wm_evidence_acquisition_deficit_manifest_certificate*,
    wm_evidence_acquisition_deficit_manifest_summary*);

#ifdef __cplusplus
}
#endif
#endif
