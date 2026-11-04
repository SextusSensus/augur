#ifndef WORLDMODEL_MULTI_SAMPLE_DYNAMICS_AUDIT_H
#define WORLDMODEL_MULTI_SAMPLE_DYNAMICS_AUDIT_H

#include "worldmodel_held_out_dynamics_prediction_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MULTI_SAMPLE_DYNAMICS_AUDIT_ABI_VERSION UINT32_C(131)
#define WM_MULTI_SAMPLE_DYNAMICS_AUDIT_COMPLETE UINT32_C(1)
#define WM_MAX_DYNAMICS_AUDIT_SAMPLES UINT32_C(32)

typedef struct wm_dynamics_channel_aggregate {
  uint64_t entity_id;
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint32_t dynamics_kind, reserved0, reserved1, reserved2;
  uint64_t observation_count, contained_count, partial_overlap_count, disjoint_count;
  uint64_t discrete_match_count, discrete_mismatch_count;
  double absolute_error_sum, mean_absolute_error, empirical_containment;
} wm_dynamics_channel_aggregate;

typedef struct wm_multi_sample_dynamics_audit_request {
  uint32_t struct_size, abi_version, proposal_only, aggregation_revision;
  uint32_t audit_count, reserved0, reserved1, reserved2;
  uint64_t aggregation_evidence_hash, aggregation_id, aggregation_provenance_hash;
  uint64_t expected_audit_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  uint64_t expected_timing_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  const wm_held_out_dynamics_prediction_audit_certificate* audits;
  const wm_exact_prediction_evaluation_timing* timings;
} wm_multi_sample_dynamics_audit_request;

typedef struct wm_multi_sample_dynamics_audit_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, aggregation_revision;
  uint32_t audit_count, channel_count, continuous_channel_count, discrete_channel_count;
  uint32_t schema_match, exact_timing_match, disjoint_evaluation, duplicate_free;
  uint32_t canonical_input_order, micro_macro_distinguished, finite_arithmetic;
  uint32_t iid_proven, exchangeability_proven, confidence_bound_proven;
  uint32_t future_coverage_proven, calibrated, causal_identification_proven;
  uint32_t model_adequacy_proven, reserved0;
  uint64_t aggregation_evidence_hash, aggregation_id, aggregation_provenance_hash;
  uint64_t dataset_id, evaluation_partition_id, embodiment_id, action_space_id;
  uint64_t clock_domain_id, seconds_numerator, ticks_denominator;
  uint64_t horizon_seconds_numerator, horizon_seconds_denominator;
  uint64_t continuous_observation_count, discrete_observation_count;
  uint64_t contained_count, partial_overlap_count, disjoint_count;
  uint64_t discrete_match_count, discrete_mismatch_count;
  uint64_t containment_numerator, containment_denominator;
  double absolute_error_sum, micro_mean_absolute_error;
  double macro_mean_absolute_error, micro_empirical_containment;
  double macro_empirical_containment;
  wm_dynamics_channel_aggregate channels[WM_MAX_PHYSICAL_STATE_CHANNELS];
} wm_multi_sample_dynamics_audit_certificate;

typedef struct wm_multi_sample_dynamics_audit_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t audit_count, channel_count, continuous_channel_count, discrete_channel_count;
  uint32_t iid_proven, exchangeability_proven, confidence_bound_proven;
  uint32_t future_coverage_proven, calibrated, causal_identification_proven;
  uint32_t model_adequacy_proven, controller_authorized, runtime_active;
  uint32_t hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t aggregation_id, dataset_id, evaluation_partition_id;
  uint64_t continuous_observation_count, containment_numerator, containment_denominator;
  double micro_mean_absolute_error, macro_mean_absolute_error;
} wm_multi_sample_dynamics_audit_summary;

WM_KIN_API uint32_t wm_aggregate_multi_sample_dynamics_audits(
    const wm_multi_sample_dynamics_audit_request*,
    wm_multi_sample_dynamics_audit_certificate*,
    wm_multi_sample_dynamics_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
