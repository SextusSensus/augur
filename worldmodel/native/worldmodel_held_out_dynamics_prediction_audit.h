#ifndef WORLDMODEL_HELD_OUT_DYNAMICS_PREDICTION_AUDIT_H
#define WORLDMODEL_HELD_OUT_DYNAMICS_PREDICTION_AUDIT_H

#include "worldmodel_interval_dynamics_baseline.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_HELD_OUT_DYNAMICS_PREDICTION_AUDIT_ABI_VERSION UINT32_C(130)
#define WM_DYNAMICS_AUDIT_COMPLETE UINT32_C(1)

#define WM_PREDICTION_RELATION_CONTAINED UINT32_C(1)
#define WM_PREDICTION_RELATION_PARTIAL_OVERLAP UINT32_C(2)
#define WM_PREDICTION_RELATION_DISJOINT UINT32_C(3)
#define WM_PREDICTION_RELATION_DISCRETE_MATCH UINT32_C(4)
#define WM_PREDICTION_RELATION_DISCRETE_MISMATCH UINT32_C(5)

typedef struct wm_exact_prediction_evaluation_timing {
  uint32_t struct_size, abi_version, proposal_only, timing_revision;
  uint32_t disjoint_declared, reserved0, reserved1, reserved2;
  uint64_t timing_evidence_hash, timing_id, timing_provenance_hash;
  uint64_t dataset_id, training_partition_id, evaluation_partition_id;
  uint64_t training_transition_identity, clock_domain_id;
  uint64_t anchor_tick, observation_tick;
  uint64_t seconds_numerator, ticks_denominator;
  uint64_t elapsed_seconds_numerator, elapsed_seconds_denominator;
} wm_exact_prediction_evaluation_timing;

typedef struct wm_dynamics_prediction_audit_channel {
  uint64_t entity_id;
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint32_t dynamics_kind, relation, reserved0, reserved1;
  double predicted_nominal, predicted_lower, predicted_upper;
  double observed_nominal, observed_lower, observed_upper;
  double signed_nominal_error, absolute_nominal_error;
} wm_dynamics_prediction_audit_channel;

typedef struct wm_held_out_dynamics_prediction_audit_request {
  uint32_t struct_size, abi_version, proposal_only, audit_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t expected_prediction_identity, expected_transition_identity;
  uint64_t expected_observation_identity, expected_timing_identity;
  const wm_interval_dynamics_baseline_certificate* prediction;
  const wm_physical_transition_sample_certificate* training_transition;
  const wm_physical_state_snapshot_binding_certificate* observation;
  const wm_exact_prediction_evaluation_timing* timing;
} wm_held_out_dynamics_prediction_audit_request;

typedef struct wm_held_out_dynamics_prediction_audit_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, audit_revision;
  uint32_t channel_count, continuous_channel_count, discrete_channel_count;
  uint32_t contained_count, partial_overlap_count, disjoint_count;
  uint32_t discrete_match_count, discrete_mismatch_count;
  uint32_t schema_match, timing_match, disjoint_evaluation;
  uint32_t iid_proven, future_coverage_proven, calibrated;
  uint32_t causal_identification_proven, model_adequacy_proven, reserved0;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t prediction_identity, prediction_id, transition_identity, transition_id;
  uint64_t observation_identity, observation_binding_id, timing_identity, timing_id;
  uint64_t dataset_id, training_partition_id, evaluation_partition_id;
  uint64_t candidate_id, embodiment_id, action_space_id, clock_domain_id;
  uint64_t anchor_tick, observation_tick;
  uint64_t horizon_seconds_numerator, horizon_seconds_denominator;
  uint64_t containment_numerator, containment_denominator;
  wm_dynamics_prediction_audit_channel channels[WM_MAX_PHYSICAL_STATE_CHANNELS];
} wm_held_out_dynamics_prediction_audit_certificate;

typedef struct wm_held_out_dynamics_prediction_audit_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t channel_count, continuous_channel_count, discrete_channel_count;
  uint32_t contained_count, partial_overlap_count, disjoint_count;
  uint32_t discrete_match_count, discrete_mismatch_count;
  uint32_t iid_proven, future_coverage_proven, calibrated;
  uint32_t causal_identification_proven, model_adequacy_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t audit_id, candidate_id, dataset_id, evaluation_partition_id;
  uint64_t containment_numerator, containment_denominator;
} wm_held_out_dynamics_prediction_audit_summary;

WM_KIN_API uint32_t wm_audit_held_out_dynamics_prediction(
    const wm_held_out_dynamics_prediction_audit_request*,
    wm_held_out_dynamics_prediction_audit_certificate*,
    wm_held_out_dynamics_prediction_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
