#ifndef WORLDMODEL_RATE_FEASIBILITY_H
#define WORLDMODEL_RATE_FEASIBILITY_H
#include "worldmodel_unified_certificate.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_RATE_FEASIBILITY_ABI_VERSION UINT32_C(8)
typedef enum wm_progress_profile {WM_PROFILE_CONSTANT_VELOCITY=1,WM_PROFILE_CUBIC_SMOOTHSTEP=2} wm_progress_profile;
typedef struct wm_rate_request {
 uint32_t struct_size,abi_version,profile,time_unit;double chosen_duration_s;
 uint64_t candidate_id,model_identity,trajectory_identity;
} wm_rate_request;
typedef struct wm_joint_rate_limit {
 uint32_t struct_size,abi_version;uint64_t joint_id;double maximum_velocity,maximum_acceleration;
 uint32_t coordinate_unit,time_unit;
} wm_joint_rate_limit;
typedef struct wm_joint_rate_certificate {
 uint32_t struct_size,abi_version;uint64_t candidate_id,model_identity,trajectory_identity;
 uint32_t profile,time_unit,feasible,velocity_feasible,acceleration_feasible,reserved0;
 double chosen_duration_s,minimum_velocity_duration_s,minimum_acceleration_duration_s,minimum_duration_s;
 uint64_t velocity_limiting_joint_id,acceleration_limiting_joint_id;
 double maximum_velocity_ratio,maximum_acceleration_ratio;
} wm_joint_rate_certificate;
typedef struct wm_rate_geometric_certificate {
 uint32_t struct_size,abi_version,safe,blocking_domains;uint64_t candidate_id,model_identity,trajectory_identity;
 wm_joint_rate_certificate rate_certificate;wm_unified_geometric_certificate geometric_certificate;
} wm_rate_geometric_certificate;
WM_KIN_API uint32_t wm_certify_joint_rates(
 const wm_rate_request*request,const wm_kinematic_joint*joints,uint32_t joint_count,
 const wm_joint_trajectory_endpoint*trajectory,uint32_t trajectory_count,
 const wm_joint_rate_limit*limits,uint32_t limit_count,wm_joint_rate_certificate*certificate);
WM_KIN_API uint32_t wm_certify_rate_and_geometry(
 const wm_rate_request*rate_request,const wm_joint_rate_limit*limits,uint32_t limit_count,
 const wm_kinematics_config*kinematics_config,const wm_cover_request*cover_request,
 const wm_filter_config*filter_config,const wm_kinematic_joint*joints,uint32_t joint_count,
 const wm_kinematic_link*links,uint32_t link_count,
 const wm_joint_trajectory_endpoint*trajectory,uint32_t trajectory_count,
 const wm_obstacle_belief*obstacles,uint32_t obstacle_count,
 const wm_link_pair_exemption*exemptions,uint32_t exemption_count,
 wm_rate_geometric_certificate*certificate);
#ifdef __cplusplus
}
#endif
#endif
