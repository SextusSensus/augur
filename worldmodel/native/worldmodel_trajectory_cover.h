#ifndef WORLDMODEL_TRAJECTORY_COVER_H
#define WORLDMODEL_TRAJECTORY_COVER_H
#include "worldmodel_kinematics.h"
#include "worldmodel_action_filter.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_TRAJECTORY_COVER_ABI_VERSION UINT32_C(4)
#define WM_MAX_COVER_LEVEL UINT32_C(3)
#define WM_MAX_COVER_SPHERES UINT32_C(2048)
typedef struct wm_joint_trajectory_endpoint {
 uint32_t struct_size,abi_version;uint64_t joint_id;double start_value,end_value;
 uint32_t coordinate_unit,interpolation_type;
} wm_joint_trajectory_endpoint;
typedef struct wm_cover_request {
 uint32_t struct_size,abi_version,maximum_level,reserved0;uint64_t candidate_id;
} wm_cover_request;
typedef struct wm_cover_sphere {
 uint32_t struct_size,abi_version,level,temporal_cell,spatial_cell,reserved0;
 uint64_t candidate_id,link_id,sphere_id;double center_world_m[3],radius_m;
 double temporal_start,temporal_end,spatial_start,spatial_end,motion_inflation_m;
} wm_cover_sphere;
typedef struct wm_cover_summary {
 uint32_t struct_size,abi_version,status,level_count,sphere_count,link_count,joint_count;
 uint32_t proposal_only,hardware_approved,execution_authorized,reserved0,reserved1;
} wm_cover_summary;
WM_KIN_API uint32_t wm_generate_joint_trajectory_cover(
 const wm_kinematics_config*config,const wm_cover_request*request,
 const wm_kinematic_joint*joints,uint32_t joint_count,
 const wm_kinematic_link*links,uint32_t link_count,
 const wm_joint_trajectory_endpoint*trajectory,uint32_t trajectory_count,
 wm_cover_sphere*spheres,uint32_t sphere_capacity,wm_cover_summary*summary);
#ifdef __cplusplus
}
#endif
#endif
