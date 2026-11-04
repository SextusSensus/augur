#ifndef WORLDMODEL_ROBOT_GRASP_VELOCITY_REALIZABILITY_H
#define WORLDMODEL_ROBOT_GRASP_VELOCITY_REALIZABILITY_H

#include "worldmodel_minimum_jerk_grasp_trajectory_synthesis.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROBOT_GRASP_VELOCITY_REALIZABILITY_ABI_VERSION UINT32_C(245)
#define WM_ROBOT_GRASP_VELOCITY_REALIZABILITY_COMPLETE UINT32_C(1)
#define WM_ROBOT_GRASP_MAX_JOINTS UINT32_C(8)

typedef struct wm_robot_grasp_velocity_sample_model {
  uint32_t struct_size, abi_version, candidate_index, sample_index;
  uint32_t joint_count, reserved0, reserved1, reserved2;
  uint64_t model_id, robot_id, embodiment_id, world_frame_id;
  double grasp_offset_world_m[3];
  double spatial_jacobian_world[6 * WM_ROBOT_GRASP_MAX_JOINTS];
  double joint_velocity_lower[WM_ROBOT_GRASP_MAX_JOINTS];
  double joint_velocity_upper[WM_ROBOT_GRASP_MAX_JOINTS];
} wm_robot_grasp_velocity_sample_model;

typedef struct wm_robot_grasp_velocity_realizability_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t joint_count, candidate_count, sample_count, reserved0;
  uint64_t evidence_hash, realizability_request_id, provenance_hash, sealing_identity;
  uint64_t robot_id, embodiment_id, world_frame_id;
  uint64_t expected_synthesis_request_identity, expected_synthesis_certificate_identity;
  double equality_tolerance;
  const wm_minimum_jerk_grasp_synthesis_request *synthesis_request;
  const wm_minimum_jerk_grasp_synthesis_certificate *synthesis_certificate;
  wm_robot_grasp_velocity_sample_model models
      [WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES][WM_MINIMUM_JERK_GRASP_SYNTHESIS_STEPS];
} wm_robot_grasp_velocity_realizability_request;

typedef struct wm_robot_grasp_velocity_sample_result {
  uint32_t candidate_index, sample_index, feasible, active_bound_count;
  uint64_t model_id;
  double required_twist_world[6];
  double joint_velocity[WM_ROBOT_GRASP_MAX_JOINTS];
  double reconstructed_twist_world[6];
  double maximum_absolute_residual;
  double maximum_bound_utilization;
} wm_robot_grasp_velocity_sample_result;

typedef struct wm_robot_grasp_velocity_realizability_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t joint_count, candidate_count, sample_count, evaluated_sample_count;
  uint32_t physically_viable_candidate_count, velocity_feasible_candidate_count;
  uint32_t recommendation_emitted, abstained, selected_candidate_index;
  uint32_t first_infeasible_candidate_index, first_infeasible_sample_index;
  uint32_t sampled_velocity_feasibility_proven, continuous_path_feasibility_proven;
  uint32_t acceleration_feasibility_proven, effort_feasibility_proven, collision_free;
  uint32_t perception_performed, observed_state_mutated, controller_authorized;
  uint32_t safety_authorized, hardware_approved, deployment_authorized;
  uint32_t runtime_active, execution_authorized, reserved0, reserved1;
  uint64_t evidence_hash, realizability_request_id, provenance_hash;
  uint64_t robot_id, embodiment_id, world_frame_id;
  uint64_t synthesis_request_identity, synthesis_certificate_identity;
  uint64_t input_content_identity, realizability_certificate_id;
  uint64_t selected_candidate_id;
  uint32_t candidate_physically_viable[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
  uint32_t candidate_velocity_feasible[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
  double candidate_scores[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
  double selected_duration_s, selected_score, worst_selected_residual;
  wm_robot_grasp_velocity_sample_result results
      [WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES][WM_MINIMUM_JERK_GRASP_SYNTHESIS_STEPS];
} wm_robot_grasp_velocity_realizability_certificate;

typedef struct wm_robot_grasp_velocity_realizability_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t candidate_count, velocity_feasible_candidate_count;
  uint32_t recommendation_emitted, abstained, selected_candidate_index;
  uint32_t first_infeasible_candidate_index, first_infeasible_sample_index;
  uint32_t execution_authorized;
  uint64_t realizability_request_id, realizability_certificate_id;
  uint64_t robot_id, embodiment_id, selected_candidate_id;
  double selected_duration_s, selected_score, worst_selected_residual;
} wm_robot_grasp_velocity_realizability_summary;

WM_API uint32_t wm_evaluate_robot_grasp_velocity_realizability(
    const wm_robot_grasp_velocity_realizability_request *,
    wm_robot_grasp_velocity_realizability_certificate *,
    wm_robot_grasp_velocity_realizability_summary *);

#ifdef __cplusplus
}
#endif
#endif
