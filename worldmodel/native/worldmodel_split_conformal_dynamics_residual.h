#ifndef WORLDMODEL_SPLIT_CONFORMAL_DYNAMICS_RESIDUAL_H
#define WORLDMODEL_SPLIT_CONFORMAL_DYNAMICS_RESIDUAL_H

#include "worldmodel_multi_sample_dynamics_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_SPLIT_CONFORMAL_DYNAMICS_RESIDUAL_ABI_VERSION UINT32_C(132)
#define WM_SPLIT_CONFORMAL_DYNAMICS_RESIDUAL_COMPLETE UINT32_C(1)

typedef struct wm_dynamics_conformal_partition_policy {
  uint32_t struct_size, abi_version, proposal_only, policy_revision;
  uint32_t exchangeability_assumed, reserved0, reserved1, reserved2;
  uint64_t policy_evidence_hash, policy_id, policy_provenance_hash;
  uint64_t fitting_partition_id, calibration_partition_id;
  uint64_t final_evaluation_partition_id;
  uint64_t alpha_numerator, alpha_denominator;
} wm_dynamics_conformal_partition_policy;

typedef struct wm_conformal_dynamics_channel {
  uint64_t entity_id;
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint32_t dynamics_kind, radius_applicable, calibration_sample_count;
  uint32_t order_statistic_rank, calibration_contained_count;
  uint32_t reserved0, reserved1, reserved2;
  double residual_radius;
  double original_nominal, original_lower, original_upper;
  double inflated_nominal, inflated_lower, inflated_upper;
} wm_conformal_dynamics_channel;

typedef struct wm_split_conformal_dynamics_residual_request {
  uint32_t struct_size, abi_version, proposal_only, calibration_revision;
  uint32_t calibration_audit_count, reserved0, reserved1, reserved2;
  uint64_t calibration_evidence_hash, calibration_id, calibration_provenance_hash;
  uint64_t expected_prediction_identity, expected_policy_identity;
  uint64_t expected_audit_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  uint64_t expected_timing_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  const wm_interval_dynamics_baseline_certificate* prediction;
  const wm_dynamics_conformal_partition_policy* policy;
  const wm_held_out_dynamics_prediction_audit_certificate* calibration_audits;
  const wm_exact_prediction_evaluation_timing* calibration_timings;
} wm_split_conformal_dynamics_residual_request;

typedef struct wm_split_conformal_dynamics_residual_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, calibration_revision;
  uint32_t calibration_audit_count, channel_count;
  uint32_t continuous_channel_count, discrete_channel_count;
  uint32_t schema_match, exact_timing_match, partition_isolation;
  uint32_t duplicate_free, canonical_input_order, rank_math_verified;
  uint32_t directed_rounding_verified, discrete_semantics_preserved;
  uint32_t exchangeability_assumed, exchangeability_observed;
  uint32_t exchangeability_proven, marginal_future_coverage_proven;
  uint32_t simultaneous_coverage_proven, causal_identification_proven;
  uint32_t model_adequacy_proven, reserved0;
  uint64_t calibration_evidence_hash, calibration_id, calibration_provenance_hash;
  uint64_t prediction_identity, prediction_id, policy_identity, policy_id;
  uint64_t audit_collection_identity, timing_collection_identity;
  uint64_t fitting_partition_id, calibration_partition_id;
  uint64_t final_evaluation_partition_id;
  uint64_t embodiment_id, action_space_id, clock_domain_id;
  uint64_t seconds_numerator, ticks_denominator;
  uint64_t horizon_seconds_numerator, horizon_seconds_denominator;
  uint64_t alpha_numerator, alpha_denominator, order_statistic_rank;
  wm_conformal_dynamics_channel channels[WM_MAX_PHYSICAL_STATE_CHANNELS];
} wm_split_conformal_dynamics_residual_certificate;

typedef struct wm_split_conformal_dynamics_residual_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t calibration_audit_count, channel_count;
  uint32_t continuous_channel_count, discrete_channel_count;
  uint32_t exchangeability_assumed, exchangeability_observed;
  uint32_t exchangeability_proven, marginal_future_coverage_proven;
  uint32_t simultaneous_coverage_proven, causal_identification_proven;
  uint32_t model_adequacy_proven, controller_authorized, runtime_active;
  uint32_t hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t calibration_id, prediction_id, fitting_partition_id;
  uint64_t calibration_partition_id, final_evaluation_partition_id;
  uint64_t alpha_numerator, alpha_denominator, order_statistic_rank;
} wm_split_conformal_dynamics_residual_summary;

WM_KIN_API uint32_t wm_calibrate_split_conformal_dynamics_residual(
    const wm_split_conformal_dynamics_residual_request*,
    wm_split_conformal_dynamics_residual_certificate*,
    wm_split_conformal_dynamics_residual_summary*);

#ifdef __cplusplus
}
#endif
#endif
