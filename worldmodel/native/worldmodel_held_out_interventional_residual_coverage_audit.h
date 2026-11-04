#ifndef WORLDMODEL_HELD_OUT_INTERVENTIONAL_RESIDUAL_COVERAGE_AUDIT_H
#define WORLDMODEL_HELD_OUT_INTERVENTIONAL_RESIDUAL_COVERAGE_AUDIT_H

#include "worldmodel_interventional_effect_prediction_calibration.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_HELD_OUT_INTERVENTIONAL_RESIDUAL_COVERAGE_AUDIT_ABI_VERSION UINT32_C(157)
#define WM_MAX_INTERVENTIONAL_COVERAGE_SAMPLES UINT32_C(64)
#define WM_MAX_INTERVENTIONAL_COVERAGE_STRATA UINT32_C(16)
#define WM_INTERVENTIONAL_COVERAGE_ROLE_CALIBRATION UINT32_C(1)
#define WM_INTERVENTIONAL_COVERAGE_ROLE_HELD_OUT UINT32_C(2)
#define WM_INTERVENTIONAL_COVERAGE_AUDITED UINT32_C(1)
#define WM_INTERVENTIONAL_COVERAGE_ABSTAINED UINT32_C(2)
#define WM_INTERVENTIONAL_COVERAGE_ABSTAIN_CALIBRATION_UNAVAILABLE UINT32_C(1)
#define WM_INTERVENTIONAL_COVERAGE_ABSTAIN_SPLIT_CONTAMINATION UINT32_C(2)
#define WM_INTERVENTIONAL_COVERAGE_ABSTAIN_CALIBRATION_RANK UINT32_C(3)
#define WM_INTERVENTIONAL_COVERAGE_ABSTAIN_HELD_OUT_COUNT UINT32_C(4)
#define WM_INTERVENTIONAL_COVERAGE_ABSTAIN_INCOMPLETE_STRATUM UINT32_C(5)

typedef struct wm_interventional_residual_coverage_sample {
  uint32_t role, calibration_cell_index, assignment_mechanism, reserved0;
  uint64_t episode_id, intervention_source_id, observation_id, state_identity;
  uint64_t fitting_partition_id, calibration_partition_id, held_out_partition_id;
  uint64_t embodiment_id, action_space_id;
  uint64_t horizon_numerator, horizon_denominator;
  uint64_t expected_calibration_identity;
  const wm_interventional_effect_prediction_calibration_certificate* calibration;
  const wm_interventional_effect_prediction_calibration_summary* calibration_summary;
} wm_interventional_residual_coverage_sample;

typedef struct wm_interventional_residual_coverage_sample_result {
  uint32_t canonical_index, input_index, role, covered;
  uint64_t episode_id, intervention_source_id, observation_id, state_identity;
  uint64_t calibration_identity, intervention_audit_identity;
  uint64_t action_transition_identity, reference_transition_identity;
  int64_t residual_numerator;
  uint64_t residual_denominator, absolute_residual_numerator;
  uint64_t absolute_residual_denominator;
} wm_interventional_residual_coverage_sample_result;

typedef struct wm_interventional_residual_coverage_stratum_result {
  uint32_t evidence_domain, assignment_mechanism, entity_kind, quantity_kind;
  uint32_t component_index, unit, calibration_count, held_out_count;
  uint32_t order_statistic_rank, covered_count, complete, reserved0;
  uint64_t dynamics_model_id, regime_key_identity, embodiment_id, action_space_id;
  uint64_t horizon_numerator, horizon_denominator, entity_id;
  uint64_t bound_numerator, bound_denominator;
  uint64_t coverage_numerator, coverage_denominator;
} wm_interventional_residual_coverage_stratum_result;

typedef struct wm_held_out_interventional_residual_coverage_audit_request {
  uint32_t struct_size, abi_version, proposal_only, audit_revision;
  uint32_t sample_count, minimum_calibration_count, minimum_held_out_count, reserved0;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t alpha_numerator, alpha_denominator;
  const wm_interventional_residual_coverage_sample* samples;
} wm_held_out_interventional_residual_coverage_audit_request;

typedef struct wm_held_out_interventional_residual_coverage_audit_certificate {
  uint32_t struct_size, abi_version, accepted, status, audited, abstained;
  uint32_t audit_revision, abstention_reason, sample_count, stratum_count;
  uint32_t minimum_calibration_count, minimum_held_out_count;
  uint32_t canonical_input_order, unique_lineage_verified;
  uint32_t partition_isolation_verified, exact_checked_rational_arithmetic;
  uint32_t every_stratum_complete, finite_held_out_coverage_audited;
  uint32_t exchangeability_assumed, exchangeability_proven;
  uint32_t iid_sampling_proven, guaranteed_conformal_coverage_proven;
  uint32_t future_calibration_proven, population_transport_proven;
  uint32_t universal_causal_identification_proven, dynamics_model_truth_proven;
  uint32_t objective_validity_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint32_t reserved0, reserved1;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t alpha_numerator, alpha_denominator;
  uint64_t canonical_sample_collection_identity;
  wm_interventional_residual_coverage_sample_result
      samples[WM_MAX_INTERVENTIONAL_COVERAGE_SAMPLES];
  wm_interventional_residual_coverage_stratum_result
      strata[WM_MAX_INTERVENTIONAL_COVERAGE_STRATA];
} wm_held_out_interventional_residual_coverage_audit_certificate;

typedef struct wm_held_out_interventional_residual_coverage_audit_summary {
  uint32_t struct_size, abi_version, status, accepted, audited, abstained;
  uint32_t proposal_only, abstention_reason, sample_count, stratum_count;
  uint32_t every_stratum_complete, finite_held_out_coverage_audited;
  uint32_t exchangeability_proven, guaranteed_conformal_coverage_proven;
  uint32_t future_calibration_proven, population_transport_proven;
  uint32_t universal_causal_identification_proven, dynamics_model_truth_proven;
  uint32_t objective_validity_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t audit_id, alpha_numerator, alpha_denominator;
  uint64_t canonical_sample_collection_identity;
} wm_held_out_interventional_residual_coverage_audit_summary;

WM_KIN_API uint32_t wm_audit_held_out_interventional_residual_coverage(
    const wm_held_out_interventional_residual_coverage_audit_request*,
    wm_held_out_interventional_residual_coverage_audit_certificate*,
    wm_held_out_interventional_residual_coverage_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
