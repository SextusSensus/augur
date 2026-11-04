#ifndef WORLDMODEL_DECLARED_SOURCE_DIVERSITY_SUFFICIENCY_GATE_H
#define WORLDMODEL_DECLARED_SOURCE_DIVERSITY_SUFFICIENCY_GATE_H

#include "worldmodel_stratum_source_dependence_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_DECLARED_SOURCE_DIVERSITY_SUFFICIENCY_GATE_ABI_VERSION UINT32_C(140)
#define WM_SOURCE_DIVERSITY_GATE_COMPLETE UINT32_C(1)

typedef struct wm_declared_source_diversity_policy {
  uint32_t struct_size, abi_version, proposal_only, policy_revision;
  uint32_t exploratory, outcome_derived, reserved0, reserved1;
  uint64_t policy_evidence_hash, policy_id, policy_provenance_hash;
  uint64_t minimum_observations, minimum_environments, minimum_sessions;
  uint64_t minimum_platforms, minimum_acquisition_domains;
  uint64_t minimum_devices_or_sources;
  uint64_t minimum_marginal_numerator, minimum_marginal_denominator;
  uint64_t minimum_simultaneous_numerator, minimum_simultaneous_denominator;
} wm_declared_source_diversity_policy;

typedef struct wm_source_diversity_stratum_result {
  uint64_t regime_key_identity;
  uint32_t observations_pass, environments_pass, sessions_pass, platforms_pass;
  uint32_t acquisition_domains_pass, devices_or_sources_pass;
  uint32_t marginal_coverage_pass, simultaneous_coverage_pass;
  uint32_t source_diversity_pass, coverage_pass, qualified, abstained;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t observation_deficit, environment_deficit, session_deficit, platform_deficit;
  uint64_t acquisition_domain_deficit, device_or_source_deficit;
  wm_source_dependent_coverage_stratum inherited;
} wm_source_diversity_stratum_result;

typedef struct wm_declared_source_diversity_sufficiency_gate_request {
  uint32_t struct_size, abi_version, proposal_only, gate_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t gate_evidence_hash, gate_id, gate_provenance_hash;
  uint64_t expected_audit_identity, expected_policy_identity;
  const wm_stratum_source_dependence_audit_certificate* audit;
  const wm_declared_source_diversity_policy* policy;
} wm_declared_source_diversity_sufficiency_gate_request;

typedef struct wm_declared_source_diversity_sufficiency_gate_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, gate_revision;
  uint32_t stratum_count, qualified_stratum_count, abstained_stratum_count;
  uint32_t collection_qualified, policy_exploratory, policy_outcome_derived;
  uint32_t inherited_audit_preserved, exact_rational_comparison;
  uint32_t independence_proven, representative_domains_proven;
  uint32_t threshold_scientific_sufficiency_proven, confidence_bound_proven;
  uint32_t future_coverage_proven, causal_identification_proven, reserved0;
  uint64_t gate_evidence_hash, gate_id, gate_provenance_hash;
  uint64_t audit_identity, audit_id, policy_identity, policy_id;
  uint64_t coverage_worst_regime_key_identity;
  uint64_t most_source_concentrated_regime_key_identity;
  wm_declared_source_diversity_policy policy;
  wm_source_diversity_stratum_result strata[WM_MAX_PHYSICAL_REGIME_STRATA];
} wm_declared_source_diversity_sufficiency_gate_certificate;

typedef struct wm_declared_source_diversity_sufficiency_gate_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t stratum_count, qualified_stratum_count, abstained_stratum_count;
  uint32_t collection_qualified, policy_exploratory;
  uint32_t independence_proven, representative_domains_proven;
  uint32_t threshold_scientific_sufficiency_proven, confidence_bound_proven;
  uint32_t future_coverage_proven, causal_identification_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized, reserved0;
  uint64_t gate_id, audit_id, policy_id;
} wm_declared_source_diversity_sufficiency_gate_summary;

WM_KIN_API uint32_t wm_apply_declared_source_diversity_gate(
    const wm_declared_source_diversity_sufficiency_gate_request*,
    wm_declared_source_diversity_sufficiency_gate_certificate*,
    wm_declared_source_diversity_sufficiency_gate_summary*);

#ifdef __cplusplus
}
#endif
#endif
