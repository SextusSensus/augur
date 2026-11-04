#ifndef WORLDMODEL_STRATUM_SOURCE_DEPENDENCE_AUDIT_H
#define WORLDMODEL_STRATUM_SOURCE_DEPENDENCE_AUDIT_H

#include "worldmodel_physical_evidence_source_domain_lineage.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_STRATUM_SOURCE_DEPENDENCE_AUDIT_ABI_VERSION UINT32_C(139)
#define WM_STRATUM_SOURCE_DEPENDENCE_AUDIT_COMPLETE UINT32_C(1)
#define WM_MAX_STRATUM_SOURCE_IDENTITIES UINT32_C(128)

typedef struct wm_source_dependent_coverage_stratum {
  wm_physical_regime_coverage_stratum coverage;
  uint64_t lineage_record_count;
  uint64_t unique_environment_count, unique_session_count, unique_platform_count;
  uint64_t unique_acquisition_domain_count, unique_device_or_source_count;
  uint64_t unique_configuration_count, unique_seed_or_replay_count;
  uint64_t acquisition_domain_contribution_counts[5];
  uint32_t repeated_environment, repeated_session, repeated_platform;
  uint32_t repeated_device_or_source, source_concentrated, reserved0, reserved1, reserved2;
} wm_source_dependent_coverage_stratum;

typedef struct wm_stratum_source_dependence_audit_request {
  uint32_t struct_size, abi_version, proposal_only, audit_revision;
  uint32_t final_audit_count, reserved0, reserved1, reserved2;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t expected_stratified_identity, expected_pooled_identity;
  uint64_t expected_final_audit_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  uint64_t expected_final_timing_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  uint64_t expected_evidence_descriptor_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  uint64_t expected_source_lineage_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  const wm_evidence_bound_regime_stratified_coverage_certificate* stratified;
  const wm_multi_observation_final_coverage_certificate* pooled;
  const wm_final_partition_conformal_dynamics_audit_certificate* final_audits;
  const wm_exact_final_prediction_timing* final_timings;
  const wm_evidence_bound_physical_regime_descriptor_certificate* evidence_descriptors;
  const wm_physical_evidence_source_domain_lineage_certificate* source_lineages;
} wm_stratum_source_dependence_audit_request;

typedef struct wm_stratum_source_dependence_audit_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, audit_revision;
  uint32_t final_audit_count, stratum_count, stratified_replay_match;
  uint32_t observation_bijection, coverage_statistics_preserved;
  uint32_t source_metrics_exact, source_truth_proven, independence_proven;
  uint32_t representative_domains_proven, confidence_bound_proven;
  uint32_t future_coverage_proven, distribution_shift_robustness_proven;
  uint32_t causal_identification_proven, reserved0;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t stratified_identity, stratified_id, pooled_identity, pooled_id;
  uint64_t calibration_identity, final_evaluation_partition_id;
  uint64_t embodiment_id, action_space_id, clock_domain_id;
  uint64_t coverage_worst_stratum_index, coverage_worst_regime_key_identity;
  uint64_t most_source_concentrated_stratum_index;
  uint64_t most_source_concentrated_regime_key_identity;
  wm_source_dependent_coverage_stratum strata[WM_MAX_PHYSICAL_REGIME_STRATA];
} wm_stratum_source_dependence_audit_certificate;

typedef struct wm_stratum_source_dependence_audit_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t final_audit_count, stratum_count, source_truth_proven;
  uint32_t independence_proven, representative_domains_proven;
  uint32_t confidence_bound_proven, future_coverage_proven;
  uint32_t distribution_shift_robustness_proven, causal_identification_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized, reserved0;
  uint64_t audit_id, stratified_id, pooled_id;
  uint64_t coverage_worst_regime_key_identity;
  uint64_t most_source_concentrated_regime_key_identity;
} wm_stratum_source_dependence_audit_summary;

WM_KIN_API uint32_t wm_audit_stratum_source_dependence(
    const wm_stratum_source_dependence_audit_request*,
    wm_stratum_source_dependence_audit_certificate*,
    wm_stratum_source_dependence_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
