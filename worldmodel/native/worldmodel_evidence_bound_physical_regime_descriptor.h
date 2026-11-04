#ifndef WORLDMODEL_EVIDENCE_BOUND_PHYSICAL_REGIME_DESCRIPTOR_H
#define WORLDMODEL_EVIDENCE_BOUND_PHYSICAL_REGIME_DESCRIPTOR_H

#include "worldmodel_declared_physical_regime_stratified_coverage.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_EVIDENCE_BOUND_PHYSICAL_REGIME_DESCRIPTOR_ABI_VERSION UINT32_C(136)
#define WM_EVIDENCE_BOUND_PHYSICAL_REGIME_COMPLETE UINT32_C(1)
#define WM_REGIME_EVIDENCE_CONTACT_MODE UINT32_C(1)
#define WM_REGIME_EVIDENCE_FRICTION UINT32_C(2)
#define WM_REGIME_EVIDENCE_PAYLOAD_MASS UINT32_C(3)
#define WM_REGIME_EVIDENCE_DISTURBANCE_FORCE UINT32_C(4)
#define WM_REGIME_EVIDENCE_SOURCE_DIRECT UINT32_C(1)
#define WM_REGIME_EVIDENCE_SOURCE_CALIBRATED_ESTIMATOR UINT32_C(2)
#define WM_REGIME_EVIDENCE_SOURCE_SIMULATOR UINT32_C(3)
#define WM_REGIME_EVIDENCE_SOURCE_OPERATOR UINT32_C(4)

typedef struct wm_physical_regime_evidence_receipt {
  uint32_t struct_size, abi_version, proposal_only, receipt_revision;
  uint32_t quantity_kind, unit, source_kind, calibrated;
  uint32_t outcome_independent_declared, discrete_value;
  uint32_t reserved0, reserved1;
  uint64_t receipt_evidence_hash, receipt_id, receipt_provenance_hash;
  uint64_t final_audit_identity, final_observation_identity, embodiment_id;
  uint64_t clock_domain_id, observation_tick, final_evaluation_partition_id;
  uint64_t calibration_id, uncertainty_provenance_hash;
  double lower_bound, upper_bound;
} wm_physical_regime_evidence_receipt;

typedef struct wm_evidence_bound_physical_regime_descriptor_request {
  uint32_t struct_size, abi_version, proposal_only, binding_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t binding_evidence_hash, binding_id, binding_provenance_hash;
  uint64_t expected_final_audit_identity, expected_timing_identity;
  uint64_t expected_descriptor_identity;
  uint64_t expected_receipt_identities[4];
  const wm_final_partition_conformal_dynamics_audit_certificate* final_audit;
  const wm_exact_final_prediction_timing* timing;
  const wm_declared_physical_regime_descriptor* descriptor;
  const wm_physical_regime_evidence_receipt* receipts;
} wm_evidence_bound_physical_regime_descriptor_request;

typedef struct wm_evidence_bound_physical_regime_descriptor_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, binding_revision;
  uint32_t receipt_count, contact_mode_match, interval_containment;
  uint32_t unit_consistency, observation_match, exact_timing_match;
  uint32_t evidence_present, calibration_declared;
  uint32_t sensor_truth_proven, estimator_correctness_proven;
  uint32_t environment_complete_proven, causal_identification_proven;
  uint32_t representative_regime_proven, reserved0;
  uint64_t binding_evidence_hash, binding_id, binding_provenance_hash;
  uint64_t final_audit_identity, final_audit_id;
  uint64_t timing_identity, timing_id, descriptor_identity, descriptor_id;
  uint64_t declared_regime_key_identity, evidence_bound_regime_key_identity;
  uint64_t final_observation_identity, embodiment_id, clock_domain_id;
  uint64_t observation_tick, final_evaluation_partition_id;
  uint64_t receipt_identities[4], receipt_ids[4];
  uint64_t calibration_ids[4], uncertainty_provenance_hashes[4];
  wm_physical_regime_key key;
} wm_evidence_bound_physical_regime_descriptor_certificate;

typedef struct wm_evidence_bound_physical_regime_descriptor_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t receipt_count, evidence_present, calibration_declared;
  uint32_t sensor_truth_proven, estimator_correctness_proven;
  uint32_t environment_complete_proven, causal_identification_proven;
  uint32_t representative_regime_proven, controller_authorized, runtime_active;
  uint32_t hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t binding_id, descriptor_id, evidence_bound_regime_key_identity;
  uint64_t final_observation_identity, final_evaluation_partition_id;
} wm_evidence_bound_physical_regime_descriptor_summary;

WM_KIN_API uint32_t wm_bind_physical_regime_evidence(
    const wm_evidence_bound_physical_regime_descriptor_request*,
    wm_evidence_bound_physical_regime_descriptor_certificate*,
    wm_evidence_bound_physical_regime_descriptor_summary*);

#ifdef __cplusplus
}
#endif
#endif
