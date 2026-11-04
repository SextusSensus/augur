#ifndef WORLDMODEL_ROBUST_EMBODIMENT_AXIS_MAPPING_H
#define WORLDMODEL_ROBUST_EMBODIMENT_AXIS_MAPPING_H

#include "worldmodel_robust_typed_action_proposal.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROBUST_EMBODIMENT_AXIS_MAPPING_ABI_VERSION UINT32_C(106)
#define WM_ROBUST_AXIS_MAPPING_VALID UINT32_C(1)
#define WM_ROBUST_AXIS_MAPPING_ABSTAINED UINT32_C(2)

typedef struct wm_robust_embodiment_axis_mapping_request {
  uint32_t struct_size, abi_version, proposal_only, mapping_revision;
  uint32_t mapping_count, reserved0, reserved1, reserved2;
  uint64_t mapping_evidence_hash, mapping_id, mapping_provenance_hash;
  uint64_t mapping_schema_id, calibration_provenance_hash;
  uint64_t expected_action_identity, expected_candidate_id;
  uint64_t expected_source_embodiment_id, expected_source_action_space_id;
  uint64_t target_embodiment_id, target_action_space_id;
  uint64_t source_axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t target_axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  int32_t signs[WM_MAX_ROBUST_ACTION_CHANNELS];
  const wm_robust_typed_action_proposal_certificate* action;
} wm_robust_embodiment_axis_mapping_request;

typedef struct wm_robust_embodiment_axis_mapping_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, abstained;
  uint32_t mapping_revision, control_mode, channel_count, reserved0;
  uint64_t mapping_evidence_hash, mapping_id, mapping_provenance_hash;
  uint64_t mapping_schema_id, calibration_provenance_hash, action_identity, action_id;
  uint64_t candidate_id, context_identity, source_embodiment_id, source_action_space_id;
  uint64_t target_embodiment_id, target_action_space_id, live_state_identity;
  uint64_t source_axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t target_axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  int32_t signs[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_robust_embodiment_axis_mapping_certificate;

typedef struct wm_robust_embodiment_axis_mapping_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, abstained, proposal_only;
  uint32_t control_mode, channel_count, controller_authorized;
  uint32_t runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t mapping_id, candidate_id, source_embodiment_id, target_embodiment_id;
  uint64_t source_action_space_id, target_action_space_id, live_state_identity;
} wm_robust_embodiment_axis_mapping_summary;

WM_KIN_API uint32_t wm_map_robust_embodiment_axes(
    const wm_robust_embodiment_axis_mapping_request*,
    wm_robust_embodiment_axis_mapping_certificate*,
    wm_robust_embodiment_axis_mapping_summary*);

#ifdef __cplusplus
}
#endif
#endif
