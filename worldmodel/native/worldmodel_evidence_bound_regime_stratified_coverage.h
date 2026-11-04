#ifndef WORLDMODEL_EVIDENCE_BOUND_REGIME_STRATIFIED_COVERAGE_H
#define WORLDMODEL_EVIDENCE_BOUND_REGIME_STRATIFIED_COVERAGE_H

#include "worldmodel_evidence_bound_physical_regime_descriptor.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_EVIDENCE_BOUND_REGIME_STRATIFIED_COVERAGE_ABI_VERSION UINT32_C(137)
#define WM_EVIDENCE_BOUND_REGIME_STRATIFIED_COVERAGE_COMPLETE UINT32_C(1)

typedef struct wm_evidence_bound_regime_stratified_coverage_request {
  uint32_t struct_size, abi_version, proposal_only, analysis_revision;
  uint32_t final_audit_count, reserved0, reserved1, reserved2;
  uint64_t analysis_evidence_hash, analysis_id, analysis_provenance_hash;
  uint64_t expected_pooled_identity;
  uint64_t expected_final_audit_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  uint64_t expected_final_timing_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  uint64_t expected_evidence_descriptor_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  const wm_multi_observation_final_coverage_certificate* pooled;
  const wm_final_partition_conformal_dynamics_audit_certificate* final_audits;
  const wm_exact_final_prediction_timing* final_timings;
  const wm_evidence_bound_physical_regime_descriptor_certificate* evidence_descriptors;
} wm_evidence_bound_regime_stratified_coverage_request;

typedef struct wm_evidence_bound_regime_stratified_coverage_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, analysis_revision;
  uint32_t final_audit_count, stratum_count, continuous_channel_count;
  uint32_t discrete_channel_count, pooled_match, shared_lineage;
  uint32_t evidence_bijection, evidence_keys_used;
  uint32_t declared_agreement_count, declared_disagreement_count;
  uint32_t evidence_source_truth_proven, environment_complete_proven;
  uint32_t representative_regime_sampling_proven, exchangeability_proven;
  uint32_t confidence_bound_proven, future_coverage_proven;
  uint32_t distribution_shift_robustness_proven, causal_identification_proven;
  uint32_t model_adequacy_proven, reserved0;
  uint64_t analysis_evidence_hash, analysis_id, analysis_provenance_hash;
  uint64_t pooled_identity, pooled_id, calibration_identity;
  uint64_t calibration_audit_collection_identity;
  uint64_t fitting_partition_id, calibration_partition_id;
  uint64_t final_evaluation_partition_id;
  uint64_t embodiment_id, action_space_id, clock_domain_id;
  uint64_t seconds_numerator, ticks_denominator;
  uint64_t horizon_seconds_numerator, horizon_seconds_denominator;
  uint64_t worst_stratum_index, worst_regime_key_identity;
  wm_physical_regime_coverage_stratum strata[WM_MAX_PHYSICAL_REGIME_STRATA];
} wm_evidence_bound_regime_stratified_coverage_certificate;

typedef struct wm_evidence_bound_regime_stratified_coverage_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t final_audit_count, stratum_count;
  uint32_t declared_agreement_count, declared_disagreement_count;
  uint32_t evidence_source_truth_proven, environment_complete_proven;
  uint32_t representative_regime_sampling_proven, exchangeability_proven;
  uint32_t confidence_bound_proven, future_coverage_proven;
  uint32_t distribution_shift_robustness_proven, causal_identification_proven;
  uint32_t model_adequacy_proven, controller_authorized, runtime_active;
  uint32_t hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t analysis_id, pooled_id, calibration_identity;
  uint64_t worst_stratum_index, worst_regime_key_identity;
} wm_evidence_bound_regime_stratified_coverage_summary;

WM_KIN_API uint32_t wm_analyze_evidence_bound_regime_stratified_coverage(
    const wm_evidence_bound_regime_stratified_coverage_request*,
    wm_evidence_bound_regime_stratified_coverage_certificate*,
    wm_evidence_bound_regime_stratified_coverage_summary*);

#ifdef __cplusplus
}
#endif
#endif
