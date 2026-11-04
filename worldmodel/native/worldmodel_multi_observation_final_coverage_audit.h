#ifndef WORLDMODEL_MULTI_OBSERVATION_FINAL_COVERAGE_AUDIT_H
#define WORLDMODEL_MULTI_OBSERVATION_FINAL_COVERAGE_AUDIT_H

#include "worldmodel_final_partition_conformal_dynamics_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MULTI_OBSERVATION_FINAL_COVERAGE_AUDIT_ABI_VERSION UINT32_C(134)
#define WM_MULTI_OBSERVATION_FINAL_COVERAGE_COMPLETE UINT32_C(1)

typedef struct wm_final_coverage_channel_aggregate {
  uint64_t entity_id;
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint32_t dynamics_kind, reserved0, reserved1, reserved2;
  uint64_t observation_count, contained_count, partial_overlap_count, disjoint_count;
  uint64_t discrete_match_count, discrete_mismatch_count;
  double absolute_error_sum, mean_absolute_error, empirical_containment;
} wm_final_coverage_channel_aggregate;

typedef struct wm_multi_observation_final_coverage_request {
  uint32_t struct_size, abi_version, proposal_only, aggregation_revision;
  uint32_t final_audit_count, reserved0, reserved1, reserved2;
  uint64_t aggregation_evidence_hash, aggregation_id, aggregation_provenance_hash;
  uint64_t expected_final_audit_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  uint64_t expected_final_timing_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  const wm_final_partition_conformal_dynamics_audit_certificate* final_audits;
  const wm_exact_final_prediction_timing* final_timings;
} wm_multi_observation_final_coverage_request;

typedef struct wm_multi_observation_final_coverage_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, aggregation_revision;
  uint32_t final_audit_count, channel_count;
  uint32_t continuous_channel_count, discrete_channel_count;
  uint32_t schema_match, exact_timing_match, shared_calibration_lineage;
  uint32_t final_observations_unique, calibration_nonreuse_verified;
  uint32_t canonical_input_order, marginal_simultaneous_distinguished;
  uint32_t finite_arithmetic, exchangeability_assumed, exchangeability_observed;
  uint32_t exchangeability_proven, confidence_bound_proven;
  uint32_t repeated_future_coverage_proven, distribution_shift_robustness_proven;
  uint32_t causal_identification_proven, model_adequacy_proven, reserved0;
  uint64_t aggregation_evidence_hash, aggregation_id, aggregation_provenance_hash;
  uint64_t calibration_identity, calibration_id, calibration_audit_collection_identity;
  uint64_t fitting_partition_id, calibration_partition_id;
  uint64_t final_evaluation_partition_id;
  uint64_t embodiment_id, action_space_id, clock_domain_id;
  uint64_t seconds_numerator, ticks_denominator;
  uint64_t horizon_seconds_numerator, horizon_seconds_denominator;
  uint64_t continuous_observation_count, discrete_observation_count;
  uint64_t contained_count, partial_overlap_count, disjoint_count;
  uint64_t discrete_match_count, discrete_mismatch_count;
  uint64_t marginal_containment_numerator, marginal_containment_denominator;
  uint64_t simultaneous_containment_count, simultaneous_observation_count;
  uint64_t simultaneous_containment_numerator, simultaneous_containment_denominator;
  double absolute_error_sum, mean_absolute_error;
  double marginal_empirical_containment, simultaneous_empirical_containment;
  wm_final_coverage_channel_aggregate channels[WM_MAX_PHYSICAL_STATE_CHANNELS];
} wm_multi_observation_final_coverage_certificate;

typedef struct wm_multi_observation_final_coverage_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t final_audit_count, channel_count;
  uint32_t continuous_channel_count, discrete_channel_count;
  uint32_t exchangeability_assumed, exchangeability_observed;
  uint32_t exchangeability_proven, confidence_bound_proven;
  uint32_t repeated_future_coverage_proven, distribution_shift_robustness_proven;
  uint32_t causal_identification_proven, model_adequacy_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t aggregation_id, calibration_id, final_evaluation_partition_id;
  uint64_t marginal_containment_numerator, marginal_containment_denominator;
  uint64_t simultaneous_containment_numerator, simultaneous_containment_denominator;
} wm_multi_observation_final_coverage_summary;

WM_KIN_API uint32_t wm_aggregate_multi_observation_final_coverage(
    const wm_multi_observation_final_coverage_request*,
    wm_multi_observation_final_coverage_certificate*,
    wm_multi_observation_final_coverage_summary*);

#ifdef __cplusplus
}
#endif
#endif
