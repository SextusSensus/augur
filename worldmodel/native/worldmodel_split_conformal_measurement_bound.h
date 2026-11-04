#ifndef WORLDMODEL_SPLIT_CONFORMAL_MEASUREMENT_BOUND_H
#define WORLDMODEL_SPLIT_CONFORMAL_MEASUREMENT_BOUND_H

#include "worldmodel_measurement_uncertainty_envelope.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_SPLIT_CONFORMAL_MEASUREMENT_BOUND_ABI_VERSION UINT32_C(116)
#define WM_MAX_CONFORMAL_CALIBRATION_SCORES UINT32_C(256)
#define WM_CONFORMAL_BOUND_CALIBRATED UINT32_C(1)
#define WM_CONFORMAL_BOUND_ABSTAINED UINT32_C(2)

typedef struct wm_split_conformal_measurement_bound_request {
  uint32_t struct_size, abi_version, proposal_only, calibration_revision;
  uint32_t source_type, sample_count, axis_unit, reserved0;
  uint32_t reserved1, reserved2;
  uint64_t calibration_evidence_hash, calibration_id, calibration_provenance_hash;
  uint64_t dataset_id, split_id, training_partition_id, calibration_partition_id;
  uint64_t sensor_id, embodiment_id, action_space_id, axis_id;
  uint64_t alpha_numerator, alpha_denominator;
  double sorted_absolute_errors[WM_MAX_CONFORMAL_CALIBRATION_SCORES];
} wm_split_conformal_measurement_bound_request;

typedef struct wm_split_conformal_measurement_bound_certificate {
  uint32_t struct_size, abi_version, accepted, status, calibrated, abstained;
  uint32_t calibration_revision, source_type, sample_count, axis_unit;
  uint32_t split_disjoint, scores_canonical, rank_supported, reserved0;
  uint64_t calibration_evidence_hash, calibration_id, calibration_provenance_hash;
  uint64_t dataset_id, split_id, training_partition_id, calibration_partition_id;
  uint64_t sensor_id, embodiment_id, action_space_id, axis_id;
  uint64_t alpha_numerator, alpha_denominator, selected_rank;
  double symmetric_error_bound;
  double sorted_absolute_errors[WM_MAX_CONFORMAL_CALIBRATION_SCORES];
} wm_split_conformal_measurement_bound_certificate;

typedef struct wm_split_conformal_measurement_bound_summary {
  uint32_t struct_size, abi_version, status, accepted, calibrated, abstained, proposal_only;
  uint32_t source_type, sample_count, axis_unit, exchangeability_proven;
  uint32_t universal_coverage_proven, sensor_calibrated, controller_authorized;
  uint32_t runtime_active, hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t calibration_id, dataset_id, split_id, sensor_id, axis_id, selected_rank;
} wm_split_conformal_measurement_bound_summary;

WM_KIN_API uint32_t wm_calibrate_split_conformal_measurement_bound(
    const wm_split_conformal_measurement_bound_request*,
    wm_split_conformal_measurement_bound_certificate*,
    wm_split_conformal_measurement_bound_summary*);

#ifdef __cplusplus
}
#endif
#endif
