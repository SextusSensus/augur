#ifndef WORLDMODEL_SELF_COLLISION_H
#define WORLDMODEL_SELF_COLLISION_H
#include "worldmodel_trajectory_cover.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_SELF_COLLISION_ABI_VERSION UINT32_C(6)
#define WM_MAX_SELF_COLLISION_EXEMPTIONS UINT32_C(64)
typedef struct wm_link_pair_exemption {uint32_t struct_size,abi_version;uint64_t lower_link_id,upper_link_id;} wm_link_pair_exemption;
typedef struct wm_self_collision_result {
 uint32_t struct_size,abi_version;uint64_t candidate_id,blocking_lower_link_id,blocking_upper_link_id;
 uint64_t blocking_lower_sphere_id,blocking_upper_sphere_id;uint32_t safe,reserved0;
 double minimum_signed_separation_m,overlap_start,overlap_end;
 uint32_t cover_sphere_count,enabled_link_pairs,evaluated_sphere_pairs,reserved1;
} wm_self_collision_result;
typedef struct wm_self_collision_summary {
 uint32_t struct_size,abi_version,status,cover_sphere_count,enabled_link_pairs,evaluated_sphere_pairs;
 uint32_t proposal_only,hardware_approved,execution_authorized,reserved0;
} wm_self_collision_summary;
WM_KIN_API uint32_t wm_filter_joint_trajectory_self_collision(
 const wm_kinematics_config*config,const wm_cover_request*request,
 const wm_kinematic_joint*joints,uint32_t joint_count,
 const wm_kinematic_link*links,uint32_t link_count,
 const wm_joint_trajectory_endpoint*trajectory,uint32_t trajectory_count,
 const wm_link_pair_exemption*exemptions,uint32_t exemption_count,
 wm_self_collision_result*result,wm_self_collision_summary*summary);
#ifdef __cplusplus
}
#endif
#endif
