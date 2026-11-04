#ifndef WORLDMODEL_ROBOT_PATH_ACCELERATION_EFFORT_FEASIBILITY_H
#define WORLDMODEL_ROBOT_PATH_ACCELERATION_EFFORT_FEASIBILITY_H

#include "worldmodel_swept_robot_environment_collision.h"
#include "worldmodel_inverse_dynamics.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROBOT_PATH_ACCELERATION_EFFORT_ABI_VERSION UINT32_C(248)
#define WM_ROBOT_PATH_DYNAMICS_COMPLETE UINT32_C(1)
#define WM_ROBOT_PATH_DYNAMIC_FEASIBLE UINT32_C(1)
#define WM_ROBOT_PATH_DYNAMIC_INFEASIBLE UINT32_C(2)
#define WM_ROBOT_PATH_DYNAMIC_UNRESOLVED UINT32_C(3)
#define WM_ROBOT_PATH_DYNAMIC_MAX_SAMPLES UINT32_C(65)

typedef struct wm_robot_path_dynamic_candidate_result {
  uint32_t candidate_index, collision_free, status, dynamically_feasible;
  uint32_t acceleration_feasible, effort_feasible, evaluated_samples;
  uint32_t first_failed_joint_index, first_failed_sample_index;
  uint64_t candidate_id, limiting_joint_id;
  double duration_s, maximum_acceleration_ratio, maximum_effort_ratio;
  double limiting_required_effort, limiting_effort_bound;
} wm_robot_path_dynamic_candidate_result;

typedef struct wm_robot_path_acceleration_effort_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t candidate_count, joint_count, body_count, sample_count;
  uint32_t continuous_effort_bounds_provided, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, dynamic_request_id, provenance_hash, sealing_identity;
  uint64_t robot_id, embodiment_id, dynamics_model_id;
  uint64_t expected_collision_request_identity;
  uint64_t expected_collision_certificate_identity;
  const wm_swept_robot_environment_collision_request *collision_request;
  const wm_swept_robot_environment_collision_certificate *collision_certificate;
  wm_dynamics_config dynamics_config;
  wm_rigid_body bodies[WM_ROBOT_GRASP_MAX_JOINTS];
  double maximum_joint_acceleration[WM_ROBOT_GRASP_MAX_JOINTS];
  double positive_joint_effort_limit[WM_ROBOT_GRASP_MAX_JOINTS];
  double negative_joint_effort_limit[WM_ROBOT_GRASP_MAX_JOINTS];
  double continuous_effort_remainder_bound[WM_ROBOT_GRASP_MAX_JOINTS];
} wm_robot_path_acceleration_effort_request;

typedef struct wm_robot_path_acceleration_effort_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t candidate_count, dynamically_feasible_candidate_count;
  uint32_t dynamically_infeasible_candidate_count, unresolved_candidate_count;
  uint32_t recommendation_emitted, abstained, selected_candidate_index;
  uint32_t continuous_acceleration_feasibility_proven;
  uint32_t continuous_effort_feasibility_proven;
  uint32_t collision_free, controller_authorized, safety_authorized;
  uint32_t hardware_approved, deployment_authorized, runtime_active;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, dynamic_request_id, provenance_hash;
  uint64_t robot_id, embodiment_id, dynamics_model_id;
  uint64_t collision_request_identity, collision_certificate_identity;
  uint64_t input_content_identity, dynamic_certificate_id, selected_candidate_id;
  double selected_duration_s, selected_score;
  wm_robot_path_dynamic_candidate_result
      candidates[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
} wm_robot_path_acceleration_effort_certificate;

typedef struct wm_robot_path_acceleration_effort_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t candidate_count, dynamically_feasible_candidate_count;
  uint32_t dynamically_infeasible_candidate_count, unresolved_candidate_count;
  uint32_t recommendation_emitted, abstained, selected_candidate_index;
  uint32_t execution_authorized;
  uint64_t dynamic_request_id, dynamic_certificate_id;
  uint64_t robot_id, embodiment_id, selected_candidate_id;
  double selected_duration_s, selected_score;
} wm_robot_path_acceleration_effort_summary;

WM_API uint32_t wm_evaluate_robot_path_acceleration_effort(
    const wm_robot_path_acceleration_effort_request *,
    wm_robot_path_acceleration_effort_certificate *,
    wm_robot_path_acceleration_effort_summary *);

#ifdef __cplusplus
}
#endif
#endif
