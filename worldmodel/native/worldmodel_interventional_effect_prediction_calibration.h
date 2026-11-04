#ifndef WORLDMODEL_INTERVENTIONAL_EFFECT_PREDICTION_CALIBRATION_H
#define WORLDMODEL_INTERVENTIONAL_EFFECT_PREDICTION_CALIBRATION_H

#include "worldmodel_matched_physical_intervention_effect_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_INTERVENTIONAL_EFFECT_PREDICTION_CALIBRATION_ABI_VERSION UINT32_C(156)
#define WM_MAX_INTERVENTIONAL_CALIBRATION_CELLS \
  (WM_MAX_INTERVENTION_STRATA * WM_MAX_INTERVENTION_OUTCOME_CHANNELS)
#define WM_INTERVENTIONAL_EFFECT_CALIBRATED UINT32_C(1)
#define WM_INTERVENTIONAL_EFFECT_CALIBRATION_ABSTAINED UINT32_C(2)
#define WM_INTERVENTIONAL_CALIBRATION_ABSTAIN_EFFECT_UNAVAILABLE UINT32_C(1)
#define WM_INTERVENTIONAL_CALIBRATION_ABSTAIN_INCOMPLETE UINT32_C(2)
#define WM_INTERVENTIONAL_CALIBRATION_ABSTAIN_OUT_OF_TOLERANCE UINT32_C(3)

typedef struct wm_interventional_prediction_correspondence_row {
  uint32_t observed_result_index, action_hypothesis_index;
  uint32_t reference_hypothesis_index, evidence_domain;
  uint32_t fraction_bits, reserved0, reserved1, reserved2;
  uint64_t tolerance_numerator, tolerance_denominator;
  int64_t action_lower_fixed, action_nominal_fixed, action_upper_fixed;
  int64_t reference_lower_fixed, reference_nominal_fixed, reference_upper_fixed;
} wm_interventional_prediction_correspondence_row;

typedef struct wm_interventional_prediction_correspondence {
  uint32_t struct_size, abi_version, proposal_only, correspondence_revision;
  uint32_t row_count, hypothesis_count, reserved0, reserved1;
  uint64_t correspondence_evidence_hash, correspondence_id;
  uint64_t correspondence_provenance_hash;
  wm_interventional_prediction_correspondence_row
      rows[WM_MAX_INTERVENTIONAL_CALIBRATION_CELLS];
} wm_interventional_prediction_correspondence;

typedef struct wm_interventional_effect_calibration_result {
  uint64_t stratum_id, entity_id;
  uint32_t entity_kind, quantity_kind, component_index, unit, fraction_bits;
  uint32_t evidence_domain, within_tolerance, reserved0;
  uint64_t dynamics_model_id, regime_key_identity, initial_state_identity;
  uint64_t action_transition_identity, reference_transition_identity;
  int64_t observed_effect_numerator;
  uint64_t observed_effect_denominator;
  int64_t predicted_effect_numerator;
  uint64_t predicted_effect_denominator;
  int64_t predicted_lower_numerator, predicted_upper_numerator;
  uint64_t predicted_interval_denominator;
  int64_t residual_numerator;
  uint64_t residual_denominator, tolerance_numerator, tolerance_denominator;
} wm_interventional_effect_calibration_result;

typedef struct wm_interventional_effect_prediction_calibration_request {
  uint32_t struct_size, abi_version, proposal_only, calibration_revision;
  uint32_t hypothesis_count, reserved0, reserved1, reserved2;
  uint64_t calibration_evidence_hash, calibration_id, calibration_provenance_hash;
  uint64_t expected_intervention_audit_identity;
  uint64_t expected_action_descriptor_identity, expected_reference_descriptor_identity;
  uint64_t expected_correspondence_identity;
  const wm_matched_physical_intervention_effect_audit_certificate* intervention_audit;
  const wm_matched_physical_intervention_effect_audit_summary* intervention_audit_summary;
  const wm_transition_candidate_action_descriptor* action_descriptor;
  const wm_transition_candidate_action_descriptor* reference_descriptor;
  const wm_candidate_scenario_transition_hypothesis* hypotheses;
  const wm_interventional_prediction_correspondence* correspondence;
} wm_interventional_effect_prediction_calibration_request;

typedef struct wm_interventional_effect_prediction_calibration_certificate {
  uint32_t struct_size, abi_version, accepted, status, calibrated, abstained;
  uint32_t calibration_revision, abstention_reason;
  uint32_t required_cell_count, supplied_cell_count, aligned_cell_count;
  uint32_t within_tolerance_count, exact_endpoint_roundtrip;
  uint32_t exact_checked_rational_arithmetic, every_cell_aligned;
  uint32_t every_cell_within_tolerance, finite_interventional_calibration_proven;
  uint32_t future_calibration_proven, population_transport_proven;
  uint32_t universal_causal_identification_proven, dynamics_model_truth_proven;
  uint32_t objective_validity_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized, reserved0;
  uint64_t calibration_evidence_hash, calibration_id, calibration_provenance_hash;
  uint64_t intervention_audit_identity, intervention_audit_id;
  uint64_t action_descriptor_identity, action_descriptor_id;
  uint64_t reference_descriptor_identity, reference_descriptor_id;
  uint64_t correspondence_identity, correspondence_id;
  wm_interventional_effect_calibration_result
      results[WM_MAX_INTERVENTIONAL_CALIBRATION_CELLS];
} wm_interventional_effect_prediction_calibration_certificate;

typedef struct wm_interventional_effect_prediction_calibration_summary {
  uint32_t struct_size, abi_version, status, accepted, calibrated, abstained;
  uint32_t proposal_only, abstention_reason;
  uint32_t required_cell_count, supplied_cell_count, aligned_cell_count;
  uint32_t within_tolerance_count, exact_endpoint_roundtrip;
  uint32_t exact_checked_rational_arithmetic, every_cell_aligned;
  uint32_t every_cell_within_tolerance, finite_interventional_calibration_proven;
  uint32_t future_calibration_proven, population_transport_proven;
  uint32_t universal_causal_identification_proven, dynamics_model_truth_proven;
  uint32_t objective_validity_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t calibration_id, intervention_audit_id;
  uint64_t action_descriptor_id, reference_descriptor_id, correspondence_id;
} wm_interventional_effect_prediction_calibration_summary;

WM_KIN_API uint32_t wm_calibrate_interventional_effect_predictions(
    const wm_interventional_effect_prediction_calibration_request*,
    wm_interventional_effect_prediction_calibration_certificate*,
    wm_interventional_effect_prediction_calibration_summary*);

#ifdef __cplusplus
}
#endif
#endif
