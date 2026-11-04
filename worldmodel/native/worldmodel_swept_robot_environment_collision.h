#ifndef WORLDMODEL_SWEPT_ROBOT_ENVIRONMENT_COLLISION_H
#define WORLDMODEL_SWEPT_ROBOT_ENVIRONMENT_COLLISION_H

#include "worldmodel_position_consistent_grasp_path.h"
#include "worldmodel_self_collision.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_SWEPT_ROBOT_ENVIRONMENT_COLLISION_ABI_VERSION UINT32_C(247)
#define WM_SWEPT_COLLISION_COMPLETE UINT32_C(1)
#define WM_SWEPT_COLLISION_MAX_OBSTACLES UINT32_C(8)
#define WM_SWEPT_OBSTACLE_SPHERE UINT32_C(1)
#define WM_SWEPT_OBSTACLE_AXIS_ALIGNED_BOX UINT32_C(2)
#define WM_SWEPT_CANDIDATE_SAFE UINT32_C(1)
#define WM_SWEPT_CANDIDATE_COLLISION UINT32_C(2)
#define WM_SWEPT_CANDIDATE_UNRESOLVED UINT32_C(3)

typedef struct wm_swept_collision_obstacle {
  uint32_t struct_size, abi_version, obstacle_type, reserved0;
  uint64_t obstacle_id, entity_id, world_frame_id;
  double center_world_m[3];
  double sphere_radius_m;
  double box_half_extents_m[3];
  double required_clearance_m;
} wm_swept_collision_obstacle;

typedef struct wm_swept_collision_candidate_result {
  uint32_t candidate_index, path_feasible, status, collision_free;
  uint32_t first_interval_index, first_temporal_cell, evaluated_cover_spheres;
  uint32_t evaluated_environment_pairs, evaluated_self_pairs, reserved0;
  uint64_t candidate_id, blocking_link_id, blocking_other_link_id;
  uint64_t blocking_obstacle_id;
  double minimum_cover_separation_m, exact_collision_separation_m, duration_s;
} wm_swept_collision_candidate_result;

typedef struct wm_swept_robot_environment_collision_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t candidate_count, obstacle_count, exemption_count, maximum_cover_level;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, collision_request_id, provenance_hash, sealing_identity;
  uint64_t robot_id, embodiment_id, world_frame_id, environment_snapshot_id;
  uint64_t expected_path_request_identity, expected_path_certificate_identity;
  double self_clearance_m;
  const wm_position_consistent_grasp_path_request *path_request;
  const wm_position_consistent_grasp_path_certificate *path_certificate;
  wm_swept_collision_obstacle obstacles[WM_SWEPT_COLLISION_MAX_OBSTACLES];
  wm_link_pair_exemption exemptions[WM_MAX_SELF_COLLISION_EXEMPTIONS];
} wm_swept_robot_environment_collision_request;

typedef struct wm_swept_robot_environment_collision_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t candidate_count, collision_free_candidate_count;
  uint32_t collision_candidate_count, unresolved_candidate_count;
  uint32_t recommendation_emitted, abstained, selected_candidate_index;
  uint32_t continuous_declared_geometry_collision_free;
  uint32_t perception_complete, moving_obstacles_modeled;
  uint32_t acceleration_feasibility_proven, effort_feasibility_proven;
  uint32_t controller_authorized, safety_authorized, hardware_approved;
  uint32_t deployment_authorized, runtime_active, execution_authorized;
  uint32_t reserved0, reserved1, reserved2;
  uint64_t evidence_hash, collision_request_id, provenance_hash;
  uint64_t robot_id, embodiment_id, world_frame_id, environment_snapshot_id;
  uint64_t path_request_identity, path_certificate_identity;
  uint64_t input_content_identity, collision_certificate_id, selected_candidate_id;
  double selected_duration_s, selected_score;
  wm_swept_collision_candidate_result
      candidates[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
} wm_swept_robot_environment_collision_certificate;

typedef struct wm_swept_robot_environment_collision_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t candidate_count, collision_free_candidate_count;
  uint32_t collision_candidate_count, unresolved_candidate_count;
  uint32_t recommendation_emitted, abstained, selected_candidate_index;
  uint32_t execution_authorized;
  uint64_t collision_request_id, collision_certificate_id;
  uint64_t robot_id, embodiment_id, environment_snapshot_id, selected_candidate_id;
  double selected_duration_s, selected_score;
} wm_swept_robot_environment_collision_summary;

WM_API uint32_t wm_evaluate_swept_robot_environment_collision(
    const wm_swept_robot_environment_collision_request *,
    wm_swept_robot_environment_collision_certificate *,
    wm_swept_robot_environment_collision_summary *);

#ifdef __cplusplus
}
#endif
#endif
