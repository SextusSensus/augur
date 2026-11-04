#ifndef WORLDMODEL_ROBUST_TYPED_ACTION_PROPOSAL_H
#define WORLDMODEL_ROBUST_TYPED_ACTION_PROPOSAL_H

#include "worldmodel_robust_live_state_revalidation.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROBUST_TYPED_ACTION_PROPOSAL_ABI_VERSION UINT32_C(105)
#define WM_MAX_ROBUST_ACTION_CHANNELS UINT32_C(32)
#define WM_ROBUST_ACTION_MATERIALIZED UINT32_C(1)
#define WM_ROBUST_ACTION_ABSTAINED UINT32_C(2)
#define WM_ROBUST_CONTROL_JOINT_POSITION UINT32_C(1)
#define WM_ROBUST_CONTROL_JOINT_VELOCITY UINT32_C(2)
#define WM_ROBUST_CONTROL_JOINT_TORQUE UINT32_C(3)
#define WM_ROBUST_CONTROL_GRIPPER_NORMALIZED UINT32_C(4)
#define WM_ROBUST_ACTION_UNIT_RADIAN UINT32_C(1)
#define WM_ROBUST_ACTION_UNIT_METER UINT32_C(2)
#define WM_ROBUST_ACTION_UNIT_RADIAN_PER_SECOND UINT32_C(3)
#define WM_ROBUST_ACTION_UNIT_METER_PER_SECOND UINT32_C(4)
#define WM_ROBUST_ACTION_UNIT_NEWTON_METER UINT32_C(5)
#define WM_ROBUST_ACTION_UNIT_NORMALIZED UINT32_C(6)

typedef struct wm_robust_typed_action_proposal_request {
  uint32_t struct_size, abi_version, proposal_only, action_revision;
  uint32_t control_mode, channel_count, reserved0, reserved1;
  uint64_t action_evidence_hash, action_id, action_provenance_hash, action_schema_id;
  uint64_t expected_revalidation_identity, expected_candidate_id;
  uint64_t expected_embodiment_id, expected_action_space_id;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  const wm_robust_live_state_revalidation_certificate* revalidation;
} wm_robust_typed_action_proposal_request;

typedef struct wm_robust_typed_action_proposal_certificate {
  uint32_t struct_size, abi_version, accepted, status, materialized, abstained;
  uint32_t action_revision, control_mode, channel_count, reserved0;
  uint64_t action_evidence_hash, action_id, action_provenance_hash, action_schema_id;
  uint64_t revalidation_identity, revalidation_id, candidate_id, context_identity;
  uint64_t embodiment_id, action_space_id, live_state_identity;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_robust_typed_action_proposal_certificate;

typedef struct wm_robust_typed_action_proposal_summary {
  uint32_t struct_size, abi_version, status, accepted, materialized, abstained, proposal_only;
  uint32_t control_mode, channel_count, controller_authorized;
  uint32_t runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t action_id, candidate_id, embodiment_id, action_space_id, live_state_identity;
} wm_robust_typed_action_proposal_summary;

WM_KIN_API uint32_t wm_materialize_robust_typed_action_proposal(
    const wm_robust_typed_action_proposal_request*,
    wm_robust_typed_action_proposal_certificate*,
    wm_robust_typed_action_proposal_summary*);

#ifdef __cplusplus
}
#endif
#endif
