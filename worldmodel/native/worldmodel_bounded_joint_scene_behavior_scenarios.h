#ifndef WORLDMODEL_BOUNDED_JOINT_SCENE_BEHAVIOR_SCENARIOS_H
#define WORLDMODEL_BOUNDED_JOINT_SCENE_BEHAVIOR_SCENARIOS_H

#include "worldmodel_bounded_multimode_behavior_prediction.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_JOINT_SCENE_BEHAVIOR_ABI_VERSION UINT32_C(259)
#define WM_JOINT_SCENE_MAX_SCENARIOS UINT32_C(64)
#define WM_JOINT_SCENE_MAX_ENTITIES WM_MOVING_OBSTACLE_MAX_ENTITIES

typedef struct wm_joint_scene_behavior_scenario {
  uint32_t struct_size, abi_version, entity_count, parent_state;
  uint32_t source_hypothesis_index, reserved0, reserved1, reserved2;
  uint64_t scenario_id, parent_hypothesis_id, identity_history_id;
  uint64_t world_frame_id, prediction_epoch_id;
  double reference_time_s, horizon_s;
  uint64_t entity_ids[WM_JOINT_SCENE_MAX_ENTITIES];
  uint64_t track_ids[WM_JOINT_SCENE_MAX_ENTITIES];
  uint64_t mode_prediction_ids[WM_JOINT_SCENE_MAX_ENTITIES];
  uint32_t modes[WM_JOINT_SCENE_MAX_ENTITIES];
  wm_moving_sphere_hypothesis obstacles[WM_JOINT_SCENE_MAX_ENTITIES];
} wm_joint_scene_behavior_scenario;

typedef struct wm_joint_scene_behavior_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t maximum_scenarios, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t expected_behavior_certificate_identity;
  const wm_multimode_behavior_prediction_certificate *behavior_certificate;
} wm_joint_scene_behavior_request;

typedef struct wm_joint_scene_behavior_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t scenario_count, parent_family_count, source_track_count;
  uint32_t maximum_entities_per_scenario, cartesian_product_complete;
  uint32_t alternatives_preserved, scenario_probabilities_calibrated;
  uint32_t intent_truth_selected, safety_authorized, hardware_approved;
  uint32_t runtime_active, execution_authorized, reserved0, reserved1;
  uint64_t evidence_hash, request_id, provenance_hash;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t behavior_certificate_identity, input_content_identity, certificate_id;
  wm_joint_scene_behavior_scenario scenarios[WM_JOINT_SCENE_MAX_SCENARIOS];
} wm_joint_scene_behavior_certificate;

typedef struct wm_joint_scene_behavior_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t scenario_count, parent_family_count, source_track_count;
  uint32_t cartesian_product_complete, execution_authorized, reserved0, reserved1;
  uint64_t request_id, certificate_id, prediction_epoch_id;
} wm_joint_scene_behavior_summary;

WM_API uint32_t wm_construct_bounded_joint_scene_behavior_scenarios(
    const wm_joint_scene_behavior_request *,
    wm_joint_scene_behavior_certificate *, wm_joint_scene_behavior_summary *);

#ifdef __cplusplus
}
#endif
#endif
