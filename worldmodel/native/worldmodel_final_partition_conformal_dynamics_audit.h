#ifndef WORLDMODEL_FINAL_PARTITION_CONFORMAL_DYNAMICS_AUDIT_H
#define WORLDMODEL_FINAL_PARTITION_CONFORMAL_DYNAMICS_AUDIT_H

#include "worldmodel_split_conformal_dynamics_residual.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_FINAL_PARTITION_CONFORMAL_DYNAMICS_AUDIT_ABI_VERSION UINT32_C(133)
#define WM_FINAL_CONFORMAL_DYNAMICS_AUDIT_COMPLETE UINT32_C(1)

typedef struct wm_exact_final_prediction_timing {
  uint32_t struct_size, abi_version, proposal_only, timing_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t timing_evidence_hash, timing_id, timing_provenance_hash;
  uint64_t final_evaluation_partition_id, prediction_identity;
  uint64_t clock_domain_id, anchor_tick, observation_tick;
  uint64_t seconds_numerator, ticks_denominator;
  uint64_t elapsed_seconds_numerator, elapsed_seconds_denominator;
} wm_exact_final_prediction_timing;

typedef struct wm_calibration_nonreuse_witness {
  uint32_t struct_size, abi_version, proposal_only, witness_revision;
  uint32_t complete, reserved0, reserved1, reserved2;
  uint64_t witness_evidence_hash, witness_id, witness_provenance_hash;
  uint64_t calibration_certificate_identity, audit_collection_identity;
  uint64_t final_observation_identity, checked_calibration_audit_count;
} wm_calibration_nonreuse_witness;

typedef struct wm_final_conformal_dynamics_audit_channel {
  uint64_t entity_id;
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint32_t dynamics_kind, relation, reserved0, reserved1;
  double predicted_nominal, predicted_lower, predicted_upper;
  double observed_nominal, observed_lower, observed_upper;
  double signed_nominal_error, absolute_nominal_error;
} wm_final_conformal_dynamics_audit_channel;

typedef struct wm_final_partition_conformal_dynamics_audit_request {
  uint32_t struct_size, abi_version, proposal_only, audit_revision;
  uint32_t calibration_audit_count, reserved0, reserved1, reserved2;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t expected_calibration_identity, expected_prediction_identity;
  uint64_t expected_transition_identity, expected_observation_identity;
  uint64_t expected_timing_identity, expected_nonreuse_witness_identity;
  uint64_t expected_calibration_audit_collection_identity;
  const wm_split_conformal_dynamics_residual_certificate* calibration;
  const wm_interval_dynamics_baseline_certificate* prediction;
  const wm_physical_transition_sample_certificate* transition;
  const wm_physical_state_snapshot_binding_certificate* observation;
  const wm_exact_final_prediction_timing* timing;
  const wm_calibration_nonreuse_witness* nonreuse_witness;
  const wm_held_out_dynamics_prediction_audit_certificate* calibration_audits;
} wm_final_partition_conformal_dynamics_audit_request;

typedef struct wm_final_partition_conformal_dynamics_audit_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, audit_revision;
  uint32_t channel_count, continuous_channel_count, discrete_channel_count;
  uint32_t contained_count, partial_overlap_count, disjoint_count;
  uint32_t discrete_match_count, discrete_mismatch_count;
  uint32_t schema_match, exact_timing_match, final_partition_match;
  uint32_t calibration_nonreuse_verified, calibration_collection_match;
  uint32_t exchangeability_assumed, exchangeability_observed;
  uint32_t exchangeability_proven, repeated_future_coverage_proven;
  uint32_t simultaneous_coverage_proven, causal_identification_proven;
  uint32_t model_adequacy_proven, reserved0;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t calibration_identity, calibration_id;
  uint64_t prediction_identity, prediction_id;
  uint64_t transition_identity, transition_id;
  uint64_t observation_identity, observation_binding_id;
  uint64_t timing_identity, timing_id, nonreuse_witness_identity, nonreuse_witness_id;
  uint64_t calibration_audit_collection_identity;
  uint64_t fitting_partition_id, calibration_partition_id;
  uint64_t final_evaluation_partition_id;
  uint64_t candidate_id, embodiment_id, action_space_id, clock_domain_id;
  uint64_t anchor_tick, observation_tick;
  uint64_t horizon_seconds_numerator, horizon_seconds_denominator;
  uint64_t containment_numerator, containment_denominator;
  wm_final_conformal_dynamics_audit_channel channels[WM_MAX_PHYSICAL_STATE_CHANNELS];
} wm_final_partition_conformal_dynamics_audit_certificate;

typedef struct wm_final_partition_conformal_dynamics_audit_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t channel_count, continuous_channel_count, discrete_channel_count;
  uint32_t contained_count, partial_overlap_count, disjoint_count;
  uint32_t discrete_match_count, discrete_mismatch_count;
  uint32_t exchangeability_assumed, exchangeability_observed;
  uint32_t exchangeability_proven, repeated_future_coverage_proven;
  uint32_t simultaneous_coverage_proven, causal_identification_proven;
  uint32_t model_adequacy_proven, controller_authorized, runtime_active;
  uint32_t hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t audit_id, calibration_id, final_evaluation_partition_id;
  uint64_t containment_numerator, containment_denominator;
} wm_final_partition_conformal_dynamics_audit_summary;

WM_KIN_API uint32_t wm_audit_final_partition_conformal_dynamics(
    const wm_final_partition_conformal_dynamics_audit_request*,
    wm_final_partition_conformal_dynamics_audit_certificate*,
    wm_final_partition_conformal_dynamics_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
