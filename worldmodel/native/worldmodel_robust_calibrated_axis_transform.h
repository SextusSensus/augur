#ifndef WORLDMODEL_ROBUST_CALIBRATED_AXIS_TRANSFORM_H
#define WORLDMODEL_ROBUST_CALIBRATED_AXIS_TRANSFORM_H

#include "worldmodel_robust_embodiment_axis_mapping.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROBUST_CALIBRATED_AXIS_TRANSFORM_ABI_VERSION UINT32_C(107)
#define WM_ROBUST_CALIBRATION_VALID UINT32_C(1)
#define WM_ROBUST_CALIBRATION_ABSTAINED UINT32_C(2)

typedef struct wm_robust_calibrated_axis_transform_request {
  uint32_t struct_size, abi_version, proposal_only, calibration_revision;
  uint32_t calibration_count, reserved0, reserved1, reserved2;
  uint64_t calibration_evidence_hash, calibration_id, calibration_provenance_hash;
  uint64_t calibration_schema_id, expected_mapping_identity, expected_candidate_id;
  uint64_t expected_embodiment_id, expected_action_space_id;
  uint64_t target_axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t source_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t target_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double gains[WM_MAX_ROBUST_ACTION_CHANNELS];
  double offsets[WM_MAX_ROBUST_ACTION_CHANNELS];
  const wm_robust_embodiment_axis_mapping_certificate* mapping;
} wm_robust_calibrated_axis_transform_request;

typedef struct wm_robust_calibrated_axis_transform_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, abstained;
  uint32_t calibration_revision, control_mode, channel_count, reserved0;
  uint64_t calibration_evidence_hash, calibration_id, calibration_provenance_hash;
  uint64_t calibration_schema_id, mapping_identity, mapping_id, candidate_id;
  uint64_t context_identity, embodiment_id, action_space_id, live_state_identity;
  uint64_t target_axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t source_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t target_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double gains[WM_MAX_ROBUST_ACTION_CHANNELS];
  double offsets[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_robust_calibrated_axis_transform_certificate;

typedef struct wm_robust_calibrated_axis_transform_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, abstained, proposal_only;
  uint32_t control_mode, channel_count, controller_authorized;
  uint32_t runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t calibration_id, candidate_id, embodiment_id, action_space_id, live_state_identity;
} wm_robust_calibrated_axis_transform_summary;

WM_KIN_API uint32_t wm_apply_robust_calibrated_axis_transform(
    const wm_robust_calibrated_axis_transform_request*,
    wm_robust_calibrated_axis_transform_certificate*,
    wm_robust_calibrated_axis_transform_summary*);

#ifdef __cplusplus
}
#endif
#endif
