#ifndef WORLDMODEL_TIME_INDEXED_MOVING_OBSTACLE_UNCERTAINTY_H
#define WORLDMODEL_TIME_INDEXED_MOVING_OBSTACLE_UNCERTAINTY_H

#include "worldmodel_robot_path_acceleration_effort_feasibility.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_TIME_INDEXED_MOVING_OBSTACLE_ABI_VERSION UINT32_C(249)
#define WM_MOVING_OBSTACLE_COMPLETE UINT32_C(1)
#define WM_MOVING_OBSTACLE_MAX_ENTITIES UINT32_C(8)
#define WM_MOVING_OBSTACLE_CONSTANT_VELOCITY UINT32_C(1)
#define WM_MOVING_PATH_SAFE UINT32_C(1)
#define WM_MOVING_PATH_COLLISION UINT32_C(2)
#define WM_MOVING_PATH_UNRESOLVED UINT32_C(3)

typedef struct wm_moving_sphere_hypothesis {
  uint32_t struct_size, abi_version, motion_model, reserved0;
  uint64_t obstacle_id, entity_id, world_frame_id, hypothesis_id;
  uint64_t observation_identity, uncertainty_lineage_id;
  double reference_time_s, center_at_reference_world_m[3];
  double velocity_world_m_s[3], sphere_radius_m;
  double initial_uncertainty_radius_m, uncertainty_growth_m_s;
  double required_clearance_m;
} wm_moving_sphere_hypothesis;

typedef struct wm_moving_obstacle_candidate_result {
  uint32_t candidate_index, dynamics_feasible, status, collision_free;
  uint32_t first_interval_index, first_temporal_cell;
  uint32_t evaluated_relative_covers, reserved0;
  uint64_t candidate_id, blocking_link_id, blocking_obstacle_id;
  double duration_s, minimum_tube_separation_m;
  double exact_nominal_separation_m, witness_time_s;
} wm_moving_obstacle_candidate_result;

typedef struct wm_time_indexed_moving_obstacle_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t candidate_count, obstacle_count, maximum_cover_level, reserved0;
  uint32_t reserved1, reserved2, reserved3, reserved4;
  uint64_t evidence_hash, moving_request_id, provenance_hash, sealing_identity;
  uint64_t robot_id, embodiment_id, world_frame_id, environment_snapshot_id;
  uint64_t prediction_epoch_id, expected_dynamic_request_identity;
  uint64_t expected_dynamic_certificate_identity;
  double time_origin_s, observation_time_s, prediction_horizon_s;
  const wm_robot_path_acceleration_effort_request *dynamic_request;
  const wm_robot_path_acceleration_effort_certificate *dynamic_certificate;
  wm_moving_sphere_hypothesis obstacles[WM_MOVING_OBSTACLE_MAX_ENTITIES];
} wm_time_indexed_moving_obstacle_request;

typedef struct wm_time_indexed_moving_obstacle_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t candidate_count, safe_candidate_count, collision_candidate_count;
  uint32_t unresolved_candidate_count, recommendation_emitted, abstained;
  uint32_t selected_candidate_index, synchronized_horizon_proven;
  uint32_t moving_obstacle_tube_separation_proven, perception_complete;
  uint32_t learned_motion_calibrated, human_intent_understood;
  uint32_t controller_authorized, safety_authorized, hardware_approved;
  uint32_t deployment_authorized, runtime_active, execution_authorized;
  uint32_t reserved0, reserved1, reserved2;
  uint64_t evidence_hash, moving_request_id, provenance_hash;
  uint64_t robot_id, embodiment_id, world_frame_id, environment_snapshot_id;
  uint64_t prediction_epoch_id, dynamic_request_identity;
  uint64_t dynamic_certificate_identity, input_content_identity;
  uint64_t moving_certificate_id, selected_candidate_id;
  double selected_duration_s, selected_score;
  wm_moving_obstacle_candidate_result
      candidates[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
} wm_time_indexed_moving_obstacle_certificate;

typedef struct wm_time_indexed_moving_obstacle_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t candidate_count, safe_candidate_count, collision_candidate_count;
  uint32_t unresolved_candidate_count, recommendation_emitted, abstained;
  uint32_t selected_candidate_index, execution_authorized;
  uint64_t moving_request_id, moving_certificate_id, prediction_epoch_id;
  uint64_t selected_candidate_id;
  double selected_duration_s, selected_score;
} wm_time_indexed_moving_obstacle_summary;

WM_API uint32_t wm_evaluate_time_indexed_moving_obstacles(
    const wm_time_indexed_moving_obstacle_request *,
    wm_time_indexed_moving_obstacle_certificate *,
    wm_time_indexed_moving_obstacle_summary *);

#ifdef __cplusplus
}
#endif
#endif
