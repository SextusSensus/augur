#ifndef WORLDMODEL_HELD_OUT_CONFORMAL_COVERAGE_AUDIT_H
#define WORLDMODEL_HELD_OUT_CONFORMAL_COVERAGE_AUDIT_H

#include "worldmodel_split_conformal_measurement_bound.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_HELD_OUT_CONFORMAL_COVERAGE_AUDIT_ABI_VERSION UINT32_C(118)
#define WM_CONFORMAL_COVERAGE_AUDITED UINT32_C(1)
#define WM_CONFORMAL_COVERAGE_ABSTAINED UINT32_C(2)

typedef struct wm_held_out_conformal_coverage_audit_request {
  uint32_t struct_size, abi_version, proposal_only, audit_revision;
  uint32_t audit_count, source_type, axis_unit, reserved0;
  uint32_t reserved1, reserved2;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t audit_dataset_id, audit_split_id, audit_partition_id;
  uint64_t sensor_id, embodiment_id, action_space_id, axis_id;
  uint64_t expected_bound_identity;
  double audit_absolute_errors[WM_MAX_CONFORMAL_CALIBRATION_SCORES];
  const wm_split_conformal_measurement_bound_certificate* bound;
} wm_held_out_conformal_coverage_audit_request;

typedef struct wm_held_out_conformal_coverage_audit_certificate {
  uint32_t struct_size, abi_version, accepted, status, audited, abstained;
  uint32_t audit_revision, audit_count, source_type, axis_unit;
  uint32_t partitions_disjoint, context_match, reserved0, reserved1;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t audit_dataset_id, audit_split_id, audit_partition_id;
  uint64_t bound_identity, bound_id, calibration_partition_id, training_partition_id;
  uint64_t sensor_id, embodiment_id, action_space_id, axis_id;
  uint64_t covered_count, trial_count, coverage_numerator, coverage_denominator;
  double tested_bound;
  double audit_absolute_errors[WM_MAX_CONFORMAL_CALIBRATION_SCORES];
} wm_held_out_conformal_coverage_audit_certificate;

typedef struct wm_held_out_conformal_coverage_audit_summary {
  uint32_t struct_size, abi_version, status, accepted, audited, abstained, proposal_only;
  uint32_t audit_count, source_type, axis_unit, confidence_interval_proven;
  uint32_t exchangeability_proven, future_coverage_guaranteed, sensor_calibrated;
  uint32_t controller_authorized, runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t audit_id, bound_id, covered_count, trial_count;
  uint64_t coverage_numerator, coverage_denominator;
} wm_held_out_conformal_coverage_audit_summary;

WM_KIN_API uint32_t wm_audit_held_out_conformal_coverage(
    const wm_held_out_conformal_coverage_audit_request*,
    wm_held_out_conformal_coverage_audit_certificate*,
    wm_held_out_conformal_coverage_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
