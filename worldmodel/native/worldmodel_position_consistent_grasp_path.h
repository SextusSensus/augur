#ifndef WORLDMODEL_POSITION_CONSISTENT_GRASP_PATH_H
#define WORLDMODEL_POSITION_CONSISTENT_GRASP_PATH_H

#include "worldmodel_robot_grasp_velocity_realizability.h"
#include "worldmodel_kinematics.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_POSITION_CONSISTENT_GRASP_PATH_ABI_VERSION UINT32_C(246)
#define WM_POSITION_CONSISTENT_GRASP_PATH_COMPLETE UINT32_C(1)
#define WM_POSITION_CONSISTENT_GRASP_PATH_BASE_NODES UINT32_C(9)
#define WM_POSITION_CONSISTENT_GRASP_PATH_MAX_NODES UINT32_C(17)

typedef struct wm_position_consistent_grasp_path_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t joint_count, link_count, candidate_count, node_count;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, path_request_id, provenance_hash, sealing_identity;
  uint64_t robot_id, embodiment_id, world_frame_id, end_effector_link_id;
  uint64_t expected_velocity_request_identity, expected_velocity_certificate_identity;
  uint64_t kinematic_model_id, expected_kinematic_model_identity;
  double translation_tolerance_m, rotation_tolerance_rad;
  double velocity_consistency_tolerance;
  const wm_robot_grasp_velocity_realizability_request *velocity_request;
  const wm_robot_grasp_velocity_realizability_certificate *velocity_certificate;
  wm_kinematics_config kinematics_config;
  wm_kinematic_joint joints[WM_ROBOT_GRASP_MAX_JOINTS];
  wm_kinematic_link links[WM_ROBOT_GRASP_MAX_JOINTS + 1];
  uint64_t joint_column_ids[WM_ROBOT_GRASP_MAX_JOINTS];
  double joint_positions[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES]
      [WM_POSITION_CONSISTENT_GRASP_PATH_MAX_NODES][WM_ROBOT_GRASP_MAX_JOINTS];
} wm_position_consistent_grasp_path_request;

typedef struct wm_position_consistent_grasp_candidate_result {
  uint32_t candidate_index, velocity_feasible, path_feasible;
  uint32_t first_failed_node_index, first_failed_interval_index;
  uint32_t joint_limits_satisfied, pose_targets_satisfied;
  uint32_t velocity_consistent, reserved0;
  uint64_t candidate_id;
  double maximum_translation_error_m, maximum_rotation_error_rad;
  double maximum_velocity_mismatch, duration_s;
} wm_position_consistent_grasp_candidate_result;

typedef struct wm_position_consistent_grasp_path_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t joint_count, link_count, candidate_count, node_count;
  uint32_t velocity_feasible_candidate_count, path_feasible_candidate_count;
  uint32_t recommendation_emitted, abstained, selected_candidate_index;
  uint32_t position_consistent_path_proven, continuous_collision_free;
  uint32_t acceleration_feasibility_proven, effort_feasibility_proven;
  uint32_t perception_performed, observed_state_mutated, controller_authorized;
  uint32_t safety_authorized, hardware_approved, deployment_authorized;
  uint32_t runtime_active, execution_authorized, reserved0, reserved1;
  uint64_t evidence_hash, path_request_id, provenance_hash;
  uint64_t robot_id, embodiment_id, world_frame_id, end_effector_link_id;
  uint64_t velocity_request_identity, velocity_certificate_identity;
  uint64_t kinematic_model_identity, input_content_identity, path_certificate_id;
  uint64_t selected_candidate_id;
  double selected_duration_s, selected_score;
  wm_position_consistent_grasp_candidate_result
      candidates[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
} wm_position_consistent_grasp_path_certificate;

typedef struct wm_position_consistent_grasp_path_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t candidate_count, path_feasible_candidate_count;
  uint32_t recommendation_emitted, abstained, selected_candidate_index;
  uint32_t execution_authorized, reserved0, reserved1;
  uint64_t path_request_id, path_certificate_id, robot_id, embodiment_id;
  uint64_t selected_candidate_id;
  double selected_duration_s, selected_score;
} wm_position_consistent_grasp_path_summary;

WM_API uint32_t wm_evaluate_position_consistent_grasp_path(
    const wm_position_consistent_grasp_path_request *,
    wm_position_consistent_grasp_path_certificate *,
    wm_position_consistent_grasp_path_summary *);

#ifdef __cplusplus
}
#endif
#endif
