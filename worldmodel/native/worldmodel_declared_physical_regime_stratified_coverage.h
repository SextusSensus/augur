#ifndef WORLDMODEL_DECLARED_PHYSICAL_REGIME_STRATIFIED_COVERAGE_H
#define WORLDMODEL_DECLARED_PHYSICAL_REGIME_STRATIFIED_COVERAGE_H

#include "worldmodel_multi_observation_final_coverage_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_DECLARED_PHYSICAL_REGIME_STRATIFIED_COVERAGE_ABI_VERSION UINT32_C(135)
#define WM_PHYSICAL_REGIME_STRATIFIED_COVERAGE_COMPLETE UINT32_C(1)
#define WM_MAX_PHYSICAL_REGIME_STRATA UINT32_C(16)
#define WM_REGIME_CONTACT_FREE UINT32_C(1)
#define WM_REGIME_CONTACT_STICKING UINT32_C(2)
#define WM_REGIME_CONTACT_SLIDING UINT32_C(3)
#define WM_REGIME_CONTACT_INTERMITTENT UINT32_C(4)
#define WM_REGIME_UNIT_DIMENSIONLESS UINT32_C(1)
#define WM_REGIME_UNIT_KILOGRAM UINT32_C(2)
#define WM_REGIME_UNIT_NEWTON UINT32_C(3)

typedef struct wm_physical_regime_key {
  uint32_t contact_mode, friction_unit, payload_unit, disturbance_unit;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  double friction_lower, friction_upper;
  double payload_mass_lower, payload_mass_upper;
  double disturbance_force_lower, disturbance_force_upper;
} wm_physical_regime_key;

typedef struct wm_declared_physical_regime_descriptor {
  uint32_t struct_size, abi_version, proposal_only, descriptor_revision;
  uint32_t source_kind, outcome_blind_declared, descriptor_truth_proven, reserved0;
  uint64_t descriptor_evidence_hash, descriptor_id, descriptor_provenance_hash;
  uint64_t final_audit_identity, regime_key_identity;
  wm_physical_regime_key key;
} wm_declared_physical_regime_descriptor;

typedef struct wm_physical_regime_coverage_stratum {
  uint64_t regime_key_identity;
  wm_physical_regime_key key;
  uint64_t observation_count, continuous_observation_count, discrete_observation_count;
  uint64_t contained_count, partial_overlap_count, disjoint_count;
  uint64_t discrete_match_count, discrete_mismatch_count;
  uint64_t marginal_numerator, marginal_denominator;
  uint64_t simultaneous_containment_count, simultaneous_numerator, simultaneous_denominator;
  double absolute_error_sum, mean_absolute_error;
  double marginal_empirical_containment, simultaneous_empirical_containment;
} wm_physical_regime_coverage_stratum;

typedef struct wm_declared_physical_regime_stratified_coverage_request {
  uint32_t struct_size, abi_version, proposal_only, analysis_revision;
  uint32_t final_audit_count, reserved0, reserved1, reserved2;
  uint64_t analysis_evidence_hash, analysis_id, analysis_provenance_hash;
  uint64_t expected_pooled_identity;
  uint64_t expected_final_audit_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  uint64_t expected_final_timing_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  uint64_t expected_descriptor_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  const wm_multi_observation_final_coverage_certificate* pooled;
  const wm_final_partition_conformal_dynamics_audit_certificate* final_audits;
  const wm_exact_final_prediction_timing* final_timings;
  const wm_declared_physical_regime_descriptor* descriptors;
} wm_declared_physical_regime_stratified_coverage_request;

typedef struct wm_declared_physical_regime_stratified_coverage_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, analysis_revision;
  uint32_t final_audit_count, stratum_count, continuous_channel_count;
  uint32_t discrete_channel_count, pooled_match, shared_lineage;
  uint32_t descriptors_dimensioned, outcome_blind_assignment;
  uint32_t descriptor_truth_proven, representative_regime_sampling_proven;
  uint32_t exchangeability_proven, confidence_bound_proven;
  uint32_t future_coverage_proven, distribution_shift_robustness_proven;
  uint32_t causal_identification_proven, model_adequacy_proven, reserved0;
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
} wm_declared_physical_regime_stratified_coverage_certificate;

typedef struct wm_declared_physical_regime_stratified_coverage_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t final_audit_count, stratum_count;
  uint32_t descriptor_truth_proven, representative_regime_sampling_proven;
  uint32_t exchangeability_proven, confidence_bound_proven;
  uint32_t future_coverage_proven, distribution_shift_robustness_proven;
  uint32_t causal_identification_proven, model_adequacy_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t analysis_id, pooled_id, calibration_identity;
  uint64_t worst_stratum_index, worst_regime_key_identity;
} wm_declared_physical_regime_stratified_coverage_summary;

WM_KIN_API uint32_t wm_analyze_declared_physical_regime_stratified_coverage(
    const wm_declared_physical_regime_stratified_coverage_request*,
    wm_declared_physical_regime_stratified_coverage_certificate*,
    wm_declared_physical_regime_stratified_coverage_summary*);

#ifdef __cplusplus
}
#endif
#endif
