#ifndef WORLDMODEL_TRAJECTORY_FILTER_H
#define WORLDMODEL_TRAJECTORY_FILTER_H
#include "worldmodel_trajectory_cover.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_TRAJECTORY_FILTER_ABI_VERSION UINT32_C(5)
typedef struct wm_trajectory_filter_result {
 uint32_t struct_size,abi_version;uint64_t candidate_id,blocking_link_id;
 uint64_t blocking_sphere_id,blocking_obstacle_id;uint32_t safe,reserved0;
 double minimum_quadratic_margin;uint32_t cover_sphere_count,obstacle_count,evaluated_pairs,reserved1;
} wm_trajectory_filter_result;
typedef struct wm_trajectory_filter_summary {
 uint32_t struct_size,abi_version,status,cover_sphere_count,obstacle_count,evaluated_pairs;
 uint32_t proposal_only,hardware_approved,execution_authorized,reserved0;
} wm_trajectory_filter_summary;
WM_KIN_API uint32_t wm_filter_joint_trajectory_cover(
 const wm_kinematics_config*kinematics_config,const wm_cover_request*cover_request,
 const wm_filter_config*filter_config,
 const wm_kinematic_joint*joints,uint32_t joint_count,
 const wm_kinematic_link*links,uint32_t link_count,
 const wm_joint_trajectory_endpoint*trajectory,uint32_t trajectory_count,
 const wm_obstacle_belief*obstacles,uint32_t obstacle_count,
 wm_trajectory_filter_result*result,wm_trajectory_filter_summary*summary);
#ifdef __cplusplus
}
#endif
#endif
